# 07 — Mapping TOGAF 10 ADM → deliverable

**Scopo:** mostrare come questo blueprint copre il ciclo **TOGAF 10 Architecture Development Method (ADM)** e gli artefatti richiesti, con evidenza di input, output e collegamenti. Non è una certificazione TOGAF: è una mappatura trasparente per facilitare revisioni indipendenti, audit e adozione in azienda.

> **Nota di perimetro:** il repository copre un ciclo **Architecture Vision → Implementation Governance** completo per il perimetro APM/digitale di Ferrium Logistics. Non copre la progettazione di dettaglio dei processi HR, il disegno di rete fisica o la contabilità analitica; questi sono referenziati come dipendenze.

---

## 1. Sintesi del ciclo ADM

| Fase TOGAF 10 | Domanda | Deliverable in questo repository | Evidenza / file |
|---|---|---|---|
| **Preliminary** | Come governiamo l'architettura? | Principi architetturali, framework di review leggera, policy as code, template ADR/contratto, modello di ruoli | [`README.md`](../README.md) §Principi, [`06-architecture-review-governance.md`](06-architecture-review-governance.md), [`policies/`](../policies/), [`templates/`](../templates/) |
| **A — Architecture Vision** | Perché cambiare e con quali benefici? | Business case, obiettivi, KPI, principi, allineamento strategico, sintesi esecutiva; stakeholder map (CTA/CFO/CIO/CISO/Operations) | [`README.md`](../README.md), [`02-apm-model.md`](02-apm-model.md) §5, [`03-target-architecture.md`](03-target-architecture.md) §1 |
| **B — Business Architecture** | Cosa deve saper fare l'azienda? | Business Capability Map a 20 capacità, value stream, maturità as-is/target, mapping capacità–applicazioni | [`01-business-capability-map.md`](01-business-capability-map.md) |
| **C — Information Systems Architecture** | Quali applicazioni e dati servono? | APM con 30 applicazioni e decisioni Q1; architettura target API-first/composable; catalogo servizi/API/eventi; data product e AI platform; C4 e ArchiMate | [`02-apm-rationalization.csv`](02-apm-rationalization.csv), [`02-apm-model.md`](02-apm-model.md), [`03-target-architecture.md`](03-target-architecture.md), [`diagrams/`](../diagrams/) |
| **D — Technology Architecture** | Su quale piattaforma e con quali controlli? | Azure EU landing zone, AKS, Kong, Event Hubs, Databricks/Delta, Entra ID/External ID, OTel/FinOps, sicurezza, resilienza, AI Gateway | [`03-target-architecture.md`](03-target-architecture.md) §4–8, [`04-finops-ai-governance.md`](04-finops-ai-governance.md) |
| **E — Opportunities & Solutions** | Cosa conviene fare, comprare o costruire? | 8 ADR con opzioni, trade-off e ritorno; decisioni Retire/Consolidate/Modernize/Retain; wave e dipendenze; roadmap | [`adr/`](../adr/README.md), [`02-apm-model.md`](02-apm-model.md) §4, [`05-roadmap-phases.md`](05-roadmap-phases.md) |
| **F — Migration Planning** | Come migriamo con rischio e costo controllati? | Piano 3 wave + fondamenta, Q1 2027 dettagliato, gate di finanziamento, exit criteria, rischi e misure, profilo di cassa | [`05-roadmap-phases.md`](05-roadmap-phases.md), [`03-target-architecture.md`](03-target-architecture.md) §9, [`02-apm-model.md`](02-apm-model.md) §5–6 |
| **G — Implementation Governance** | Come garantiamo che l'esecuzione rispetti l'architettura? | Architecture Review a tier (2/5/10 gg), guardrail OPA/Conftest, waiver, Architecture Contract, ADR, metriche di governance | [`06-architecture-review-governance.md`](06-architecture-review-governance.md), [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego), [`templates/`](../templates/) |
| **H — Architecture Change Management** | Come gestiamo l'evoluzione? | Trigger di rivalutazione ADR, rivalidazione a 12 mesi, gestione waiver, change freeze, KPI e QBR, incident/feedback loop | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §4.4/§8, [`04-finops-ai-governance.md`](04-finops-ai-governance.md) §5.5/§6, [`adr/README.md`](../adr/README.md) |
| **Architecture Requirements Management** | Come tracciamo i requisiti? | Capacità → applicazioni → servizi → initiatived; matrice di tracciabilità; KPI e exit criteria | [`01-business-capability-map.md`](01-business-capability-map.md) §4, [`03-target-architecture.md`](03-target-architecture.md) §5/§10, [`05-roadmap-phases.md`](05-roadmap-phases.md) §8 |

