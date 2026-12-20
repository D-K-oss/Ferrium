# Ferrium Logistics — Test AI Gateway guardrails
# Esecuzione: opa test policies -v
package ferrium.ai

import rego.v1

valid_ai_request := {
    "use_case": {
        "id": "UC-014-document-extraction",
        "registered": true,
        "approved": true,
        "risk_tier": "R2",
        "kill_switch_active": false,
        "eu_residency": true,
        "fria_approved": false,
    },
    "model": {
        "id": "gpt-4.1-mini",
        "version": "2026-05",
        "allowlisted": true,
        "provider_trained_on_ferrium": false,
    },
    "budget": {
        "monthly_budget_eur": 3750,
        "spent_eur": 1200,
    },
    "guardrails": {
        "dlp_applied": true,
        "logging_redacted": true,
        "eval_passed": true,
        "human_oversight": true,
    },
}

with_section(req, name, value) := object.union(object.remove(req, {name}), {name: value})
with_use_case(req, values) := with_section(req, "use_case", object.union(req.use_case, values))
with_model(req, values) := with_section(req, "model", object.union(req.model, values))
with_budget(req, values) := with_section(req, "budget", object.union(req.budget, values))
with_guardrails(req, values) := with_section(req, "guardrails", object.union(req.guardrails, values))

has_message(results, fragment) if {
    some msg in results
    contains(msg, fragment)
}

test_valid_ai_request_allowed if {
    results := deny with input as valid_ai_request
    count(results) == 0
    allowed with input as valid_ai_request
}

test_decision_is_allow_for_valid_request if {
    decision with input as valid_ai_request == "allow"
}

test_unregistered_use_case_denied if {
    req := with_use_case(valid_ai_request, {"registered": false})
    results := deny with input as req
    has_message(results, "AI-001")
}

test_unapproved_use_case_denied if {
    req := with_use_case(valid_ai_request, {"approved": false})
    results := deny with input as req
    has_message(results, "AI-001")
}

test_prohibited_tier_denied if {
    req := with_use_case(valid_ai_request, {"risk_tier": "R0"})
    results := deny with input as req
    has_message(results, "risk tier")
}

test_kill_switch_denied if {
    req := with_use_case(valid_ai_request, {"kill_switch_active": true})
    results := deny with input as req
    has_message(results, "AI-004")
}

test_non_eu_denied if {
    req := with_use_case(valid_ai_request, {"eu_residency": false})
    results := deny with input as req
    has_message(results, "AI-003")
}

test_training_on_ferrium_denied if {
    req := with_model(valid_ai_request, {"provider_trained_on_ferrium": true})
    results := deny with input as req
    has_message(results, "AI-003")
}

test_model_not_allowlisted_denied if {
    req := with_model(valid_ai_request, {"allowlisted": false})
    results := deny with input as req
    has_message(results, "AI-002")
}

test_unpinned_model_denied if {
    req := with_model(valid_ai_request, {"version": ""})
    results := deny with input as req
    has_message(results, "AI-002")
}

test_budget_exhausted_denied if {
    req := with_budget(valid_ai_request, {"spent_eur": 3750})
    results := deny with input as req
    has_message(results, "hard cap")
}

test_missing_budget_denied if {
    req := with_budget(valid_ai_request, {"monthly_budget_eur": null})
    results := deny with input as req
    has_message(results, "budget mensile")
}

test_dlp_missing_denied if {
    req := with_guardrails(valid_ai_request, {"dlp_applied": false})
    results := deny with input as req
    has_message(results, "DLP")
}

test_logging_not_redacted_denied if {
    req := with_guardrails(valid_ai_request, {"logging_redacted": false})
    results := deny with input as req
    has_message(results, "logging")
}

test_r2_eval_failed_denied if {
    req := with_guardrails(valid_ai_request, {"eval_passed": false})
    results := deny with input as req
    has_message(results, "eval suite")
}

test_r2_without_human_oversight_denied if {
    req := with_guardrails(valid_ai_request, {"human_oversight": false})
    results := deny with input as req
    has_message(results, "human oversight")
}

test_r3_without_fria_denied if {
    req := with_use_case(valid_ai_request, {"risk_tier": "R3"})
    results := deny with input as req
    has_message(results, "FRIA")
}

test_r3_with_fria_allowed if {
    req := with_use_case(valid_ai_request, {"risk_tier": "R3", "fria_approved": true})
    results := deny with input as req
    count(results) == 0
    decision with input as req == "allow"
}
