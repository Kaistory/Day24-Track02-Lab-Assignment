# scripts/anonymize_data.py
"""
Pipeline ẩn danh: đọc data/raw/patients_raw.csv -> ẩn danh -> ghi
data/processed/patients_anonymized.csv.

Chạy: python scripts/anonymize_data.py
"""
import os
import sys

# Cho phép `import src...` khi chạy trực tiếp file này.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.pii.anonymizer import MedVietAnonymizer
from src.data_loader import load_patients

RAW = "data/raw/patients_raw.csv"
OUT = "data/processed/patients_anonymized.csv"


def main():
    df = load_patients(RAW)
    print(f"Loaded {len(df)} raw records")

    anonymizer = MedVietAnonymizer()

    # Báo cáo detection rate trước khi ẩn danh.
    pii_cols = ["ho_ten", "cccd", "so_dien_thoai", "email"]
    rate = anonymizer.calculate_detection_rate(df, pii_cols)
    print(f"PII detection rate: {rate:.2%}")

    df_anon = anonymizer.anonymize_dataframe(df)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    df_anon.to_csv(OUT, index=False, encoding="utf-8")
    print(f"Wrote anonymized data -> {OUT}")
    print(df_anon[["patient_id", "ho_ten", "cccd",
                   "so_dien_thoai", "email", "benh"]].head(3).to_string())


if __name__ == "__main__":
    main()