---

## 2. Dettaglio per fase

### Preliminary

| Elemento | Contenuto | File |
|---|---|---|
| Principi architetturali | 8 principi numerati (API-first, composable, strangler, EU/zero-trust, FinOps, ecc.) | [`README.md`](../README.md) §Principi, [`03-target-architecture.md`](03-target-architecture.md) §1 |
| Operating model di governance | ARB, Domain Architect, ARO, Platform, Security, FinOps, AI Governance Committee | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §3 |
| Policy as code | Regole Rego e policy di tagging | [`policies/`](../policies/) |
| Template riutilizzabili | ADR, review request, AI intake, architecture contract | [`templates/`](../templates/) |
| Ciclo ADM | Questo documento | [`07-togaf10-adm-mapping.md`](07-togaf10-adm-mapping.md) |

### Phase A — Architecture Vision

- **Obiettivi e KPI:** run-rate −39%, payback ~30 mesi, NPV 5 anni +€32,4M, SLO Tier 0 99,95%, forecast MAPE 11%, time-to-data <15 min ([`README.md`](../README.md), [`05-roadmap-phases.md`](05-roadmap-phases.md) §8).
- **Stakeholder e preoccupazioni:** CTO (modernizzazione senza fermare il business), CFO (Capex/one-off e benefici verificabili), CIO (complessità vendor e operabilità), CISO (NIS2, GDPR, superficie di attacco), Operations (peak season e continuità), Clienti/Partner (self-service e API).
- **Vincoli:** spesa one-off €26,58M; finestra 2027–2028; regioni UE; nessun big-bang; change freeze 15 nov–5 gen; fornitori in gara.
- **Rischi strategici:** dipendenza dal monolite, capacità team, lock-in vendor, sprawl AI — mitigati in [`05-roadmap-phases.md`](05-roadmap-phases.md) §7 e negli ADR.

### Phase B — Business Architecture

| Artefatto | Descrizione | File |
|---|---|---|
| Business Capability Map | 20 capacità C01–C20 in 4 domini, con importanza strategica, maturità as-is/target, gap, applicazioni abilitanti | [`01-business-capability-map.md`](01-business-capability-map.md) §2 |
| Value stream | Order-to-Cash, Plan-to-Deliver, Returns-to-Credit, Source-to-Pay, Hire-to-Retire & Safety, Data-to-Decision | [`01-business-capability-map.md`](01-business-capability-map.md) §3 |
| Capability → Application | Matrice completa, concentrazioni e sovrapposizioni | [`01-business-capability-map.md`](01-business-capability-map.md) §4 |
| Priorità e outcome | Iniziative P0–P2 con outcome misurabili al 2028 | [`01-business-capability-map.md`](01-business-capability-map.md) §5 |

### Phases C e D — Information Systems e Technology Architecture

