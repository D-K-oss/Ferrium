# Ferrium Logistics — AI Gateway admission guardrails
# Input: singola richiesta di inferenza (AIGatewayRequest) gia' autenticata.
# Complementa policies/architecture-guardrails.rego (che valuta la richiesta di review).
# Riferimento: docs/04-finops-ai-governance.md §5, ADR-0004.
#
# Esempio input:
# {
#   "use_case": {"id": "UC-014", "registered": true, "approved": true, "risk_tier": "R2",
#                "kill_switch_active": false, "eu_residency": true, "fria_approved": false},
#   "model": {"id": "gpt-4.1-mini", "version": "2026-05", "allowlisted": true, "provider_trained_on_ferrium": false},
#   "budget": {"monthly_budget_eur": 3750, "spent_eur": 1200},
#   "guardrails": {"dlp_applied": true, "logging_redacted": true, "eval_passed": true, "human_oversight": true}
# }
package ferrium.ai

import rego.v1

valid_risk_tiers := {"R1", "R2", "R3"}

is_true(x) if {
    x == true
}

non_empty(x) if {
    is_string(x)
    x != ""
}

is_number_value(x) if {
    is_number(x)
}

# AI-001: use case registrato, approvato e classificato
deny contains msg if {
    not is_true(input.use_case.registered)
    msg := "AI-001: use case AI non registrato nel registro AI"
}

deny contains msg if {
    is_true(input.use_case.registered)
    not is_true(input.use_case.approved)
    msg := "AI-001: use case AI non approvato (stato diverso da approved)"
}

deny contains msg if {
    not non_empty(input.use_case.id)
    msg := "AI-001: ai_use_case mancante nella richiesta"
}

deny contains msg if {
    not valid_risk_tiers[input.use_case.risk_tier]
    msg := "AI-001: risk tier AI mancante o vietato (ammessi esclusivamente R1, R2, R3)"
}

# AI-002: modello allowlist e versione pinnata
deny contains msg if {
    not is_true(input.model.allowlisted)
    msg := "AI-002: modello/provider non in allowlist"
}

deny contains msg if {
    not non_empty(input.model.id)
    msg := "AI-002: model_id mancante"
}

deny contains msg if {
    not non_empty(input.model.version)
    msg := "AI-002: model_version mancante o non pinnata"
}

# AI-003: sicurezza, residenza e privacy
deny contains msg if {
    not is_true(input.use_case.eu_residency)
    msg := "AI-003: residenza EU dei dati e del modello obbligatoria"
}

deny contains msg if {
    is_true(input.model.provider_trained_on_ferrium)
    msg := "AI-003: provider addestrato su dati Ferrium: uso vietato"
}

deny contains msg if {
    not is_true(input.guardrails.dlp_applied)
    msg := "AI-003: DLP/redazione PII non applicata prima dell'invio al modello"
}

deny contains msg if {
    not is_true(input.guardrails.logging_redacted)
    msg := "AI-003: logging non redatto (rischio esposizione dati personali)"
}

# AI-004: kill switch e budget
deny contains msg if {
    is_true(input.use_case.kill_switch_active)
    msg := "AI-004: kill switch attivo per l'use case o il modello"
}

deny contains msg if {
    not is_number_value(input.budget.monthly_budget_eur)
    msg := "AI-004: budget mensile non configurato per l'use case"
}

deny contains msg if {
    not is_number_value(input.budget.spent_eur)
    msg := "AI-004: consumo mensile non disponibile nel token ledger"
}

deny contains msg if {
    is_number_value(input.budget.spent_eur)
    is_number_value(input.budget.monthly_budget_eur)
    input.budget.spent_eur >= input.budget.monthly_budget_eur
    msg := "AI-004: hard cap del budget mensile raggiunto; richiesta bloccata"
}

# AI-005: qualita', eval e human oversight per R2/R3
is_r2_or_r3 if {
    input.use_case.risk_tier == "R2"
}

is_r2_or_r3 if {
    input.use_case.risk_tier == "R3"
}

deny contains msg if {
    is_r2_or_r3
    not is_true(input.guardrails.eval_passed)
    msg := "AI-005: eval suite non superata per use case R2/R3"
}

deny contains msg if {
    is_r2_or_r3
    not is_true(input.guardrails.human_oversight)
    msg := "AI-005: human oversight non configurato per use case R2/R3"
}

deny contains msg if {
    input.use_case.risk_tier == "R3"
    not is_true(input.use_case.fria_approved)
    msg := "AI-005: FRIA non approvata per use case R3"
}

# Decisione di sintesi per il gateway
allowed if {
    count(deny) == 0
}

decision := "allow" if {
    count(deny) == 0
} else := "deny"
