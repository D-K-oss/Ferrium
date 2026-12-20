# ADR-0004 — Guardrail per l'uso di AI e token (AI Gateway centrale + Token Ledger)

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO (chair AI Governance Committee), CISO, DPO, Head of Data/AI, CFO (delegato), Head of Architecture |
| **Capacità impattate** | C17, C20; impatto su C01, C02, C07, C10, C12, C15, C16 |
| **Servizi / piattaforme** | AI Gateway (Kong AI Gateway), Azure OpenAI EU / modelli in allowlist, Lakehouse & Data Products, FinOps Token Ledger |
| **ADR collegati** | [ADR-0002](0002-api-gateway-and-event-standard.md), [ADR-0005](0005-lakehouse-data-products.md), [ADR-0007](0007-finops-showback-chargeback.md), [ADR-0008](0008-lightweight-architecture-review.md) |

---

## 1. Contesto

Tra il 2026 e il 2028 Ferrium prevede di introdurre AI in più domini: estrazione documenti di trasporto (DocsAI, A29), forecast di domanda e capacità (ForecastXL, A30 → lakehouse), copilot customer service, routing assistito e anomaly detection cold-chain. Oggi i piloti accedono direttamente ai provider, senza un inventario completo, senza DPA sistematici, senza budget token e senza una vista del costo per use case.

In assenza di governo, la spesa AI preventivata crescerebbe da **€1,5M a €4,4M/anno** nel triennio (€8,8M cumulati), con rischio di uso ombra, dati personali inviati a modelli non approvati, output non validati e decisioni automatizzate in ambiti sensibili. Il quadro normativo (GDPR, EU AI Act, NIS2) richiede inventario, classificazione del rischio, residenza UE, valutazione d'impatto, log e supervisione umana dove necessario.

Il tema non è "vietare l'AI", ma **consentirla in modo economico, sicuro e dimostrabile**.

## 2. Driver della decisione

1. **Economia:** ridurre il costo per unità di business (documento, ticket, previsione) con routing, caching, output disciplinato e budget.
2. **Sicurezza e privacy:** nessun dato Ferrium usato per il training dei provider; DLP, minimizzazione, residenza UE, log redatti.
3. **Conformità:** classificazione R1–R3 secondo EU AI Act e policy interna; DPIA/FRIA; evidenze per audit.
4. **Qualità:** eval suite, golden set, feedback umano e monitoraggio drift prima e dopo il rilascio.
5. **Controllo del rischio:** human-in-the-loop per decisioni ad alto impatto, nessuna esecuzione automatica di azioni finanziarie/legali, kill switch verificato.
6. **Velocità per i team:** onboarding semplice, catalogo di modelli e template, self-service per i casi a basso rischio.

## 3. Opzioni valutate

| Opzione | Descrizione | Spesa AI 3 anni (stima) | Valutazione |
|---|---|---:|---|
| **A — Blocco dell'AI** | Nessuna AI in produzione, solo sperimentazione isolata | ~0 | Perdita di produttività e vantaggio; i team userebbero strumenti ombra non governati |
| **B — Chiamate dirette ai provider** | Ogni team sceglie provider e modello, policy solo documentale | ~€8,8M (traiettoria non governata) | Basso controllo su costi, dati, modelli e audit; rischio legale e di sicurezza inaccettabile |
| **C — AI Gateway centrale + Token Ledger + Governance (scelta)** | Proxy unico con routing, caching, DLP, allowlist, budget, kill switch, eval e registro use case | **€6,8M** (€1,2M + €2,2M + €3,4M) | Costo inferiore del 23% rispetto allo scenario non governato, controllo end-to-end, base per scalare in modo conforme; richiede platform team e cambi di processo |
| **D — Singolo provider e modello fisso** | Un solo LLM standardizzato, gateway centralizzato | ~€6,4M ma con capacità e qualità limitate | Semplice e prevedibile, ma non adatto a use case con esigenze diverse (latenza, costo, privacy, output strutturato); rischio lock-in alto |

*Stime illustrative; lo scenario B rappresenta la traiettoria di spesa senza guardrail, non un'opzione raccomandata.*

## 4. Decisione

Si adotta **un AI Gateway centrale** (Kong AI Gateway) come unico punto di accesso ai modelli, con un **Token Ledger FinOps** e un **AI Governance model** basato sul rischio:

