# Ferrium Logistics — Test dei guardrail architetturali
# Esecuzione: opa test policies -v
package ferrium.guardrails

import rego.v1

valid_request := {
    "apiVersion": "ferrium.example/v1",
    "kind": "ArchitectureReviewRequest",
    "metadata": {
        "request_id": "AR-2027-014",
        "title": "Last Mile & POD Service",
        "submitted_by": "mario.rossi@ferrium.example",
        "submitted_at": "2027-01-15",
        "pr_url": "https://github.com/D-K-oss/Ferrium/pull/0",
    },
    "workload": {
        "name": "lastmile-svc",
        "kind": "service",
        "description": "Gestisce task di consegna, tentativi di consegna e POD.",
        "change_type": "new_service",
        "environment": "prod",
        "domain": "Last Mile",
        "capability_ids": ["C05"],
        "tier": 1,
        "owner": "team-lastmile@ferrium.example",
        "tags": {
            "cost_center": "CC-4200-LastMile",
            "capability_id": "C05",
            "product_team": "last-mile-platform",
            "service": "lastmile-svc",
            "environment": "prod",
            "owner": "team-lastmile@ferrium.example",
            "data_classification": "confidential",
            "budget_code": "OPEX-2027-Q2-LM",
        },
    },
    "api": {
        "exposed": true,
        "contract": "openapi/lastmile-v1.yaml",
        "version": "v1",
        "auth": "oauth2.1",
        "owner": "team-lastmile@ferrium.example",
        "deprecation_policy": "Finestra minima 6 mesi; header Deprecation e Sunset.",
        "tier": 1,
        "direct_db_access": false,
        "integration_style": "both",
        "notes": "API sincrone per Driver App; eventi delivery.* su Event Hubs.",
    },
    "security": {
        "secrets_in_code": false,
        "encryption_at_rest": true,
        "encryption_in_transit": true,
        "private_endpoint": true,
        "data_classification": "confidential",
        "region": "eu-italynorth",
        "dlp": true,
    },
    "data": {
        "is_data_product": true,
        "owner": "data-lastmile@ferrium.example",
        "freshness_minutes": 15,
        "quality_checks": [
            "not_null:delivery_id",
            "accepted_values:status",
            "freshness:<15m",
        ],
        "retention_days": 365,
        "contains_pii": true,
        "source_systems": ["S6", "S7"],
    },
    "resilience": {
        "tier": 1,
        "slo_availability": "99.9%",
        "rto_minutes": 240,
        "rpo_minutes": 15,
        "dr_tested": true,
        "fallback": "Piano di dispatch precedente e coda di rielaborazione.",
        "circuit_breaker": true,
        "timeout_ms": 2000,
        "retries": "2 tentativi con jitter e budget.",
    },
    "ai": {
        "used": false,
        "use_case_id": "",
        "production": false,
        "risk_tier": "R1",
        "model_id": "",
        "model_version": "",
        "provider_allowlisted": true,
        "token_budget_eur": 0,
        "kill_switch": false,
        "eval_suite": "",
        "human_oversight": false,
        "dpia_ref": "",
        "fria_ref": "",
        "training_on_ferrium_data": false,
        "eu_residency": true,
        "contains_pii": false,
    },
    "finops": {
        "annual_run_cost_eur": 95000,
        "one_off_cost_eur": 150000,
        "delta_vs_current_eur": 45000,
        "budget_approved_by": "CFO delegate - OPEX 2027",
        "chargeback_model": "chargeback",
    },
    "legacy": {
        "new_module_on_a01": false,
        "replaces": ["A04"],
        "decommissioning_plan": "A04 dismesso entro Q3 2027.",
    },
    "adr": {
        "required": false,
        "path": "",
        "related": ["ADR-0002", "ADR-0006"],
    },
    "conditions": [],
    "review": {
        "requested_tier": null,
        "sla_days": null,
    },
}

ai_request := object.union(valid_request, {
    "ai": {
        "used": true,
        "use_case_id": "UC-014-document-extraction",
        "production": true,
        "risk_tier": "R2",
        "model_id": "gpt-4.1-mini",
        "model_version": "2026-05",
        "provider_allowlisted": true,
        "token_budget_eur": 45000,
        "kill_switch": true,
        "eval_suite": "eval/docs-extract-golden-v2",
        "human_oversight": true,
        "dpia_ref": "DPIA-2027-004",
        "fria_ref": "",
        "training_on_ferrium_data": false,
        "eu_residency": true,
        "contains_pii": true,
    },
})

