# Ferrium Logistics — Architecture guardrails (policy as code)
# Input: ArchitectureReviewRequest (templates/architecture-review-request.yaml)
# Output: deny[msg] (bloccanti), warn[msg] (non bloccanti)
# Esecuzione:
#   opa test policies -v
#   opa eval --data policies --input request.json "data.ferrium.guardrails.deny"
# Riferimento: docs/06-architecture-review-governance.md §5
package ferrium.guardrails

import rego.v1

required_finops_tags := {
    "cost_center",
    "capability_id",
    "product_team",
    "service",
    "environment",
    "owner",
    "data_classification",
    "budget_code",
}

valid_capabilities := {
    "C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09", "C10",
    "C11", "C12", "C13", "C14", "C15", "C16", "C17", "C18", "C19", "C20",
}

valid_auth_methods := {"oauth2.1", "oidc", "mtls"}
valid_tiers := {0, 1, 2, 3}
valid_ai_tiers := {"R1", "R2", "R3"}
valid_change_types := {
    "new_service", "change", "cross_cutting", "decommissioning",
    "data_product", "ai_use_case", "platform",
}
sensitive_classes := {"confidential", "restricted"}

# ── Helper booleani ─────────────────────────────────────────────────────────

is_true(x) if {
    x == true
}

is_false(x) if {
    x == false
}

non_empty(x) if {
    is_string(x)
    x != ""
}

non_empty_collection(x) if {
    count(x) > 0
}

is_positive(x) if {
    is_number(x)
    x > 0
}

is_tier01 if {
    input.resilience.tier == 0
}

is_tier01 if {
    input.resilience.tier == 1
}

is_ai_r2r3 if {
    input.ai.risk_tier == "R2"
}

is_ai_r2r3 if {
    input.ai.risk_tier == "R3"
}

is_ai_r3 if {
    input.ai.risk_tier == "R3"
}

has_nonempty_tag(tags, key) if {
    non_empty(tags[key])
}

# ── FIN-001 / FIN-002: FinOps tagging e budget ──────────────────────────────

deny contains msg if {
    some tag in required_finops_tags
    not has_nonempty_tag(object.get(input.workload, "tags", {}), tag)
    msg := sprintf("FIN-001: tag FinOps obbligatorio mancante o vuoto: %s", [tag])
}

deny contains msg if {
    cap := input.workload.tags.capability_id
    non_empty(cap)
    not valid_capabilities[cap]
    msg := sprintf("FIN-001: capability_id non valido (ammessi C01-C20): %s", [cap])
}

deny contains msg if {
    input.workload.environment == "prod"
    not non_empty(input.finops.budget_approved_by)
    msg := "FIN-002: budget approvato mancante per workload di produzione (finops.budget_approved_by)"
}

deny contains msg if {
    not non_empty(input.workload.environment)
    msg := "FIN-001: workload.environment obbligatorio"
}

deny contains msg if {
    env := input.workload.environment
    non_empty(env)
    not env in {"dev", "staging", "prod"}
    msg := sprintf("FIN-001: environment non valido: %s", [env])
}

# ── REV-001: classificazione del cambiamento e ADR ──────────────────────────

deny contains msg if {
    not non_empty(input.workload.change_type)
    msg := "REV-001: workload.change_type obbligatorio"
}

deny contains msg if {
    ct := input.workload.change_type
    non_empty(ct)
    not valid_change_types[ct]
    msg := sprintf("REV-001: change_type non valido: %s", [ct])
}

deny contains msg if {
    input.workload.change_type == "cross_cutting"
    not non_empty(input.adr.path)
    msg := "REV-001: decisione trasversale senza ADR (adr.path mancante)"
}

# ── API-* / SEC-*: API, autenticazione, residenza e sicurezza ───────────────

deny contains msg if {
    is_true(input.api.exposed)
    not non_empty(input.api.contract)
    msg := "API-001: API esposta senza contratto OpenAPI/AsyncAPI versionato"
}

deny contains msg if {
    is_true(input.api.exposed)
    not non_empty(input.api.version)
    msg := "API-001: API esposta senza versione (es. v1)"
}