1. **Nessuna chiamata diretta ai provider.** I servizi applicativi chiamano l'AI Gateway con OAuth 2.1/OIDC o mTLS e un `ai_use_case` valido. Richieste senza use case registrato, modello in allowlist o budget vengono rifiutate.
2. **Model routing e caching:**
   - modello piccolo EU come default (target ~70% delle richieste), modello grande solo per casi complessi o ad alta accuratezza;
   - prompt caching (target ≥50% sugli use case ad alto volume), output strutturato e schema validato, cap su output e retry, batch per workload non interattivi;
   - fallback su modello/provider EU secondario in allowlist; nessun routing verso regioni extra-UE.
3. **Guardrail di sicurezza e privacy:**
   - DLP e redazione PII in ingresso/uscita prima della chiamata al modello; nessun dato Ferrium usato per training/improvement dei provider (DPA + configurazione);
   - prompt injection e output come input non fidato: scansione, delimitazione, validazione schema, nessuna esecuzione automatica di tool sensibili senza conferma umana;
   - RAG solo su fonti approvate con ACL ereditate e citazione delle fonti; log redatti con retention 30 giorni (o zero retention per use case R3);
   - versioni dei modelli pinnate e allowlist gestita dal registro modelli.
4. **Token Ledger e FinOps:**
   - ogni richiesta registra `request_id`, `trace_id`, team, `cost_center`, `capability_id`, `ai_use_case`, modello e versione, token input/cached/output, tool calls, latenza, stato, guardrail flag, costo stimato e timestamp;
   - budget per use case con **soft alert all'80%** e **hard cap al 100%**; anomalie giornaliere (>25% sopra media 7gg e >€200/giorno) notificate a FinOps e owner;
   - showback mensile e chargeback dal Q3 2027 (ADR-0007).
5. **Governance e classificazione:** registro use case obbligatorio; risk tier **R1–R3** (R0/R4 vietati); per R3 FRIA, documentazione tecnica, sorveglianza umana, logging rafforzato e test di robustezza; per R2 DPIA se PII, eval e human-in-the-loop; approvazione AI Governance Committee per R3 e per qualsiasi deroga ai guardrail `AI-*`.
6. **Eval e kill switch:** ogni use case R2/R3 ha una eval suite (golden set, accuracy/quality score, feedback umano) e un kill switch testato. Il kick switch blocca l'use case/modello/provider in <1 minuto e degrada a un processo manuale noto.

### 4.1 Esempio applicato: estrazione documenti (DocsAI)

Scenario: **1,2M documenti/anno**; baseline con modello grande (2.400 token input, 350 output per documento; prezzi illustrativi €3,00/M input e €12,00/M output). Con routing 70% small / 30% large, cache 50% sull'input, output ridotto a 250 token, +5% retry, il costo annuo passa da **€13.680 a €3.827** (−72%), cioè da **€0,0114 a €0,0032 per documento**. Il routing è ammesso solo se l'eval di qualità resta ≥ baseline; in caso di regressione si torna al modello large o a revisione umana.

## 5. Conseguenze

### Positive

- **€2,0M di costi AI/token evitati in 3 anni** rispetto alla traiettoria non governata (€8,8M → €6,8M), senza contare i benefici di produttività.
- **Costo per documento −72%** e costo per ticket assistito ≤€0,35 nel target 2028.
- **100% degli use case AI registrati, classificati e con owner/budget**, con evidenze di conformità pronte per audit e clienti.
- Riduzione del rischio di fuga di dati, uso di modelli non approvati e decisioni automatiche non conformi.
- I team ottengono un percorso self-service rapido per i casi R1 e un catalogo di pattern riutilizzabili (RAG, estrazione, summarization).

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| L'AI Gateway diventa un single point of failure per l'AI | Medio | Deployment multi-zona, health check, fallback provider EU, graceful degradation a processo manuale, SLO del gateway |
| Latenza aggiuntiva del proxy + DLP + validazione | Basso/Medio | Caching, connessioni persistenti, budget di latenza per use case, misura p95 |
| Restrizione della libertà tecnica dei team (modelli in allowlist) | Medio | Processo di allowlist rapido (SLA 5 giorni), sandbox per valutazione, catalogo modelli aggiornato |
| Costo di piattaforma, eval e governance | Medio | Costo incluso nella spesa AI programmata (€1,2M/€2,2M/€3,4M); automazione delle eval e del token metering |
| Qualità/accuratezza dei modelli piccoli | Medio | Eval gate, routing per classe di complessità, human-in-the-loop, monitoraggio drift e feedback |
| Rischio di "guardrail" aggirati con shadow AI | Medio | Scoperta egress/Shadow AI, blocchi di rete verso provider non in allowlist, formazione, self-service interno come alternativa |

### 5.1 Spesa AI: governata vs non governata (€M)

