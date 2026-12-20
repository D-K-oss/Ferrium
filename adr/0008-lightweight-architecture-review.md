# ADR-0008 — Architecture Review leggera: tiering per rischio e guardrail automatici in CI

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO, Head of Architecture, CISO, CIO, Head of Platform Engineering, CFO (delegato) |
| **Capacità impattate** | C16, C18, C19 e governo di tutte le capability |
| **Servizi / processi** | Architecture Review Board (ARB), Architecture Review Office (ARO), CI/CD, OPA/Conftest, catalogo servizi, registro ADR/waiver |
| **ADR collegati** | Tutti gli ADR; in particolare [ADR-0002](0002-api-gateway-and-event-standard.md), [ADR-0004](0004-ai-token-guardrails.md), [ADR-0007](0007-finops-showback-chargeback.md) |

---

## 1. Contesto

Ferrium ha oggi un **Architecture Review Board** che si riunisce una volta al mese e approva manualmente i progetti oltre una certa soglia. Il processo soffre di tre problemi:

1. **Lentezza:** il lead time medio di una decisione architetturale è di ~15 giorni lavorativi, con code che slittano di un mese; i team percepiscono la governance come un ostacolo.
2. **Copertura insufficiente:** le decisioni quotidiane (nuove API, tag, sicurezza, costi, AI) non passano dall'ARB; i guardrail sono linee guida in slide, non verificabili.
3. **Mancanza di tracciabilità:** decisioni prese in chat o email, waiver senza scadenza, nessuna metrica su esiti e costi.

Con 8 team di dominio, un'architettura a piattaforma e l'adozione di AI, il modello manuale non scala. Serve un modello che **automatizzi il 70%+ dei cambiamenti** e riservi la revisione umana a ciò che è davvero rischioso, costoso o trasversale.

## 2. Driver della decisione

1. **Velocità:** ridurre il lead time di review del 60%+ e mantenere un SLA chiaro per ogni classe di richiesta.
2. **Controllo:** rendere i guardrail eseguibili, versionati e testati (policy as code), non discrezionali.
3. **Proporzionalità:** più attenzione per Tier 0, AI ad alto rischio, dati sensibili e spese elevate; self-service per il resto.
4. **Tracciabilità:** ogni decisione rilevante ha un record, un ADR o un contratto d'architettura con owner e scadenza.
5. **Sostenibilità organizzativa:** costo di governance <€0,2M/anno, pochi incontri, tanto automatismo.
6. **Miglioramento continuo:** metriche pubblicate, retrospettiva trimestrale, aggiornamento delle policy basato su evidenze.

## 3. Opzioni valutate

| Opzione | Descrizione | Lead time tipico | Valutazione |
|---|---|---:|---|
| **A — ARB centralizzato attuale** | Riunione mensile, approvazione manuale per progetto, checklist in slide | ~15 giorni | Lento, non copre i cambi quotidiani, collo di bottiglia, poca aderenza |
| **B — Nessuna governance** | Autonomia totale dei team, linea guida non vincolanti | Ore | Veloce ma inaccettabile: rischio sicurezza, costi, AI non conformi, lock-in e debito tecnico |
| **C — Risk-based tiering + guardrail automatici in CI (scelta)** | Auto-approvazione per i cambi conformi; Tier 1/2/3 con SLA 2/5/10 giorni; policy OPA/Conftest; ADR e Architecture Contract; waiver a scadenza | **<5 min per Tier 0; 2–10 gg per gli altri** | Bilancia velocità e controllo; richiede investimento iniziale in policy e cambio culturale |
| **D — Governance federata con checklist manuali** | Domain architect decidono localmente con checklist e review tra pari | ~5–8 giorni | Migliore di A, ma non scala e non garantisce coerenza; poca evidenza per audit |

## 4. Decisione

Si adotta un modello di **Architecture Review leggera, risk-based e automatizzata**:

