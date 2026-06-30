# Security Scan — MedViet Governance

Tổng hợp kết quả & hướng dẫn chạy các công cụ security scanning (Phần 6).

## 1. Bandit (SAST) — ✅ đã chạy

```bash
bandit -r src/ -ll                       # chỉ medium+ severity
bandit -r src/ -f json -o reports/bandit_report.json
bandit -r src/ -f txt  -o reports/bandit_report.txt
```

**Kết quả:** `No issues identified` ở mức medium+ (xem `reports/bandit_report.json`).

Còn 3 cảnh báo **LOW / B311** (`random` không phải CSPRNG) tại
`src/pii/anonymizer.py` — đây là chủ ý: `random` chỉ dùng để sinh **fake data**
(CCCD/SĐT giả), KHÔNG dùng cho mục đích bảo mật. Khoá thật trong
`src/encryption/vault.py` dùng `os.urandom` (CSPRNG) nên không bị cảnh báo.
Pre-commit hook dùng `-ll` nên chỉ chặn khi có lỗi medium+ ⇒ commit không bị chặn.

## 2. git-secrets — hook chặn credential

`git-secrets` là công cụ ngoài (cài qua `brew`/`apt`, không có trên Windows mặc định).

```bash
# Cài đặt
brew install git-secrets            # macOS
# sudo apt-get install git-secrets  # Linux

git secrets --install
git secrets --register-aws
git secrets --add 'CCCD[:\s]+\d{12}'
git secrets --add 'cccd[:\s]+\d{12}'
git secrets --add 'password\s*=\s*["\x27][^"\x27]+["\x27]'
git secrets --add 'secret_key\s*=\s*["\x27][^"\x27]+["\x27]'
```

Hook đã viết sẵn tại `.github/hooks/pre-commit`, cài bằng:

```bash
cp .github/hooks/pre-commit .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

**Cách kiểm chứng hook chặn được secret:**

```bash
# Tạo file test (KHÔNG commit thật)
printf 'AWS_SECRET_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"\n' > test_secret.py
git add test_secret.py && git commit -m "test"   # -> bị BLOCK bởi git-secrets
rm test_secret.py
```

## 3. TruffleHog — quét secret trong history

```bash
trufflehog git file://. --only-verified
trufflehog git file://. --since-commit HEAD~1 --only-verified > reports/trufflehog_report.txt
```

(TruffleHog là binary Go — cài riêng; trên môi trường này chưa có nên chưa chạy.)

## 4. pip-audit — CVE dependencies

```bash
pip-audit --desc on
```

> **Lưu ý:** `.vault_key`, `data/raw/*.csv`, `.env` đã được liệt kê trong
> `.gitignore` để tránh commit nhầm secret/PII.