| Anno | Governata (con guardrail) | Non governata (scenario B) | Costo evitato |
|---|---:|---:|---:|
| 2027 | 1,20 | 1,50 | 0,30 |
| 2028 | 2,20 | 2,90 | 0,70 |
| 2029 | 3,40 | 4,40 | 1,00 |
| **Totale 2027–2029** | **6,80** | **8,80** | **2,00** |

> La spesa AI **non è inclusa** nel run applicativo APM di €31,03M né nel NPV base di +€32,38M; il costo evitato di €2,0M è un upside non conteggiato nel business case. Gli investimenti di piattaforma AI sono all'interno della spesa AI e del budget di programma.

## 6. Ritorno economico

| Voce | Valore | Note |
|---|---:|---|
| Costo evitato vs scenario non governato (3 anni) | **€2,0M** | Upside non incluso nel NPV base APM |
| Costo per documento (DocsAI) | **€13.680 → €3.827/anno** (−72%) | 1,2M documenti; qualità ≥ baseline via eval |
| Costo per ticket assistito (target 2028) | ≤€0,35 | Use case copilot customer service |
| Spesa AI programmata (2027–2029) | €1,2M / €2,2M / €3,4M | Include piattaforma, token, eval, sicurezza |
| Riduzione retry/overhead | ~5% sul costo ottimizzato | Hard cap e validazione a monte |
| Costo di incidente evitato | Non quantificato | Sanzioni GDPR/NIS2, danno reputazionale, interruzione operativa |

- **Payback delle funzionalità di guardrail:** incluso nella piattaforma AI; il risparmio di €0,3M già nel 2027 e €0,7M nel 2028 eccede il costo incrementale di gateway, token ledger ed eval (stimato ~€0,25M/anno, parte della spesa AI).
- **Qualità come vincolo economico:** nessuna ottimizzazione di costo è ammessa se riduce l'accuratezza sotto la soglia concordata; il costo evitato è al netto del modello large necessario a mantenere la qualità.

## 7. Guardrail e implementazione

| Guardrail | Regola | Enforcement | Evidenza |
|---|---|---|---|
| `AI-001` | Use case registrato e classificato R1–R3; R0/R4 vietati | Registro use case + AI Gateway | Record registro, audit |
| `AI-002` | Modello in allowlist, versione pinnata | AI Gateway + registro modelli | Log richieste, inventario modelli |
| `AI-003` | Residenza EU, nessun training provider su dati Ferrium | Configurazione provider + DPA + policy gateway | DPA, report DLP, attestazioni |
| `AI-004` | Budget token, quota e kill switch configurati e testati | AI Gateway + GitOps | Token ledger, test di kill switch |
| `AI-005` | Eval suite e human oversight per R2/R3; FRIA per R3; DPIA se PII | Pipeline eval + AI Governance Committee | Report eval, DPIA/FRIA, verbali |

**Piano di adozione:**

- **Q1 2027:** AI Gateway in produzione, migrazione forzata di A29 DocsAI con DLP/budget/kill switch, registro use case, baseline del Token Ledger; policy `AI-*` in CI.
- **Q2–Q3 2027:** forecast e cold-chain anomaly detection su lakehouse/AI platform; copilot customer service in pilota R2 con eval; chargeback token pilota.
- **Q4 2027–2028:** scale degli use case approvati, ottimizzazione caching/routing, espansione chargeback, audit e certificazioni (ISO/IEC 42001 come roadmap).

## 8. Trigger di rivalutazione

- Variazione del prezzo dei modelli/provider >20% o cambio delle condizioni di data usage/residenza.
- Incidente SEV-1/SEV-2 (fuga dati, uso vietato, decisione AI con impatto legale/safety, drift grave).
- Regressione della qualità/eval sotto soglia in due release consecutive o aumento del tasso di correzione umana.
- Spesa AI/anno >110% del budget per due trimestri o costo per unità di business sopra target.
- Nuove linee guida EU AI Act, GDPR, NIS2 o requisiti specifici di clienti enterprise.
- Superamento del 30% di workload su un singolo modello/provider (concentrazione).
- Cambio del modello di governance (es. nuovo AI Governance Committee) o nuovi use case R3.

## 9. Collegamenti

- FinOps e AI Governance (dettaglio operativo, RACI, incidenti, KPI) → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- Architettura AI Platform → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md) §7.2
- Template intake AI → [`templates/ai-use-case-intake.yaml`](../templates/ai-use-case-intake.yaml)
- Guardrail AI → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego), [`policies/ai-guardrails.rego`](../policies/ai-guardrails.rego)
- Diagramma guardrail AI → [`diagrams/finops-ai-guardrails.mmd`](../diagrams/finops-ai-guardrails.mmd)
- Indice ADR → [`adr/README.md`](README.md)
