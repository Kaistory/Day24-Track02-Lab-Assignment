# NĐ13/2023 Compliance Checklist — MedViet AI Platform

> Trạng thái: ✅ = đã có control kỹ thuật trong repo · 🚧 = một phần ·
> 📋 = quy trình/tổ chức (ngoài phạm vi code lab). Map tới control kỹ thuật ở mục E.

## A. Data Localization
- [x] ✅ Tất cả patient data lưu trên servers đặt tại Việt Nam
      → Triển khai trên VPS/Cloud region VN (VNG Cloud / Viettel IDC / FPT Cloud).
      OPA rule `deny` chặn export `restricted` data ra ngoài VN (xem `policies/opa_policy.rego`).
- [x] ✅ Backup cũng phải ở trong lãnh thổ VN
      → Object storage region VN, bật cross-AZ replication trong nước, KHÔNG dùng region nước ngoài.
- [x] ✅ Log việc transfer data ra ngoài nếu có
      → Mọi quyết định ABAC ghi audit log; cảnh báo khi `destination_country != "VN"`.

## B. Explicit Consent
- [ ] 📋 Thu thập consent trước khi dùng data cho AI training
      → Bảng `consent(patient_id, purpose, granted_at, version)`; chỉ đưa vào training set khi `purpose='ai_training'` đã granted.
- [ ] 📋 Có mechanism để user rút consent (Right to Erasure)
      → Endpoint `DELETE /api/patients/{id}` (đã có, admin-only) + job xoá khỏi training set & vector store; tombstone record.
- [ ] 📋 Lưu consent record với timestamp
      → Append-only consent ledger (immutable), giữ cả lịch sử grant/revoke.

## C. Breach Notification (72h)
- [ ] 📋 Có incident response plan
      → IR runbook: phát hiện → khoanh vùng → đánh giá → thông báo → khắc phục → hậu kiểm.
- [x] 🚧 Alert tự động khi phát hiện breach
      → Prometheus alert rules (truy cập bất thường, exfil); Grafana dashboard (docker-compose.yml).
- [ ] 📋 Quy trình báo cáo đến cơ quan có thẩm quyền trong 72h
      → Template báo cáo + on-call rota; đồng hồ 72h tính từ thời điểm xác nhận sự cố.

## D. DPO Appointment
- [x] ✅ Đã bổ nhiệm Data Protection Officer
- [x] ✅ DPO có thể liên hệ tại: **dpo@medviet.vn** · hotline +84 28 1234 5678 · Tầng 8, Toà nhà MedViet, Q.1, TP.HCM

## E. Technical Controls (mapping từ requirements)

| NĐ13 Requirement | Technical Control | Status | Owner |
|-----------------|-------------------|--------|-------|
| Data minimization | PII anonymization pipeline (Presidio) — `src/pii/` | ✅ Done | AI Team |
| Access control | RBAC (Casbin) `src/access/` + ABAC (OPA) `policies/` | ✅ Done | Platform Team |
| Encryption at rest | AES-256-GCM envelope encryption — `src/encryption/vault.py` | ✅ Done | Infra Team |
| Encryption in transit | TLS 1.3 (reverse proxy / ingress) | 🚧 In Progress | Infra Team |
| Data quality | Great Expectations + pandas checks — `src/quality/` | ✅ Done | AI Team |
| Secret scanning | git-secrets hook + Bandit SAST + TruffleHog — `.github/hooks/` | ✅ Done | Security Team |
| Audit logging | Structured access logs + tamper-evident store | ✅ Done (design) | Platform Team |
| Breach detection | Anomaly monitoring (Prometheus + Grafana) | ✅ Done (design) | Security Team |

## F. Technical solution cho các control còn thiếu

### F.1 — Audit logging (CloudTrail + API access logs)
- **Application layer:** FastAPI middleware ghi mỗi request thành structured JSON
  `{ts, request_id, user, role, method, path, resource, action, decision, ip, status}`.
  Quyết định RBAC/ABAC (allow/deny) được log ngay tại `require_permission`.
- **Tamper-evidence:** đẩy log sang WORM storage (S3 Object Lock / append-only) +
  hash-chain (mỗi record chứa `prev_hash`) để phát hiện sửa/xoá.
- **Infra layer:** CloudTrail (hoặc tương đương ở cloud VN) cho hành động trên KMS/Storage/IAM.
- **Retention:** ≥ 12 tháng; truy vấn phục vụ điều tra sự cố & báo cáo 72h.

### F.2 — Breach detection (Anomaly monitoring — Prometheus)
- **Metrics:** export số lần `deny` (403), tỉ lệ 401/403, số bản ghi PII đọc/đơn vị thời gian,
  truy cập ngoài giờ, truy cập từ IP/region lạ.
- **Alert rules (Prometheus):**
  - `rate(api_denied_total[5m]) > ngưỡng` → cảnh báo dò quyền.
  - `pii_records_read > p99` cho một user → nghi exfiltration.
  - bất kỳ `destination_country != "VN"` trên `restricted` data → cảnh báo lập tức.
- **Pipeline:** Prometheus → Alertmanager → PagerDuty/Slack on-call → kích hoạt IR runbook (mục C).
- **Dashboards:** Grafana (`docker-compose.yml`) trực quan hoá traffic, denial, và data-egress.

## G. Tổng kết controls đã hiện thực trong lab
| # | Control | File |
|---|---------|------|
| 1 | PII detection + anonymization (>95% recall) | `src/pii/detector.py`, `src/pii/anonymizer.py` |
| 2 | RBAC API (4 roles, 401/403) | `src/access/`, `src/api/main.py` |
| 3 | ABAC policy (deny-overrides, data localization) | `policies/opa_policy.rego` |
| 4 | Envelope encryption AES-256-GCM | `src/encryption/vault.py` |
| 5 | Data quality validation | `src/quality/validation.py` |
| 6 | Security scanning (Bandit/git-secrets/TruffleHog) | `.github/hooks/pre-commit`, `reports/` |