# ── Helper di mutazione per i test ───────────────────────────────────────────

with_section(req, name, value) := object.union(object.remove(req, {name}), {name: value})
replace_fields(obj, updates) := object.union(object.remove(obj, object.keys(updates)), updates)

with_workload(req, values) := with_section(req, "workload", replace_fields(req.workload, values))
with_api(req, values) := with_section(req, "api", object.union(req.api, values))
with_security(req, values) := with_section(req, "security", object.union(req.security, values))
with_data(req, values) := with_section(req, "data", object.union(req.data, values))
with_resilience(req, values) := with_section(req, "resilience", object.union(req.resilience, values))
with_ai(req, values) := with_section(req, "ai", object.union(req.ai, values))
with_legacy(req, values) := with_section(req, "legacy", object.union(req.legacy, values))
with_adr(req, values) := with_section(req, "adr", object.union(req.adr, values))

with_tag_removed(req, tag) := with_workload(req, {
    "tags": object.remove(req.workload.tags, {tag}),
})

with_tag_value(req, tag, value) := with_workload(req, {
    "tags": object.union(req.workload.tags, {tag: value}),
})

has_message(results, fragment) if {
    some msg in results
    contains(msg, fragment)
}

# ── Test: caso conforme ─────────────────────────────────────────────────────

test_valid_request_has_no_denials if {
    results := deny with input as valid_request
    count(results) == 0
}

test_valid_ai_request_has_no_denials if {
    results := deny with input as ai_request
    count(results) == 0
}

test_high_cost_delta_warns_but_does_not_deny if {
    req := with_section(valid_request, "finops", object.union(valid_request.finops, {"delta_vs_current_eur": 150000}))
    warnings := warn with input as req
    has_message(warnings, "FIN-002")
    denials := deny with input as req
    count(denials) == 0
}

# ── FIN-001 / FIN-002 ───────────────────────────────────────────────────────

test_missing_finops_tag_denied if {
    req := with_tag_removed(valid_request, "budget_code")
    results := deny with input as req
    has_message(results, "FIN-001")
    has_message(results, "budget_code")
}

test_empty_finops_tag_denied if {
    req := with_tag_value(valid_request, "cost_center", "")
    results := deny with input as req
    has_message(results, "FIN-001")
}

test_invalid_capability_denied if {
    req := with_tag_value(valid_request, "capability_id", "C99")
    results := deny with input as req
    has_message(results, "capability_id non valido")
}

test_prod_without_budget_approval_denied if {
    req := with_section(valid_request, "finops", object.union(valid_request.finops, {"budget_approved_by": ""}))
    results := deny with input as req
    has_message(results, "FIN-002")
}

# ── API-* / SEC-* ───────────────────────────────────────────────────────────

test_exposed_api_without_contract_denied if {
    req := with_api(valid_request, {"contract": ""})
    results := deny with input as req
    has_message(results, "API-001")
}

test_exposed_api_without_owner_denied if {
    req := with_api(valid_request, {"owner": ""})
    results := deny with input as req
    has_message(results, "API-003")
}

test_exposed_api_without_deprecation_policy_denied if {
    req := with_api(valid_request, {"deprecation_policy": ""})
    results := deny with input as req
    has_message(results, "API-003")
}

test_weak_api_auth_denied if {
    req := with_api(valid_request, {"auth": "api_key"})
    results := deny with input as req
    has_message(results, "SEC-001")
}

test_direct_db_access_denied if {
    req := with_api(valid_request, {"direct_db_access": true})
    results := deny with input as req
    has_message(results, "API-002")
}

test_secrets_in_code_denied if {
    req := with_security(valid_request, {"secrets_in_code": true})
    results := deny with input as req
    has_message(results, "SEC-002")
}

test_missing_encryption_at_rest_in_prod_denied if {
    req := with_security(valid_request, {"encryption_at_rest": false})
    results := deny with input as req
    has_message(results, "SEC-002")
}

