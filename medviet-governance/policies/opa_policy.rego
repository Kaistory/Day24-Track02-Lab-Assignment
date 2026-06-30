package medviet.data_access

import future.keywords.if
import future.keywords.in

# =========================================================================
# ABAC policy cho MedViet — mẫu "deny-overrides".
# Quyết định cuối: ALLOW nếu có grant (role_allow) VÀ không bị deny.
# Truy vấn: data.medviet.data_access.allow
# =========================================================================

# Default: deny all
default allow := false

allow if {
	role_allow
	not deny
}

# -------------------------------------------------------------------------
# POSITIVE GRANTS (role_allow)
# -------------------------------------------------------------------------

# Admin được phép tất cả
role_allow if {
	input.user.role == "admin"
}

# ML Engineer: đọc/ghi training data, model artifacts; đọc aggregated metrics
role_allow if {
	input.user.role == "ml_engineer"
	input.resource in {"training_data", "model_artifacts", "aggregated_metrics"}
	input.action in {"read", "write"}
}

# Data Analyst: CHỈ đọc aggregated metrics và viết reports
role_allow if {
	input.user.role == "data_analyst"
	input.resource == "aggregated_metrics"
	input.action == "read"
}

role_allow if {
	input.user.role == "data_analyst"
	input.resource == "reports"
	input.action == "write"
}

# Intern: CHỈ được access sandbox
role_allow if {
	input.user.role == "intern"
	input.resource == "sandbox_data"
	input.action in {"read", "write"}
}

# -------------------------------------------------------------------------
# HARD DENIALS (deny) — luôn override mọi grant ở trên
# -------------------------------------------------------------------------

# ML Engineer KHÔNG được delete production data
deny if {
	input.user.role == "ml_engineer"
	input.resource == "production_data"
	input.action == "delete"
}

# Data localization (NĐ13): không ai được export restricted data ra ngoài VN
deny if {
	input.data_classification == "restricted"
	input.destination_country != "VN"
}