deny contains msg if {
    is_true(input.api.exposed)
    not non_empty(input.api.owner)
    msg := "API-003: API esposta senza owner"
}

deny contains msg if {
    is_true(input.api.exposed)
    not valid_tiers[input.api.tier]
    msg := "API-003: API esposta senza tier di servizio valido (0-3)"
}

deny contains msg if {
    is_true(input.api.exposed)
    not non_empty(input.api.deprecation_policy)
    msg := "API-003: API esposta senza deprecation policy"
}

deny contains msg if {
    is_true(input.api.exposed)
    not valid_auth_methods[input.api.auth]
    msg := "SEC-001: autenticazione API mancante o non valida (ammessi: oauth2.1, oidc, mtls)"
}

deny contains msg if {
    is_true(input.api.exposed)
    not is_false(input.api.direct_db_access)
    msg := "API-002: api.direct_db_access deve essere false (nessun accesso diretto ai DB cross-dominio)"
}

deny contains msg if {
    not is_false(input.security.secrets_in_code)
    msg := "SEC-002: segreti nel codice/manifest vietati; usare Key Vault/External Secrets/workload identity"
}

deny contains msg if {
    input.workload.environment == "prod"
    not is_true(input.security.encryption_at_rest)
    msg := "SEC-002: cifratura a riposo obbligatoria in produzione"
}

deny contains msg if {
    input.workload.environment == "prod"
    not is_true(input.security.encryption_in_transit)
    msg := "SEC-002: cifratura in transito obbligatoria in produzione"
}

deny contains msg if {
    not non_empty(input.security.data_classification)
    msg := "DATA-001: classificazione dei dati mancante (security.data_classification)"
}

deny contains msg if {
    sensitive_classes[input.security.data_classification]
    not is_true(input.security.private_endpoint)
    msg := "SEC-003: dati confidential/restricted richiedono private endpoint"
}

deny contains msg if {
    not startswith(input.security.region, "eu")
    msg := "SEC-003: residenza UE obbligatoria (security.region deve iniziare con 'eu')"
}

# ── DATA-001 / DATA-002: data product ───────────────────────────────────────

deny contains msg if {
    is_true(input.data.is_data_product)
    not non_empty(input.data.owner)
    msg := "DATA-002: data product senza owner"
}

deny contains msg if {
    is_true(input.data.is_data_product)
    not is_positive(input.data.freshness_minutes)
    msg := "DATA-002: data product senza SLO di freschezza (data.freshness_minutes > 0)"
}

deny contains msg if {
    is_true(input.data.is_data_product)
    not non_empty_collection(input.data.quality_checks)
    msg := "DATA-002: data product senza quality check"
}

deny contains msg if {
    is_true(input.data.is_data_product)
    not is_positive(input.data.retention_days)
    msg := "DATA-001: retention_days mancante o non valida per il data product"
}

# ── RES-001 / RES-002: resilienza e tier di servizio ────────────────────────

deny contains msg if {
    not valid_tiers[input.resilience.tier]
    msg := "RES-001: tier di servizio mancante o non valido (0-3)"
}

deny contains msg if {
    is_tier01
    not non_empty(input.resilience.slo_availability)
    msg := "RES-001: SLO di disponibilità obbligatorio per Tier 0/1"
}

deny contains msg if {
    is_tier01
    not is_positive(input.resilience.rto_minutes)
    msg := "RES-001: RTO obbligatorio per Tier 0/1"
}

deny contains msg if {
    is_tier01
    not is_positive(input.resilience.rpo_minutes)
    msg := "RES-001: RPO obbligatorio per Tier 0/1"
}

deny contains msg if {
    is_tier01
    not is_true(input.resilience.dr_tested)
    msg := "RES-001: test DR obbligatorio per Tier 0/1 (resilience.dr_tested == true)"
}

deny contains msg if {
    input.resilience.tier == 0
    not non_empty(input.resilience.fallback)
    msg := "RES-002: piano di fallback/degradazione obbligatorio per Tier 0"
}