| Vista | Contenuto | File |
|---|---|---|
| Portfolio applicativo | 30 applicazioni con costi, valore, rischio, azione, target, quarter | [`02-apm-rationalization.csv`](02-apm-rationalization.csv) |
| Decisioni APM | Regole, scoring, 4 Retire / 7 Consolidate / 11 Modernize / 8 Retain, quick win Q1, exit criteria | [`02-apm-model.md`](02-apm-model.md) |
| C4 Context (L1) | Attori, piattaforma target, sistemi esterni e regolamenti | [`diagrams/c4-context.mmd`](../diagrams/c4-context.mmd), [`03-target-architecture.md`](03-target-architecture.md) §2 |
| C4 Container (L2) | Edge/identità, experience layer, 8 servizi di dominio + event backbone, platform/data/AI, FinOps, osservabilità | [`diagrams/c4-containers.mmd`](../diagrams/c4-containers.mmd), [`03-target-architecture.md`](03-target-architecture.md) §3 |
| ArchiMate 3.2 | Modello nativo Archi con layer strategy, business, application, technology, implementation; viste PNG/SVG | [`diagrams/archimate-model.archimate`](../diagrams/archimate-model.archimate), [`diagrams/archimate-model.png`](../diagrams/archimate-model.png), [`diagrams/archimate-model.svg`](../diagrams/archimate-model.svg) |
| Catalogo servizi | 8 domini (S1–S8), API/eventi, ownership dato, SLO, legacy source, wave | [`03-target-architecture.md`](03-target-architecture.md) §5 |
| Standard API/eventi | OpenAPI 3.1, AsyncAPI 3.0, CloudEvents, OAuth 2.1, RFC 9457, versionamento e deprecation | [`03-target-architecture.md`](03-target-architecture.md) §6 |
| Dati e AI | Lakehouse medallion, data product, semantic layer; AI Gateway, model routing, RAG, eval, kill switch | [`03-target-architecture.md`](03-target-architecture.md) §7 |
| Sicurezza e resilienza | Zero-trust, tier di servizio, RTO/RPO, DR, degradazione, requisiti non funzionali | [`03-target-architecture.md`](03-target-architecture.md) §8 |
| Transizione | Strangler Fig, ACL, CDC/outbox, wave e exit criteria, divieto di dual-write | [`03-target-architecture.md`](03-target-architecture.md) §9, [`diagrams/migration-sequence.mmd`](../diagrams/migration-sequence.mmd) |

### Phase E — Opportunities & Solutions

- **Opzioni e decisioni:** 8 ADR (Buy vs Build identità, gateway/eventi, cloud EU landing zone, AI token guardrails, lakehouse/data product, strangler core, FinOps showback/chargeback, governance leggera). Ogni ADR include contesto, opzioni, decisione, conseguenze, trade-off, ritorno economico e trigger di rivalutazione: [`adr/README.md`](../adr/README.md).
- **Razionalizzazione:** azioni APM con costo, valore, rischio e priorità; quick win Q1: [`02-apm-model.md`](02-apm-model.md) §3–4.
- **Wave e work package:** [`05-roadmap-phases.md`](05-roadmap-phases.md) §2–4.
- **Dipendenze e percorso critico:** [`05-roadmap-phases.md`](05-roadmap-phases.md) §6.

### Phase F — Migration Planning

| Elemento | Contenuto | File |
|---|---|---|
| Piano di migrazione | Phase 0 → Wave 0 → Wave 1 → Wave 2 → Phase 4 Optimize; Q1 2027 per mese | [`05-roadmap-phases.md`](05-roadmap-phases.md) §2–4 |
| Exit criteria | Per azione APM (Retire/Consolidate/Modernize/Retain) e per wave | [`02-apm-model.md`](02-apm-model.md) §6.1, [`05-roadmap-phases.md`](05-roadmap-phases.md) §2 |
| Gate di finanziamento | Gate 0 (approvazione), Gate 1 (fine Q1), Gate 2 (fine Q3 2027), Gate 3 (fine Q2 2028), Gate 4 (fine 2028) | [`05-roadmap-phases.md`](05-roadmap-phases.md) §5.2 |
| Profilo di cassa | One-off 2027 €15,58M (Q1 €5,80M), 2028 €11,00M; benefici 2027 €3,22M, 2028 €14,22M, 2029 €19,82M | [`02-apm-model.md`](02-apm-model.md) §5, [`05-roadmap-phases.md`](05-roadmap-phases.md) §5 |
| Rischi e mitigazioni | Rischio, probabilità, impatto, risposta, owner, trigger | [`05-roadmap-phases.md`](05-roadmap-phases.md) §7 |
| Benefici e KPI | KPI di programma, baseline, target 2027/2028 | [`05-roadmap-phases.md`](05-roadmap-phases.md) §8 |

