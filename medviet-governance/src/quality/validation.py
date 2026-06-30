# src/quality/validation.py
"""
Data Quality Validation.

`build_patient_expectation_suite()` dùng Great Expectations (fluent API ~0.17).
Import GX được bọc try/except để module vẫn import được khi chưa cài GX —
phần `validate_anonymized_data()` chạy thuần pandas, không phụ thuộc GX.
"""
import re

import pandas as pd

try:
    import great_expectations as gx
    _HAS_GX = True
except Exception:  # pragma: no cover - chỉ chạy khi thiếu GX
    gx = None
    _HAS_GX = False

# Danh sách bệnh hợp lệ và regex email dùng chung.
VALID_CONDITIONS = ["Tiểu đường", "Huyết áp cao", "Tim mạch", "Khỏe mạnh"]
EMAIL_REGEX = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
CCCD_REGEX = r"^\d{12}$"

RAW_CSV = "data/raw/patients_raw.csv"


def _read_patients(path: str) -> pd.DataFrame:
    """Đọc CSV giữ nguyên format cccd / so_dien_thoai (12 / 10 số)."""
    df = pd.read_csv(path, dtype={"patient_id": str, "cccd": str,
                                  "so_dien_thoai": str})
    if "cccd" in df.columns:
        df["cccd"] = df["cccd"].astype(str).str.zfill(12)
    if "so_dien_thoai" in df.columns:
        df["so_dien_thoai"] = df["so_dien_thoai"].astype(str).str.zfill(10)
    return df


def build_patient_expectation_suite():
    """
    Tạo expectation suite cho patient data (Great Expectations).
    """
    if not _HAS_GX:
        raise RuntimeError(
            "great_expectations chưa cài. Chạy: pip install great-expectations")

    context = gx.get_context()
    suite = context.add_expectation_suite("patient_data_suite")

    # Lấy validator
    df = _read_patients(RAW_CSV)
    validator = context.sources.pandas_default.read_dataframe(df)

    # --- Các expectations ---

    # 1. patient_id không được null
    validator.expect_column_values_to_not_be_null("patient_id")

    # 2. cccd phải có đúng 12 ký tự
    validator.expect_column_value_lengths_to_equal(
        column="cccd",
        value=12,
    )

    # 3. ket_qua_xet_nghiem phải trong khoảng [0, 50]
    validator.expect_column_values_to_be_between(
        column="ket_qua_xet_nghiem",
        min_value=0,
        max_value=50,
    )

    # 4. benh phải thuộc danh sách hợp lệ
    validator.expect_column_values_to_be_in_set(
        column="benh",
        value_set=VALID_CONDITIONS,
    )

    # 5. email phải match regex pattern
    validator.expect_column_values_to_match_regex(
        column="email",
        regex=EMAIL_REGEX,
    )

    # 6. Không được có duplicate patient_id
    validator.expect_column_values_to_be_unique(column="patient_id")

    validator.save_expectation_suite()
    return suite


def validate_anonymized_data(filepath: str, raw_filepath: str = RAW_CSV) -> dict:
    """
    Validate anonymized data (thuần pandas, không cần GX).
    Trả về dict: {"success": bool, "failed_checks": list, "stats": dict}
    """
    df = pd.read_csv(filepath, dtype={"patient_id": str, "cccd": str,
                                      "so_dien_thoai": str})
    results = {
        "success": True,
        "failed_checks": [],
        "stats": {
            "total_rows": len(df),
            "columns": list(df.columns),
        },
    }

    # Check 1: cccd phải là ĐÚNG 12 chữ số (pseudonym hợp lệ), không null.
    # Đọc bằng dtype=str ở trên nên giữ nguyên số 0 đầu; không pad để bắt
    # được các giá trị sai định dạng (vd quá ngắn).
    if "cccd" in df.columns:
        cccd = df["cccd"].astype(str)
        if not cccd.str.match(CCCD_REGEX).all():
            results["failed_checks"].append(
                "cccd: có giá trị không đúng định dạng 12 chữ số")

    # Check 2: không có null ở các cột quan trọng.
    important_cols = [c for c in ("patient_id", "benh", "ket_qua_xet_nghiem")
                      if c in df.columns]
    for col in important_cols:
        if df[col].isnull().any():
            results["failed_checks"].append(f"{col}: chứa giá trị null")

    # Check 3: số rows phải bằng original.
    try:
        raw_rows = len(pd.read_csv(raw_filepath))
        results["stats"]["raw_rows"] = raw_rows
        if len(df) != raw_rows:
            results["failed_checks"].append(
                f"row count {len(df)} != original {raw_rows}")
    except FileNotFoundError:
        results["failed_checks"].append("không tìm thấy raw file để so sánh")

    # Check 4 (bonus): benh phải thuộc tập hợp lệ.
    if "benh" in df.columns:
        invalid = set(df["benh"].dropna().unique()) - set(VALID_CONDITIONS)
        if invalid:
            results["failed_checks"].append(f"benh không hợp lệ: {invalid}")

    results["success"] = len(results["failed_checks"]) == 0
    return results
