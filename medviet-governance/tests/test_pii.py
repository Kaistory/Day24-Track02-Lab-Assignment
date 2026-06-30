# tests/test_pii.py
import pytest
import pandas as pd

from src.pii.anonymizer import MedVietAnonymizer
from src.data_loader import load_patients


@pytest.fixture(scope="module")
def anonymizer():
    # scope="module": chỉ build analyzer 1 lần cho cả file (đỡ tốn thời gian).
    return MedVietAnonymizer()


@pytest.fixture
def sample_df():
    # Dùng load_patients() để giữ số 0 ở đầu của cccd / so_dien_thoai
    # (pd.read_csv mặc định ép sang int và làm mất số 0 đầu).
    return load_patients("data/raw/patients_raw.csv").head(50)


class TestPIIDetection:

    def test_cccd_detected(self, anonymizer):
        text = "Bệnh nhân Nguyen Van A, CCCD: 012345678901"
        results = anonymizer.analyzer.analyze(text=text, language="vi",
                                               entities=["VN_CCCD"])
        # Phải phát hiện ít nhất 1 CCCD.
        assert len(results) >= 1
        assert results[0].entity_type == "VN_CCCD"

    def test_phone_detected(self, anonymizer):
        text = "Liên hệ: 0912345678"
        results = anonymizer.analyzer.analyze(text=text, language="vi",
                                               entities=["VN_PHONE"])
        assert len(results) >= 1
        assert results[0].entity_type == "VN_PHONE"
        assert text[results[0].start:results[0].end] == "0912345678"

    def test_email_detected(self, anonymizer):
        text = "Email: nguyenvana@gmail.com"
        results = anonymizer.analyzer.analyze(text=text, language="vi",
                                               entities=["EMAIL_ADDRESS"])
        assert len(results) >= 1
        assert results[0].entity_type == "EMAIL_ADDRESS"

    def test_person_detected(self, anonymizer):
        text = "Bệnh nhân Trần Thị Bích Ngọc đến khám"
        results = anonymizer.analyzer.analyze(text=text, language="vi",
                                               entities=["PERSON"])
        assert len(results) >= 1
        assert results[0].entity_type == "PERSON"

    # --- TASK QUAN TRỌNG ---
    def test_detection_rate_above_95_percent(self, anonymizer, sample_df):
        """Pipeline phải đạt >95% detection rate."""
        pii_columns = ["ho_ten", "cccd", "so_dien_thoai", "email"]
        rate = anonymizer.calculate_detection_rate(sample_df, pii_columns)
        print(f"\nDetection rate: {rate:.2%}")
        assert rate >= 0.95, f"Detection rate {rate:.2%} < 95%"


class TestAnonymization:

    def test_pii_not_in_output(self, anonymizer, sample_df):
        """Sau anonymization, không còn CCCD gốc trong output."""
        df_anon = anonymizer.anonymize_dataframe(sample_df)
        serialized = df_anon.astype(str).to_csv(index=False)
        for original_cccd in sample_df["cccd"]:
            # CCCD gốc không được xuất hiện ở bất kỳ đâu trong output.
            assert str(original_cccd) not in serialized

    def test_phone_not_in_output(self, anonymizer, sample_df):
        """Sau anonymization, không còn số ĐT gốc trong output."""
        df_anon = anonymizer.anonymize_dataframe(sample_df)
        serialized = df_anon.astype(str).to_csv(index=False)
        for original_phone in sample_df["so_dien_thoai"]:
            assert str(original_phone) not in serialized

    def test_non_pii_columns_unchanged(self, anonymizer, sample_df):
        """Cột benh và ket_qua_xet_nghiem phải giữ nguyên."""
        df_anon = anonymizer.anonymize_dataframe(sample_df)
        assert list(df_anon["benh"]) == list(sample_df["benh"])
        assert list(df_anon["ket_qua_xet_nghiem"]) == \
            list(sample_df["ket_qua_xet_nghiem"])
        # patient_id (pseudonym) cũng được giữ nguyên.
        assert list(df_anon["patient_id"]) == list(sample_df["patient_id"])


class TestAnonymizationStrategies:

    def test_mask_strategy(self, anonymizer):
        out = anonymizer.anonymize_text("CCCD 012345678901", strategy="mask")
        assert "012345678901" not in out
        assert "*" in out

    def test_hash_strategy(self, anonymizer):
        out = anonymizer.anonymize_text("Email: abc@example.com",
                                        strategy="hash")
        assert "abc@example.com" not in out

    def test_replace_strategy(self, anonymizer):
        out = anonymizer.anonymize_text("SĐT 0912345678", strategy="replace")
        assert "0912345678" not in out