### Phase G — Implementation Governance

| Meccanismo | Contenuto | File |
|---|---|---|
| Review a tier | Auto (<5 min), Tier 1 (2 gg), Tier 2 (5 gg), Tier 3/ARB (10 gg) | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §2 |
| Guardrail automatici | 18 guardrail con ID, controllo, bloccante, enforcement; Rego + test | [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego), [`policies/architecture_guardrails_test.rego`](../policies/architecture_guardrails_test.rego) |
| Waiver | Regole, non derogabili, scadenza max 90 giorni, formato | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §6 |
| Architecture Contract | Obbligatorio per servizi in produzione; owner, SLO, dati, costo, condizioni | [`templates/architecture-contract.md`](../templates/architecture-contract.md) |
| ADR | Processo, trigger, stato, indice | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §7, [`adr/README.md`](../adr/README.md) |
| FinOps e AI governance | Guardrail `FIN-*`, `AI-*`, budget, kill switch, DPIA/FRIA, incidenti | [`04-finops-ai-governance.md`](04-finops-ai-governance.md) §5–6 |
| Metriche | Auto-approval ≥70%, SLA ≥95%, 0 waiver scaduti, 100% ADR/contract coverage | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §8 |

### Phase H — Architecture Change Management

- **Trigger di rivalutazione ADR:** cambio di scala/costo, cambio normativo, cambio di provider, problemi di performance/resilienza, nuova tecnologia disponibile, scadenza di un waiver o di una decisione (vedi ogni ADR e [`adr/README.md`](../adr/README.md)).
- **Cadenza:** ARB bisettimanale, FinOps stand-up settimanale, AI Governance Committee mensile, QBR CTO/CFO trimestrale, benefit audit semestrale, revisione annuale policy e tier.
- **Feedback loop:** incidenti/post-mortem, eval AI, drift dati, varianze di costo, audit interno e risultati dei gate aggiornano policy, roadmap e backlog APM.
- **Gestione del cambiamento organizzativo:** formazione (target 85% fine 2027, 95% fine 2028), change champion per dominio, comunicazione e adozione portale ([`05-roadmap-phases.md`](05-roadmap-phases.md) §7–8).

---

## 3. Architecture Repository e continuità

