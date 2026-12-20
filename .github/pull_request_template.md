<!-- PR template — Ferrium Blueprint -->

## Cosa cambia

<!-- Sintesi del cambiamento e motivazione. Se modifica numeri o decisioni APM, indica i file e la fonte. -->

## Tipo di cambiamento

- [ ] Documento / contenuto del blueprint
- [ ] Modello o export diagramma (Mermaid, ArchiMate nativo, SVG, PNG)
- [ ] Policy as code / guardrail (Rego, tagging policy)
- [ ] Tooling di build/validazione (script, portale, CI)
- [ ] Hosting (Docker, Kubernetes, OpenShift)

## Checklist architetturale e di governance

- [ ] Ho verificato `python scripts/validate_repo.py` in locale (con OPA installato)
- [ ] I test delle policy passano: `opa test policies -v`
- [ ] I numeri APM, FinOps e business case restano coerenti con `docs/02-apm-rationalization.csv` e il business case
- [ ] I link interni sono validi (nessun link rotto; `python scripts/build_site.py --output dist --strict`)
- [ ] Se cambia un diagramma: sorgenti e export sono rigenerati con gli script e coerenti tra loro
- [ ] Se cambia un guardrail, una policy o un elemento di governance: è presente un ADR o una decisione ARB collegata
- [ ] Se introduco un servizio/API/evento: contratto OpenAPI 3.1 / AsyncAPI 3.0 versionato, owner, SLO e auth OAuth 2.1/OIDC o mTLS
- [ ] Se introduco o modifico un uso AI: esiste un AI Use Case Intake registrato con budget token, eval, human oversight e kill switch
- [ ] Se introduco una deroga: esiste un waiver con scadenza ≤ 90 giorni in `governance/waiver-register.yaml` e compensazioni
- [ ] Nessun segreto, credenziale o dato personale reale è presente nel diff

## Impatto su costo, rischio e operations

<!-- One-off, run annuale, budget code, capability impattate, SLO/Tier, dati/PII/residenza UE, dipendenze e rollback. -->

## Evidenze e verifica

<!-- Output di validazione, test, screenshot o link a decision record. -->

## Note per i reviewer

<!-- Punti aperti, alternative scartate, follow-up con owner e data. -->

---

**Riferimenti:** [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md) · [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md) · [`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml) · [`governance/waiver-register.yaml`](../governance/waiver-register.yaml)