1. **Tiering a 4 livelli:**
   - **Tier 0 — Auto (<5 min):** cambi conformi ai guardrail, in domini esistenti, senza nuovi rischi/costi; approvazione automatica della pipeline.
   - **Tier 1 — Fast-track (SLA 2 giorni):** nuovo servizio/API in dominio esistente, nuova integrazione standard, AI R1, delta costo <€20k/anno; 1–2 architetti in modalità asincrona.
   - **Tier 2 — Domain Review (SLA 5 giorni):** nuovo servizio Tier 0/1, modifiche a SLO/RTO/RPO, dati confidential/restricted, AI R2, EDI/B2B, delta costo €20k–€100k, eccezioni; domain architect + Security + FinOps (+ DPO se PII).
   - **Tier 3 — ARB (SLA 10 giorni):** cambi di piattaforma/provider/regione, nuovi domini critici, AI R3, one-off >€250k, impatto multi-dominio, deroghe ai guardrail; ARB con CTO (chair), Head of Architecture, CISO, Platform, Data/AI, FinOps e invitati CFO/DPO/Legal/Procurement.
2. **Policy as code:** i guardrail (`API-*`, `SEC-*`, `DATA-*`, `FIN-*`, `RES-*`, `AI-*`, `LEG-001`, `REV-001`) sono implementati in Rego e testati con `opa test`; la pipeline esegue validazione schema, policy eval, API lint, secret/IaC scan, tiering e registrazione nel catalogo. Vedi [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego) e [`policies/architecture_guardrails_test.rego`](../policies/architecture_guardrails_test.rego).
3. **Intake unico:** richiesta YAML standard ([`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml)) o issue template; la richiesta incompleta viene respinta automaticamente senza consumare SLA.
4. **Decisioni e tracciabilità:** decision record `AR-YYYY-NNN`; ADR obbligatorio per decisioni strutturali/trasversali; Architecture Contract obbligatorio per servizi in produzione; registro waiver con scadenza massima 90 giorni e blocco automatico alla scadenza.
5. **Organizzazione:** ARB ridotto a una sessione di 60 minuti ogni due settimane; il lavoro operativo è svolto da domain architect e Architecture Review Office (0,5 FTE); i casi Tier 1/2 sono asincroni.
6. **Metriche pubbliche:** auto-approval rate, lead time, SLA compliance, guardrail pass rate, waiver scaduti, copertura ADR/contract, costo evitato; review trimestrale in QBR.

## 5. Conseguenze

### Positive

- **≥70% dei cambiamenti auto-approvati** senza riunioni; il time-to-platform scende a pochi giorni.
- **Lead time di review ridotto di oltre il 60%**: da ~15 giorni a un mediano ≤3 giorni nel 2027 e ≤2 giorni nel 2028, con SLA espliciti.
- **Guardrail coerenti e verificabili:** le stesse regole valgono in CI, in admission e nel catalogo; evidenze automatiche per audit e clienti.
- **Tracciabilità completa:** ADR, Architecture Contract, decision record e registro waiver; nessun waiver scaduto non rilevato.
- **Costo di governance contenuto:** ~0,5 FTE ARO + ~2 h/mese per i membri ARB (≈€0,15M/anno), inclusi nel budget esistente e non aggiunti al one-off di programma.
- **Migliore allineamento tra team:** i domain architect sono un punto di contatto vicino ai prodotti, non un comitato distante.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Investimento iniziale in policy, template e automazione | Medio | Riuso di OPA/Conftest, template pronti, supporto Platform Engineering; costo incluso nel programma |
| Rischio di falsi positivi (guardrail troppo rigidi) che rallentano i team | Medio | Test delle policy, messaggi di errore chiari, canale di feedback, revisione trimestrale, waiver per i casi derogabili |
| Rischio di falsi negativi (guardrail troppo permissivi) o "checklist fatigue" | Medio | Red team delle policy, audit trimestrale su un campione, guardrail bloccanti su sicurezza/AI/FinOps, ARB su Tier 3 |
| Necessità di compilare YAML e ADR (attrito percepito) | Medio | Form auto-generati dalla issue template, esempi, validazione guidata, "definition of done" chiara |
| Cambiamento culturale: da approvazione gerarchica a ownership dei team | Alto | Sponsorship CTO, formazione, comunicazione dei benefici, early wins, ARB che decide solo su eccezioni e rischi |
| Possibile contenzioso su tiering e priorità | Basso/Medio | Criteri oggettivi nel documento, escalation con SLA, decisione ARB registrata |

## 6. Ritorno economico

| Voce | Valore | Note |
|---|---:|---|
| Costo annuo del modello di governance | **~€0,15M** | 0,5 FTE ARO + 2 h/mese ARB + tooling; incluso nel budget IT |
| Auto-approvazione | **≥70%** dei cambiamenti | Riduzione del carico di review e delle riunioni |
| Lead time di review | **−60%+** | Da ~15 giorni a ≤3 giorni (mediano, 2027) e ≤2 giorni (2028) |
| Spesa evitata da design review e riuso | **≥€1,5M/anno** (target) | Duplicati evitati, scelta di servizi esistenti, prevenzione di soluzioni non conformi; non incluso nel NPV base |
| Waiver scaduti | **0** | Nessun costo nascosto o deroga permanente |
| Copertura ADR / contratti | **100%** decisioni trasversali / servizi in produzione | Riduzione del rischio di lock-in e debito tecnico |

- **Beneficio/costo:** anche raggiungendo solo il 20% del target di spesa evitata (€0,3M/anno), il beneficio è circa il doppio del costo annuo di governance; il beneficio di velocità (decisioni in giorni invece che settimane) abilita i benefici del programma e riduce il time-to-market.
- **Nessun doppio conteggio:** la spesa evitata e il risparmio di lead time non sono inclusi nel business case base di €19,82M/anno; sono upside non monetizzati nel NPV.

## 7. Guardrail e implementazione

| Elemento | Implementazione | Evidenza |
|---|---|---|
| Policy guardrail | Rego in `policies/`, test unitari, esecuzione in CI | `opa test policies`, log CI |
| Tiering automatico | Workflow CI + label/issue template | Registro review con tier, SLA e decisione |
| Intake | YAML + issue template + validazione schema | Richiesta versionata nella PR |
| Decisioni | Decision record `AR-YYYY-NNN`, ADR per decisioni strutturali | Registro ADR e decisioni |
| Architecture Contract | Template obbligatorio per servizi in produzione | Catalogo servizi |
| Waiver | Scadenza max 90 giorni, blocco automatico, registro | Dashboard waiver |
| Metriche | Dashboard governance aggiornata automaticamente | QBR CTO/CFO |

**Piano di adozione:**

- **Dic 2026 – Gen 2027:** approvazione ADR, pubblicazione policy e template, formazione di domain architect e team, attivazione intake e dashboard.
- **Q1 2027:** avvio operativo; prime 4 quick win e 3 API pilota con guardrail; revisione settimanale dei casi e tuning delle policy.
- **Q2–Q4 2027:** estensione a tutte le wave; misura di auto-approval, SLA, waiver; prima retrospettiva trimestrale.
- **2028:** regime; audit interno semestrale; revisione annuale di tier, policy e SLA.

## 8. Trigger di rivalutazione

- Auto-approval rate <60% per due mesi o lead time mediano >5 giorni lavorativi.
- SLA compliance <85% per due mesi o backlog di richieste oltre SLA >5.
- Uno o più waiver scaduti rilevati in produzione, o incidente SEV-1/2 causato da un cambiamento che avrebbe dovuto essere bloccato dai guardrail.
- Tasso di falsi positivi >15% delle richieste o insoddisfazione dei team rilevata con survey <3,5/5.
- Aumento del costo di governance >€0,25M/anno o necessità di nuovi tier per fusioni/acquisizioni.
- Modifica sostanziale del quadro normativo (es. nuovi obblighi di documentazione AI) che richieda guardrail aggiuntivi.

## 9. Collegamenti

- Processo completo, ruoli, tier, waiver, metriche → [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md)
- Policy guardrail → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego), [`policies/architecture_guardrails_test.rego`](../policies/architecture_guardrails_test.rego)
- Template → [`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml), [`templates/architecture-contract.md`](../templates/architecture-contract.md), [`templates/ai-use-case-intake.yaml`](../templates/ai-use-case-intake.yaml)
- Allineamento TOGAF 10 → [`docs/07-togaf10-adm-mapping.md`](../docs/07-togaf10-adm-mapping.md)
- Indice ADR → [`adr/README.md`](README.md)
