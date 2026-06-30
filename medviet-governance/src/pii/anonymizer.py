# src/pii/anonymizer.py
import random

import pandas as pd
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
from faker import Faker

from .detector import build_vietnamese_analyzer, detect_pii

fake = Faker("vi_VN")


def _fake_cccd() -> str:
    """Sinh CCCD giả: đúng 12 chữ số."""
    return "".join(str(random.randint(0, 9)) for _ in range(12))


def _fake_phone() -> str:
    """Sinh SĐT VN giả: 0 + đầu số [3/5/7/8/9] + 8 chữ số (tổng 10 số)."""
    return "0" + str(random.choice([3, 5, 7, 8, 9])) + \
        "".join(str(random.randint(0, 9)) for _ in range(8))


def _generalize_birthyear(value: str) -> str:
    """Generalize ngày sinh 'dd/mm/yyyy' -> chỉ giữ năm (data minimization)."""
    s = str(value)
    if "/" in s:
        return s.split("/")[-1]
    return s


def _mask_value(x: str) -> str:
    """Mask: giữ ký tự đầu, thay phần còn lại bằng '*'. VD: 'Nguyen' -> 'N*****'."""
    if not x:
        return x
    return x[0] + "*" * (len(x) - 1)


class MedVietAnonymizer:

    def __init__(self):
        self.analyzer = build_vietnamese_analyzer()
        self.anonymizer = AnonymizerEngine()

    def anonymize_text(self, text: str, strategy: str = "replace") -> str:
        """
        Anonymize text với strategy được chọn.

        Strategies:
        - "mask"    : Nguyen Van A -> N****** V** A
        - "replace" : thay bằng fake data (dùng Faker)
        - "hash"    : SHA-256 one-way hash
        - "generalize": chỉ dùng cho tuổi/năm sinh (xử lý ở mức DataFrame,
                        xem _generalize_birthyear / anonymize_dataframe).
        """
        results = detect_pii(text, self.analyzer)
        if not results:
            return text

        operators = {}

        if strategy == "replace":
            operators = {
                "PERSON": OperatorConfig("replace",
                          {"new_value": fake.name()}),
                "EMAIL_ADDRESS": OperatorConfig("replace",
                                 {"new_value": fake.email()}),
                "VN_CCCD": OperatorConfig("replace",
                           {"new_value": _fake_cccd()}),
                "VN_PHONE": OperatorConfig("replace",
                            {"new_value": _fake_phone()}),
            }
        elif strategy == "mask":
            # Áp dụng cho mọi entity: giữ ký tự đầu, mask phần còn lại.
            operators = {
                "DEFAULT": OperatorConfig("custom", {"lambda": _mask_value}),
            }
        elif strategy == "hash":
            # SHA-256 one-way hash cho mọi entity.
            operators = {
                "DEFAULT": OperatorConfig("hash", {"hash_type": "sha256"}),
            }

        anonymized = self.anonymizer.anonymize(
            text=text,
            analyzer_results=results,
            operators=operators,
        )
        return anonymized.text

    def anonymize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Anonymize toàn bộ DataFrame.
        - Cột text (ho_ten, email): dùng anonymize_text() (qua Presidio pipeline)
        - Cột dia_chi: thay trực tiếp bằng fake (chưa có recognizer địa chỉ VN)
        - Cột cccd, so_dien_thoai: replace trực tiếp bằng fake data (giữ format)
        - Cột bac_si_phu_trach: tên người -> ẩn danh
        - Cột ngay_sinh: generalize -> chỉ giữ năm sinh
        - Cột benh, ket_qua_xet_nghiem: GIỮ NGUYÊN (cần cho model training)
        - Cột patient_id, ngay_kham: GIỮ NGUYÊN (pseudonym đã đủ an toàn)
        """
        df_anon = df.copy()
        n = len(df_anon)

        # 1) Cột text có recognizer -> chạy qua pipeline anonymize_text()
        for col in ("ho_ten", "email"):
            if col in df_anon.columns:
                df_anon[col] = df_anon[col].astype(str).apply(
                    lambda v: self.anonymize_text(v, strategy="replace"))

        # 2) bac_si_phu_trach cũng là tên người -> ẩn danh
        if "bac_si_phu_trach" in df_anon.columns:
            df_anon["bac_si_phu_trach"] = [fake.name() for _ in range(n)]

        # 3) dia_chi: thay trực tiếp bằng địa chỉ giả (1 dòng)
        if "dia_chi" in df_anon.columns:
            df_anon["dia_chi"] = [
                fake.address().replace("\n", ", ") for _ in range(n)]

        # 4) ID columns -> thay trực tiếp, giữ ĐÚNG format hợp lệ
        if "cccd" in df_anon.columns:
            df_anon["cccd"] = [_fake_cccd() for _ in range(n)]
        if "so_dien_thoai" in df_anon.columns:
            df_anon["so_dien_thoai"] = [_fake_phone() for _ in range(n)]

        # 5) ngay_sinh -> generalize chỉ giữ năm
        if "ngay_sinh" in df_anon.columns:
            df_anon["ngay_sinh"] = df_anon["ngay_sinh"].astype(str).apply(
                _generalize_birthyear)

        # benh, ket_qua_xet_nghiem, patient_id, ngay_kham: GIỮ NGUYÊN
        return df_anon

    def calculate_detection_rate(self,
                                  original_df: pd.DataFrame,
                                  pii_columns: list) -> float:
        """
        Tính % PII được detect thành công. Mục tiêu: > 95%

        Logic: với mỗi ô trong pii_columns, kiểm tra detect_pii() có tìm
               thấy ít nhất 1 entity không.
        """
        total = 0
        detected = 0

        for col in pii_columns:
            for value in original_df[col].astype(str):
                total += 1
                results = detect_pii(value, self.analyzer)
                if len(results) > 0:
                    detected += 1

        return detected / total if total > 0 else 0.0
