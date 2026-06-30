# src/api/main.py
from fastapi import FastAPI, Depends
import pandas as pd

from src.access.rbac import get_current_user, require_permission
from src.pii.anonymizer import MedVietAnonymizer
from src.data_loader import load_patients

app = FastAPI(title="MedViet Data API", version="1.0.0")
anonymizer = MedVietAnonymizer()

RAW_CSV = "data/raw/patients_raw.csv"


# --- ENDPOINT 1 ---
@app.get("/api/patients/raw")
@require_permission(resource="patient_data", action="read")
async def get_raw_patients(
    current_user: dict = Depends(get_current_user)
):
    """
    Trả về raw patient data (chỉ admin được phép).
    Load từ data/raw/patients_raw.csv, trả về 10 records đầu tiên.
    """
    df = load_patients(RAW_CSV).head(10)
    return {
        "requested_by": current_user["username"],
        "count": len(df),
        "records": df.to_dict(orient="records"),
    }


# --- ENDPOINT 2 ---
@app.get("/api/patients/anonymized")
@require_permission(resource="training_data", action="read")
async def get_anonymized_patients(
    current_user: dict = Depends(get_current_user)
):
    """
    Trả về anonymized data (ml_engineer và admin được phép).
    Load raw data -> anonymize -> trả về JSON (20 records để giữ tốc độ).
    """
    df = load_patients(RAW_CSV).head(20)
    df_anon = anonymizer.anonymize_dataframe(df)
    return {
        "requested_by": current_user["username"],
        "count": len(df_anon),
        "records": df_anon.to_dict(orient="records"),
    }


# --- ENDPOINT 3 ---
@app.get("/api/metrics/aggregated")
@require_permission(resource="aggregated_metrics", action="read")
async def get_aggregated_metrics(
    current_user: dict = Depends(get_current_user)
):
    """
    Trả về aggregated metrics (data_analyst, ml_engineer, admin).
    Số bệnh nhân theo từng loại bệnh (KHÔNG có PII).
    """
    df = load_patients(RAW_CSV)
    by_condition = df["benh"].value_counts().to_dict()
    return {
        "requested_by": current_user["username"],
        "total_patients": int(len(df)),
        "patients_by_condition": {k: int(v) for k, v in by_condition.items()},
        "avg_test_result": round(float(df["ket_qua_xet_nghiem"].mean()), 2),
    }


# --- ENDPOINT 4 ---
@app.delete("/api/patients/{patient_id}")
@require_permission(resource="patient_data", action="delete")
async def delete_patient(
    patient_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Chỉ admin được xóa. Các role khác nhận 403 (từ require_permission).
    """
    return {
        "status": "deleted",
        "patient_id": patient_id,
        "deleted_by": current_user["username"],
    }


@app.get("/health")
async def health():
    return {"status": "ok", "service": "MedViet Data API"}
