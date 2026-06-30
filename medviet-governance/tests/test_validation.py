# tests/test_validation.py
import pandas as pd
import pytest

from src.quality.validation import (
    validate_anonymized_data,
    build_patient_expectation_suite,
    _HAS_GX,
)

ANON = "data/processed/patients_anonymized.csv"
RAW = "data/raw/patients_raw.csv"


def test_validate_anonymized_success():
    result = validate_anonymized_data(ANON, RAW)
    assert result["success"] is True, result["failed_checks"]
    assert result["stats"]["total_rows"] == result["stats"]["raw_rows"]


def test_validate_detects_problems(tmp_path):
    # Tạo data hỏng: thiếu rows + cccd sai định dạng + null.
    df = pd.DataFrame({
        "patient_id": ["a", "b"],
        "cccd": ["123", "098765432109"],          # "123" sai (không đủ 12 số)
        "benh": ["Tiểu đường", None],             # null
        "ket_qua_xet_nghiem": [5.0, 6.0],
    })
    bad = tmp_path / "bad.csv"
    df.to_csv(bad, index=False)
    result = validate_anonymized_data(str(bad), RAW)
    assert result["success"] is False
    # Phải bắt được: cccd sai, benh null, và row count khác original.
    joined = " ".join(result["failed_checks"])
    assert "cccd" in joined
    assert "benh" in joined
    assert "row count" in joined


@pytest.mark.skipif(not _HAS_GX, reason="great_expectations chưa được cài")
def test_build_expectation_suite():
    suite = build_patient_expectation_suite()
    assert suite is not None
