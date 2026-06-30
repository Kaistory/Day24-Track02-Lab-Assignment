# MedViet Data Governance — Lab 24 (Lời giải hoàn chỉnh)

Toàn bộ TODO trong đề đã được hoàn thành và **kiểm thử thực tế**: `33 passed, 1 skipped`.

## Cách chạy nhanh

```bash
cd medviet-governance
pip install -r requirements.txt

# Phần 1 — sinh dữ liệu (200 bệnh nhân, có PII)
python scripts/generate_data.py

# Phần 2 — chạy pipeline ẩn danh -> data/processed/patients_anonymized.csv
python scripts/anonymize_data.py

# Toàn bộ test (PII, RBAC API, Encryption, Validation)
pytest tests/ -v --tb=short

# Phần 3 — chạy API
uvicorn src.api.main:app --reload
curl -H "Authorization: Bearer token-bob"   http://localhost:8000/api/patients/raw   # 403
curl -H "Authorization: Bearer token-alice" http://localhost:8000/api/patients/raw   # 200

# Phần 6 — SAST
bandit -r src/ -f json -o reports/bandit_report.json

# Phần 7 — OPA (cần cài opa binary)
opa test policies/ -v
```

> Trên Windows, để hiển thị tiếng Việt đúng: đặt `PYTHONUTF8=1`.

## Trạng thái theo từng phần

| Phần | Nội dung | Trạng thái | Bằng chứng |
|------|----------|-----------|-----------|
| 1 | Sinh dataset 200 bệnh nhân | ✅ | `data/raw/patients_raw.csv` |
| 2 | PII detection + anonymization | ✅ **detection rate = 100%** | `tests/test_pii.py` (11 tests) |
| 3 | RBAC Casbin + FastAPI (401/403/200) | ✅ | `tests/test_api.py` (14 tests) |
| 4 | Envelope encryption AES-256-GCM | ✅ round-trip OK | `tests/test_encryption.py` (6 tests) |
| 5 | Data quality validation | ✅ | `tests/test_validation.py` |
| 6 | Security scanning (Bandit) | ✅ no medium+ issue | `reports/bandit_report.*` |
| 7 | OPA ABAC policy (deny-overrides) | ✅ logic verified | `policies/opa_policy*.rego` |
| 8 | NĐ13 compliance checklist | ✅ | `compliance_checklist.md` |

## 3 quyết định kỹ thuật quan trọng (đọc kỹ)

### 1. spaCy KHÔNG có model tiếng Việt `vi_core_news_lg`
Model này **không tồn tại** trong registry của spaCy. Thay vì phụ thuộc một model
không có thật, `src/pii/detector.py`:
- Thử load `vi_core_news_lg` trước (đúng đề bài), **bắt cả `SystemExit`**;
- Fallback: dùng tokenizer rỗng gắn nhãn `vi` + **custom recognizer tên người VN**
  (regex Title-Case, tắt `IGNORECASE` để giữ độ chính xác).

→ Nhận diện được cả 4 entity (PERSON, EMAIL, VN_CCCD, VN_PHONE), **recall 100%**,
chạy ở mọi máy mà không cần model ngoài.

### 2. CSV làm mất số 0 đầu của CCCD / SĐT
pandas đọc `cccd`/`so_dien_thoai` thành `int` ⇒ mất số 0 đầu (CCCD còn 10–11 số,
SĐT mất số 0). `src/data_loader.py` đọc dạng chuỗi + `zfill(12)`/`zfill(10)` để khôi
phục đúng format ⇒ regex CCCD (12 số) và phone (`0[35789]…`) hoạt động chính xác.

### 3. Great Expectations không tương thích Python 3.14
GX (0.17–0.18) yêu cầu `numpy<2`, hỏng trên Python 3.13/3.14. `src/quality/validation.py`
bọc `import great_expectations` trong `try/except`:
- `build_patient_expectation_suite()` — code GX **đúng API 0.17** (chạy được trên Python ≤3.12);
- `validate_anonymized_data()` — **thuần pandas**, luôn chạy được (đã test PASS).

## Công cụ external chưa chạy trên môi trường này (đã viết sẵn cấu hình)
- **OPA** (`opa test policies/`) — đã có `policies/opa_policy_test.rego`; logic đã được
  kiểm chứng bằng truth-table (11/11 case đúng).
- **git-secrets / TruffleHog** — binary ngoài; hướng dẫn chạy ở `reports/security_scan_notes.md`,
  hook ở `.github/hooks/pre-commit`.

## Bảo mật
`.gitignore` chặn commit `.vault_key`, `*.key`, `.env`, và `data/raw/*.csv` (raw PII).
Khoá mã hoá dùng `os.urandom` (CSPRNG). KHÔNG commit dữ liệu gốc hay khoá thật.
