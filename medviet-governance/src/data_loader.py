# src/data_loader.py
"""
Tiện ích load dữ liệu bệnh nhân.

Lý do tồn tại: khi đọc CSV, pandas suy luận `cccd` và `so_dien_thoai` là
kiểu số nguyên nên ĐÁNH MẤT số 0 ở đầu (vd "0912..." -> 912...). Điều này
phá vỡ regex CCCD (12 số) và phone (bắt đầu bằng 0). Helper này đọc các cột
định danh dưới dạng chuỗi và pad lại số 0 về đúng format chuẩn.
"""
import pandas as pd

# Cột định danh phải giữ nguyên dạng chuỗi (không để pandas ép sang int).
_STR_COLUMNS = ["patient_id", "cccd", "so_dien_thoai"]


def load_patients(path: str = "data/raw/patients_raw.csv") -> pd.DataFrame:
    """
    Đọc CSV bệnh nhân và chuẩn hoá các cột định danh:
      - cccd          -> chuỗi 12 ký tự (pad 0 ở đầu)
      - so_dien_thoai -> chuỗi 10 ký tự (pad 0 ở đầu)
    """
    df = pd.read_csv(path, dtype={c: str for c in _STR_COLUMNS})

    if "cccd" in df.columns:
        df["cccd"] = df["cccd"].astype(str).str.zfill(12)
    if "so_dien_thoai" in df.columns:
        df["so_dien_thoai"] = df["so_dien_thoai"].astype(str).str.zfill(10)

    return df