deny contains msg if {
    input.resilience.tier == 0
    not is_true(input.resilience.circuit_breaker)
    msg := "RES-002: circuit breaker obbligatorio per Tier 0"
}

deny contains msg if {
    input.resilience.tier == 0
    not is_positive(input.resilience.timeout_ms)
    msg := "RES-002: timeout esplicito obbligatorio per Tier 0"
}

# ── AI-001..AI-005: guardrail AI nel perimetro Architecture Review ──────────

deny contains msg if {
    is_true(input.ai.used)
    not non_empty(input.ai.use_case_id)
    msg := "AI-001: use case AI non registrato (ai.use_case_id mancante)"
}

deny contains msg if {
    is_true(input.ai.used)
    not valid_ai_tiers[input.ai.risk_tier]
    msg := "AI-001: risk tier AI mancante o vietato (ammessi R1, R2, R3; R0/R4 vietati)"
}

deny contains msg if {
    is_true(input.ai.used)
    not non_empty(input.ai.model_id)
    msg := "AI-002: modello AI non dichiarato (ai.model_id)"
}

deny contains msg if {
    is_true(input.ai.used)
    not non_empty(input.ai.model_version)
    msg := "AI-002: versione modello non pinnata (ai.model_version)"
}

deny contains msg if {
    is_true(input.ai.used)
    not is_true(input.ai.provider_allowlisted)
    msg := "AI-002: provider/modello non in allowlist"
}

deny contains msg if {
    is_true(input.ai.used)
    not is_positive(input.ai.token_budget_eur)
    msg := "AI-004: budget token/anno mancante o non positivo (ai.token_budget_eur)"
}

deny contains msg if {
    is_true(input.ai.used)
    not is_true(input.ai.kill_switch)
    msg := "AI-004: kill switch non configurato per l'use case AI"
}

deny contains msg if {
    is_true(input.ai.used)
    not is_true(input.ai.eu_residency)
    msg := "AI-003: residenza EU di dati e modelli obbligatoria"
}

deny contains msg if {
    is_true(input.ai.used)
    is_true(input.ai.training_on_ferrium_data)
    msg := "AI-003: training provider su dati Ferrium vietato"
}

deny contains msg if {
    is_true(input.ai.used)
    is_true(input.ai.contains_pii)
    not is_true(input.security.dlp)
    msg := "AI-003: DLP obbligatorio per use case AI che trattano PII"
}

deny contains msg if {
    is_true(input.ai.used)
    is_true(input.ai.contains_pii)
    not non_empty(input.ai.dpia_ref)
    msg := "AI-001: DPIA obbligatoria per use case AI che trattano PII"
}

deny contains msg if {
    is_true(input.ai.used)
    is_ai_r2r3
    not non_empty(input.ai.eval_suite)
    msg := "AI-005: eval suite obbligatoria per use case R2/R3"
}

deny contains msg if {
    is_true(input.ai.used)
    is_ai_r2r3
    not is_true(input.ai.human_oversight)
    msg := "AI-005: human oversight obbligatorio per use case R2/R3"
}

deny contains msg if {
    is_true(input.ai.used)
    is_ai_r3
    not non_empty(input.ai.fria_ref)
    msg := "AI-005: FRIA obbligatoria per use case R3"
}

# ── LEG-001: freeze nuovi moduli sul monolite ──────────────────────────────

deny contains msg if {
    is_true(input.legacy.new_module_on_a01)
    msg := "LEG-001: freeze nuovi moduli su FREIGHT-ONE (A01); usare API/eventi del target"
}

# ── Warning non bloccanti ───────────────────────────────────────────────────

warn contains msg if {
    is_number(input.finops.delta_vs_current_eur)
    input.finops.delta_vs_current_eur > 100000
    msg := sprintf("FIN-002: delta di costo annuo > EUR 100k (%.0f); verificare budget e tier di review", [input.finops.delta_vs_current_eur])
}

warn contains msg if {
    is_true(input.api.exposed)
    input.api.integration_style == "point_to_point"
    msg := "API-002: integrazione point-to-point dichiarata; valutare API/eventi standard"
}
