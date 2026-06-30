package medviet.data_access

import future.keywords.if

# Chạy: opa test policies/ -v

# --- Admin: full access ---
test_admin_can_delete_patient if {
	allow with input as {"user": {"role": "admin"}, "resource": "patient_data", "action": "delete"}
}

# --- ML Engineer ---
test_ml_engineer_can_read_training if {
	allow with input as {"user": {"role": "ml_engineer"}, "resource": "training_data", "action": "read"}
}

test_ml_engineer_cannot_delete_production if {
	not allow with input as {"user": {"role": "ml_engineer"}, "resource": "production_data", "action": "delete"}
}

test_ml_engineer_cannot_read_patient_data if {
	not allow with input as {"user": {"role": "ml_engineer"}, "resource": "patient_data", "action": "read"}
}

# --- Data Analyst ---
test_analyst_can_read_metrics if {
	allow with input as {"user": {"role": "data_analyst"}, "resource": "aggregated_metrics", "action": "read"}
}

test_analyst_can_write_reports if {
	allow with input as {"user": {"role": "data_analyst"}, "resource": "reports", "action": "write"}
}

test_analyst_cannot_read_patient_data if {
	not allow with input as {"user": {"role": "data_analyst"}, "resource": "patient_data", "action": "read"}
}

# --- Intern ---
test_intern_can_use_sandbox if {
	allow with input as {"user": {"role": "intern"}, "resource": "sandbox_data", "action": "write"}
}

test_intern_cannot_access_production if {
	not allow with input as {"user": {"role": "intern"}, "resource": "training_data", "action": "read"}
}

# --- Data localization (deny-overrides, áp dụng cho cả admin) ---
test_restricted_export_denied_even_for_admin if {
	not allow with input as {
		"user": {"role": "admin"},
		"resource": "patient_data",
		"action": "read",
		"data_classification": "restricted",
		"destination_country": "US",
	}
}

test_restricted_export_to_vn_ok if {
	allow with input as {
		"user": {"role": "admin"},
		"resource": "patient_data",
		"action": "read",
		"data_classification": "restricted",
		"destination_country": "VN",
	}
}