test_confidential_data_without_private_endpoint_denied if {
    req := with_security(valid_request, {"private_endpoint": false})
    results := deny with input as req
    has_message(results, "SEC-003")
}

test_non_eu_region_denied if {
    req := with_security(valid_request, {"region": "us-east-1"})
    results := deny with input as req
    has_message(results, "SEC-003")
}

# ── DATA-* ──────────────────────────────────────────────────────────────────

test_data_product_without_owner_denied if {
    req := with_data(valid_request, {"owner": ""})
    results := deny with input as req
    has_message(results, "DATA-002")
}

test_data_product_without_freshness_denied if {
    req := with_data(valid_request, {"freshness_minutes": 0})
    results := deny with input as req
    has_message(results, "DATA-002")
}

test_data_product_without_quality_checks_denied if {
    req := with_data(valid_request, {"quality_checks": []})
    results := deny with input as req
    has_message(results, "DATA-002")
}

test_data_product_without_retention_denied if {
    req := with_data(valid_request, {"retention_days": 0})
    results := deny with input as req
    has_message(results, "DATA-001")
}

# ── RES-* ───────────────────────────────────────────────────────────────────

test_tier1_without_dr_test_denied if {
    req := with_resilience(valid_request, {"dr_tested": false})
    results := deny with input as req
    has_message(results, "RES-001")
}

test_tier0_without_fallback_and_circuit_breaker_denied if {
    req := with_resilience(valid_request, {"tier": 0, "fallback": "", "circuit_breaker": false, "timeout_ms": 0})
    results := deny with input as req
    has_message(results, "RES-002")
}

# ── AI-* ────────────────────────────────────────────────────────────────────

test_ai_without_use_case_id_denied if {
    req := with_ai(ai_request, {"use_case_id": ""})
    results := deny with input as req
    has_message(results, "AI-001")
}

test_ai_prohibited_tier_denied if {
    req := with_ai(ai_request, {"risk_tier": "R0"})
    results := deny with input as req
    has_message(results, "risk tier AI")
}

test_ai_without_budget_denied if {
    req := with_ai(ai_request, {"token_budget_eur": 0})
    results := deny with input as req
    has_message(results, "AI-004")
}

test_ai_without_kill_switch_denied if {
    req := with_ai(ai_request, {"kill_switch": false})
    results := deny with input as req
    has_message(results, "AI-004")
}

test_ai_training_on_ferrium_data_denied if {
    req := with_ai(ai_request, {"training_on_ferrium_data": true})
    results := deny with input as req
    has_message(results, "AI-003")
}

test_ai_pii_without_dpia_denied if {
    req := with_ai(ai_request, {"dpia_ref": ""})
    results := deny with input as req
    has_message(results, "DPIA")
}

test_ai_r2_without_eval_denied if {
    req := with_ai(ai_request, {"eval_suite": ""})
    results := deny with input as req
    has_message(results, "AI-005")
}

test_ai_r2_without_human_oversight_denied if {
    req := with_ai(ai_request, {"human_oversight": false})
    results := deny with input as req
    has_message(results, "human oversight")
}

test_ai_r3_without_fria_denied if {
    req := with_ai(ai_request, {"risk_tier": "R3"})
    results := deny with input as req
    has_message(results, "FRIA")
}

test_ai_r3_with_fria_is_clean if {
    req := with_ai(ai_request, {"risk_tier": "R3", "fria_ref": "FRIA-2027-001"})
    results := deny with input as req
    count(results) == 0
}

# ── LEG-* / REV-* ───────────────────────────────────────────────────────────

test_new_module_on_a01_denied if {
    req := with_legacy(valid_request, {"new_module_on_a01": true})
    results := deny with input as req
    has_message(results, "LEG-001")
}

test_cross_cutting_change_without_adr_denied if {
    req := with_adr(with_workload(valid_request, {"change_type": "cross_cutting"}), {"path": ""})
    results := deny with input as req
    has_message(results, "REV-001")
}

test_cross_cutting_change_with_adr_is_clean if {
    req := with_adr(with_workload(valid_request, {"change_type": "cross_cutting"}), {"path": "adr/0006-strangler-composable-core.md"})
    results := deny with input as req
    count(results) == 0
}