| Dominio del repository TOGAF | Contenuto in questo blueprint | Formato / posizione |
|---|---|---|
| Architecture Metamodel | Capability C01–C20, applicazioni A01–A30, servizi S1–S8, dati e relazioni | [`01-business-capability-map.md`](01-business-capability-map.md), CSV, ArchiMate XML |
| Architecture Capability | Ruoli, RACI, competenze platform/data/AI, piano di formazione | [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §3, [`05-roadmap-phases.md`](05-roadmap-phases.md) §7 |
| Architecture Landscape | Mappa as-is e target, transizione per wave | [`01-business-capability-map.md`](01-business-capability-map.md), [`03-target-architecture.md`](03-target-architecture.md), [`05-roadmap-phases.md`](05-roadmap-phases.md) |
| Standards Information Base | Standard API/eventi/dati/sicurezza, guardrail, template | [`03-target-architecture.md`](03-target-architecture.md) §6–8, [`policies/`](../policies/), [`templates/`](../templates/) |
| Reference Library | ADR, pattern (strangler, ACL, outbox/CDC, data product, AI Gateway), post-mortem | [`adr/`](../adr/), [`diagrams/`](../diagrams/) |
| Governance Log | Decision record `AR-YYYY-NNN`, verbali, waiver, metriche | Registro di governance (issue/PR + `governance/`); metriche in [`06-architecture-review-governance.md`](06-architecture-review-governance.md) §8 |

---

## 4. Checklist di completezza TOGAF (autovalutazione)

| # | Requisito / controllo | Stato | Evidenza |
|---|---|---|---|
| 1 | Executive summary con benefici quantificati e assunzioni | ✅ | [`README.md`](../README.md), [`02-apm-model.md`](02-apm-model.md) §5 |
| 2 | 15–20 capacità mappate e prioritizzate | ✅ (20) | [`01-business-capability-map.md`](01-business-capability-map.md) |
| 3 | Inventario applicativo con costo, valore, rischio, azione Q1 | ✅ (30) | [`02-apm-rationalization.csv`](02-apm-rationalization.csv) |
| 4 | Scoring APM ripetibile e regole di decisione | ✅ | [`02-apm-model.md`](02-apm-model.md) §2 |
| 5 | Target architecture API-first/composable con transizione | ✅ | [`03-target-architecture.md`](03-target-architecture.md) |
| 6 | Diagrammi C4 Context e Container | ✅ | [`c4-context.mmd`](../diagrams/c4-context.mmd), [`c4-containers.mmd`](../diagrams/c4-containers.mmd) |
| 7 | Modello ArchiMate nativo + export immagine | ✅ | [`archimate-model.archimate`](../diagrams/archimate-model.archimate), [`archimate-model.png`](../diagrams/archimate-model.png), [`.svg`](../diagrams/archimate-model.svg) |
| 8 | FinOps cost/token allocation e unit economics | ✅ | [`04-finops-ai-governance.md`](04-finops-ai-governance.md) §1–4 |
| 9 | Sicurezza, resilienza, compliance, AI governance | ✅ | [`04-finops-ai-governance.md`](04-finops-ai-governance.md) §5–6 |
| 10 | Roadmap 2027–2028, dipendenze, budget, gate, rischi | ✅ | [`05-roadmap-phases.md`](05-roadmap-phases.md) |
| 11 | ≥5 ADR con opzioni, trade-off, ritorno economico, trigger | ✅ (8) | [`adr/`](../adr/README.md) |
| 12 | Architecture Review leggera con guardrail automatici | ✅ | [`06-architecture-review-governance.md`](06-architecture-review-governance.md), [`policies/`](../policies/) |
| 13 | Template operativi e issue template | ✅ | [`templates/`](../templates/), [`.github/ISSUE_TEMPLATE/`](../.github/ISSUE_TEMPLATE/) |
| 14 | Hosting Docker, Kubernetes e OpenShift con hardening | ✅ | [`Dockerfile`](../Dockerfile), [`compose.yaml`](../compose.yaml), [`deploy/`](../deploy/) |
| 15 | Validazione automatica e CI | ✅ | [`scripts/validate_repo.py`](../scripts/validate_repo.py), [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) |

> **Nota sugli "✅":** indicano che l'artefatto esiste ed è coerente con il modello in questo repository; non sostituiscono un audit formale TOGAF, una validazione legale o una due diligence sui dati reali di Ferrium. Le assunzioni sono elencate nel [`README.md`](../README.md) e riconciliate in `scripts/validate_repo.py`.

---

## 5. Come usare questo blueprint in una review indipendente

1. **Partire dai numeri:** eseguire `python scripts/validate_repo.py` e riconciliare CSV APM, business case e documenti.
2. **Seguire la catena del valore:** capacità → applicazioni → servizi target → API/eventi → piattaforma → FinOps/AI guardrail.
3. **Sfidare le decisioni:** ogni ADR espone opzioni scartate, trade-off e trigger di rivalutazione; ogni decisione APM ha rationale e exit criteria.
4. **Verificare la governance:** simulare una richiesta con [`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml) e verificare che i guardrail producano i risultati attesi (`opa test policies`).
5. **Verificare l'operabilità:** build del portale statico e del container; manifest Kubernetes/OpenShift; healthcheck e smoke test in CI.
