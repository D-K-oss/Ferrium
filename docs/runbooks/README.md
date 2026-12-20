# Runbook operativi — Ferrium Logistics

Procedure operative ripetibili per gli scenari a rischio di sicurezza, continuità o conformità del blueprint. Ogni runbook ha un owner, trigger espliciti, tempi obiettivo, criteri di rientro e un registro dei test.

| Runbook | Servizio / use case | Owner | Trigger principali | Ultima verifica |
|---|---|---|---|---|
| [Kill switch DocsAI](kill-switch-docsai.md) | `docs-ai` · `UC-014-document-extraction` (A29 migrato su AI Gateway) | AI Product Owner `docs-ai` + Platform Engineering | Uso vietato, fuga PII, prompt injection, qualità sotto soglia, costo anomalo, indisponibilità provider | Test L1 in staging: 2027-03-20 |

## Runbook previsti nelle fasi di implementazione

Questi runbook sono citati nei documenti di architettura e vanno prodotti e testati prima del rispettivo go-live (non ancora presenti in questo repository):

| Runbook | Quando è richiesto | Riferimento |
|---|---|---|
| Failover Tier 0 (S2 Order, S4 Dispatch, S8 Billing, WMS gateway) su regione EU secondaria | Prima del go-live dei servizi Tier 0 (Wave 1) | [`docs/03` §8](../03-target-architecture.md), `RES-001`/`RES-002` |
| Black Week / peak season (freeze cambi, pre-scaling, war room, rollback) | Entro settembre 2027, prima del primo picco di stagionalità | [`docs/03` §8](../03-target-architecture.md) |
| Decommissioning di `FREIGHT-ONE` (A01) e verifica di spegnimento | Entro il Q4 2028, con exit criteria della Wave 2 | [`docs/05`](../05-roadmap-phases.md), [`adr/0006`](../../adr/0006-strangler-composable-core.md) |

## Regole di manutenzione

- Un runbook è **testato** almeno una volta prima del go-live e poi con la cadenza indicata al suo interno; l'esito è registrato nel runbook stesso.
- Un test fallito apre un incidente della severità corrispondente e un'azione correttiva con owner e data.
- Le modifiche ai runbook seguono lo stesso percorso delle modifiche architetturali (PR, revisione dell'owner, validazione del repository con `python scripts/validate_repo.py`).
- I collegamenti a servizi, use case e guardrail devono restare coerenti con [`docs/04-finops-ai-governance.md`](../04-finops-ai-governance.md), [`docs/06-architecture-review-governance.md`](../06-architecture-review-governance.md) e le policy in [`policies/`](../../policies/).

## Collegamenti

- AI Governance e incident management → [`docs/04-finops-ai-governance.md`](../04-finops-ai-governance.md) §5
- Architettura target e resilienza → [`docs/03-target-architecture.md`](../03-target-architecture.md) §7–8
- Roadmap e gate → [`docs/05-roadmap-phases.md`](../05-roadmap-phases.md)
- Registro dei waiver → [`governance/waiver-register.yaml`](../../governance/waiver-register.yaml)
