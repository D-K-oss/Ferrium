# 02 — Application Portfolio Management (APM) e decisioni Q1

**Fase TOGAF 10:** Phase E (Opportunities & Solutions) + Phase F (Migration Planning), con input da Phase B/C.  
**Dataset machine-readable:** [`02-apm-rationalization.csv`](02-apm-rationalization.csv) (30 applicazioni, 26 colonne).  
**Obiettivo:** decidere in Q1 2027 cosa **dismettere (Retire)**, **consolidare**, **modernizzare** o **mantenere** (Retain), con costo, valore di business, rischio tecnico e ritorno economico tracciabili.

---

## 1. Perimetro e baseline

Il perimetro APM copre **30 applicazioni** che abilitano le **20 capacità** di [`01-business-capability-map.md`](01-business-capability-map.md). Sono escluse dal perimetro: postazioni di lavoro, rete/telefonia e strumenti di sicurezza perimetrale.

| Voce di run 2026 | €M/anno | Quota del run applicativo | Note |
|---|---:|---:|---|
| Cloud, hosting e infrastruttura | 18,60 | 36,6% | Colo Milano, DR Torino, SaaS UE, un pilota ombra Azure |
| Licenze, manutenzione e subscription | 22,10 | 43,5% | Include SAP ECC, IBM IIB/Sterling, Oracle, SaaS |
| Supporto applicativo e AMS | 10,15 | 20,0% | Corpo fisso e ticket; alta quota su A01/A14 |
| **Totale run applicativo APM** | **50,85** | **100%** | €0,82 per spedizione su 62M spedizioni |
| Spesa tecnologica complessiva 2026 | 84,00 | — | €21,5M personale interno, €5,2M network, €2,8M security/tool, €3,65M altro |

> **Regola di attribuzione:** ogni applicazione ha un owner IT e almeno una capacità di business. I costi condivisi (piattaforma API, osservabilità, data platform) sono attribuiti pro-quota nel modello FinOps descritto in [`04-finops-ai-governance.md`](04-finops-ai-governance.md).

---

## 2. Modello di valutazione

### 2.1 Input

| Dimensione | Scala | Significato |
|---|---|---|
| **Business Value (BV)** | 1–5 | Criticità per ricavi, servizio al cliente, operations e continuità. 5 = revenue/operations-critical. |
| **Strategic Fit (SF)** | 1–5 | Aderenza alla strategia 2028 (API-first, composable, EU/zero-trust, differenziazione). 1 = costo evitabile o capacità commodity. |
| **Technical Risk (TR)** | 1–5 | Rischio tecnologico combinato: obsolescenza/EOL, vulnerabilità, età ultimo major update, concentrazione know-how, integrazioni point-to-point. 5 = rischio massimo. |
| **Cost Pressure (CP)** | 1–5 | `MIN(5; run_cost_€k / 2.000)`. Un'app da €10M/anno ha CP 5; una da €1M ha CP 0,5. |
| **Data sensitivity** | 1–5 | PII, dati finanziari, dati safety/cold-chain, segreti commerciali. Usata per i guardrail, non per lo score. |
| **Integration count** | numero | Numero di interfacce punto-punto o flussi propri. Indica costo di uscita. |

### 2.2 Formule

```text
Value Index (VI)          = 0,60 × BV + 0,40 × SF              [1–5]
Cost Pressure (CP)        = MIN(5; run_cost_€k / 2.000)        [1–5]
Rationalization Priority  = 20 × (0,40×BV + 0,20×SF + 0,25×TR + 0,15×CP)   [20–100]

Saving run-rate (€k/anno) = run_cost_as_is − run_cost_target
Net 3-year benefit        = Σ saving_realizzati − one_off_cost
NPV @ 8%                  = −one_off_t0 + Σ saving_t / (1,08)^t
```

La priorità è volutamente **sbilanciata sul rischio tecnico e sul valore di business**: un'app economica ma critica e fragile (es. A14 BillMaster) deve entrare in roadmap prima di un'app costosa ma sana. Il costo pressione evita che i piccoli sistemi EOL saturino la coda.

### 2.3 Regole di decisione (in ordine di precedenza)

1. **Retire** se `BV ≤ 2` **e** `SF ≤ 2`: capacità non differenziante, logica coperta da un target service o sostituita da un servizio esterno (es. e-invoicing). Richiede piano di archiviazione dati e rispetto dei retention obbligatori.
2. **Consolidate** se `SF ≤ 3` **e** esiste un'alternativa target nella stessa capacità o in una capacità adiacente (overlap funzionale, doppio portale, doppio tool, doppio ETL, ESB sostituito da gateway + eventi). Include la migrazione dei dati e l'integrazione dell'alternativa.
3. **Modernize** se `BV ≥ 4` **e** (`TR ≥ 4` **oppure** lifecycle a rischio EOL **oppure** il sistema è un abilitatore strategico con gap di maturità ≥2): upgrade, sostituzione con SaaS + API facade, o estrazione di servizi con strangler.
4. **Retain** in tutti gli altri casi: nessun investimento di razionalizzazione, solo adeguamento API/tagging/sicurezza e rinnovo contrattuale con clausole di uscita.

Le decisioni sono state validate una per una; eventuali deroghe richiedono un **waiver** con scadenza (vedi [`06-architecture-review-governance.md`](06-architecture-review-governance.md)).

---

## 3. Risultato del portafoglio

### 3.1 Sintesi per azione

| Azione | App | Run as-is (€M) | Run target (€M) | Risparmio run-rate (€M) | One-off (€M) | Spesa Q1 2027 (€M) | Quota risparmio |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Retire** | 4 | 3,10 | 0,00 | **3,10** | 0,94 | 0,51 | 15,6% |
| **Consolidate** | 7 | 6,80 | 1,03 | **5,77** | 3,34 | 1,24 | 29,1% |
| **Modernize** | 11 | 32,20 | 21,25 | **10,95** | 22,30 | 4,05 | 55,2% |
| **Retain** | 8 | 8,75 | 8,75 | **0,00** | 0,00 | 0,00 | 0,0% |
| **Totale** | **30** | **50,85** | **31,03** | **19,82** | **26,58** | **5,80** | **100%** |

- **Riduzione del run applicativo:** −39,0% (€19,82M/anno).
- **One-off:** €26,58M, di cui €5,80M nel Q1 2027 (21,8%) e €15,58M nel 2027.
- **Q1 2027:** tutte le 22 decisioni di razionalizzazione vengono approvate; 4 quick win completati entro il 31/03 generano **€1,62M di run-rate** con **€0,51M** di one-off (payback ~3,8 mesi).

### 3.2 Sintesi per dominio

| Dominio | App | Run as-is (€M) | Run target (€M) | Risparmio (€M) | Riduzione | Azioni principali |
|---|---:|---:|---:|---:|---:|---|
| Core Logistics | 9 | 21,40 | 12,85 | 8,55 | −40,0% | A01 strangler, A02 SaaS, A04 rebuild, A07 IoT, A09 retire |
| Commercial & Customer | 6 | 8,10 | 4,55 | 3,55 | −43,8% | A05/A12 consolidamento portali, A10 pricing API, A14 billing service, A15 retire |
| Corporate Services | 5 | 8,45 | 7,10 | 1,35 | −16,0% | A16 clean core/API facade, A19 consolidamento EHS |
| Data & Technology | 10 | 12,90 | 6,53 | 6,37 | −49,4% | A21 lakehouse, A22 retire, A23→A24/A28 consolidamento, A26 retire, A29/A30 consolidamento AI |
| **Totale** | **30** | **50,85** | **31,03** | **19,82** | **−39,0%** | |

### 3.3 Top 10 per priorità di razionalizzazione

| # | App | Capacità | Azione | BV | SF | TR | Run as-is (€k) | Priorità /100 |
|---:|---|---|---|---:|---:|---:|---:|---:|
| 1 | A01 FREIGHT-ONE TMS Core | C01, C02, C03, C06, C08, C12 | Modernize (strangler) | 5 | 3 | 5 | 9.800 | **91,7** |
| 2 | A14 BillMaster | C12 | Modernize (estrazione servizio) | 5 | 4 | 5 | 2.600 | **84,9** |
| 3 | A03 WarehousePro WMS | C04 | Modernize (upgrade + API) | 5 | 4 | 4 | 3.100 | **80,6** |
| 4 | A28 EDI Gateway | C18 | Modernize (managed EDI/B2B API) | 5 | 4 | 4 | 1.500 | **78,2** |
| 5 | A04 DriverMate | C03, C05 | Modernize (rebuild API-first) | 5 | 4 | 4 | 1.400 | **78,1** |
| 6 | A16 ERP Finance (SAP ECC) | C13, C14 | Modernize (decision gate S/4HANA) | 4 | 4 | 4 | 4.800 | **75,2** |
| 7 | A07 ColdChain Monitor | C07 | Modernize (cloud IoT) | 4 | 4 | 4 | 1.800 | **70,7** |
| 8 | A05 TrackWeb | C06, C10 | Consolidate (in Customer Portal) | 4 | 3 | 5 | 900 | **70,3** |
| 9 | A02 RouteMaster | C02 | Modernize (SaaS + facade) | 4 | 2 | 5 | 2.200 | **68,3** |
| 10 | A10 QuotePro | C09 | Modernize (pricing API) | 4 | 3 | 4 | 1.100 | **65,7** |

> Il punteggio completo per tutte le 30 applicazioni è nella colonna `priority_score` del CSV. I valori sono calcolati, non inseriti a mano.

---

## 4. Decisioni Q1 2027

Tutte le **22 decisioni di razionalizzazione** (Retire, Consolidate, Modernize) vengono approvate nel Q1 2027. Quattro chiudono entro il 31 marzo (quick win); le altre avviano nel trimestre l'esecuzione secondo la wave di riferimento.

### 4.1 Quick win completati entro il 31 marzo 2027

| App | Azione | Cosa succede in Q1 | One-off (€k) | Run-rate saving (€k/anno) | Payback |
|---|---|---|---:|---:|---:|
| A09 ReturnsHub | Retire | Spegnimento, archivio dati, redirect al Returns & Exception service | 180 | 500 | 4,3 mesi |
| A15 InvoiceMail | Retire | Spegnimento stampa/mail, integrazione e-invoicing API/SDI | 90 | 400 | 2,7 mesi |
| A26 Legacy Monitoring | Retire | Dismissione dopo gate di copertura ObservaCloud | 120 | 600 | 2,4 mesi |
| A29 DocsAI Pilot | Consolidate | Migrazione forzata su AI Gateway centrale con DLP, budget e kill switch | 120 | 120 | 12,0 mesi |
| **Totale quick win** | | | **510** | **1.620** | **3,8 mesi** |

### 4.2 Decisioni approvate in Q1 e piano di esecuzione

| App | Azione | Decisione Q1 | Ambito Q1 | Completamento | One-off (€k) | Saving (€k/anno) |
|---|---|---|---|---|---|---:|---:|
| A09 ReturnsHub | Retire | Approva retire (quick win) | Decommissioning entro 31/03 e redirect | Q1 2027 | 180 | 500 |
| A15 InvoiceMail | Retire | Approva retire (quick win) | Spegnimento stampa/mail, e-invoicing API/SDI | Q1 2027 | 90 | 400 |
| A26 Legacy Monitoring | Retire | Approva retire (quick win) | Dismissione dopo gate copertura ObservaCloud | Q1 2027 | 120 | 600 |
| A29 DocsAI Pilot | Consolidate | Approva consolidamento (quick win) | Migrazione su AI Gateway con DLP e budget token | Q1 2027 | 120 | 120 |
| A01 FREIGHT-ONE | Modernize | Approva strangler | Gate, API facade, CDC ordini/spedizioni, freeze nuovi moduli | Q4 2028 | 6.800 | 4.600 |
| A14 BillMaster | Modernize | Approva estrazione | Event contract e parallel run billing | Q4 2027 | 1.900 | 1.100 |
| A03 WarehousePro | Modernize | Approva upgrade + API | Accordo vendor, assessment, no migrazione in peak | Q4 2027 | 1.800 | 700 |
| A28 EDI Gateway | Modernize | Approva managed EDI | Design e migrazione top 5 partner | Q4 2027 | 700 | 600 |
| A04 DriverMate | Modernize | Approva rebuild | Discovery + pilot BFF con 120 driver | Q3 2027 | 1.100 | 550 |
| A16 SAP ECC | Modernize | Decision gate S/4HANA | Clean-core assessment e API facade | Q4 2028 | 4.200 | 1.000 |
| A07 ColdChain | Modernize | Approva cloud IoT | Design Azure IoT/Event Hubs, security review | Q4 2027 | 900 | 700 |
| A05 TrackWeb | Consolidate | Approva consolidamento | API Track & Trace, redirect, freeze feature | Q2 2027 | 350 | 900 |
| A02 RouteMaster | Modernize | Approva replace SaaS | RFP chiusa, contratto e adapter API | Q3 2027 | 950 | 950 |
| A10 QuotePro | Modernize | Approva estrazione pricing | Servizio prezzi + parallel run | Q3 2027 | 650 | 450 |
| A23 Legacy ESB | Consolidate | Approva ritiro ESB | Facade e top 8 flussi su Kong/Event Hubs | Q4 2027 | 1.500 | 2.800 |
| A24 Kong Gateway | Modernize | Approva piattaforma API/eventi | Upgrade Kong Enterprise su AKS, HA, GitOps | Q4 2027 | 700 | −1.200 |
| A21 EDW Oracle | Modernize | Approva lakehouse | Bronze/silver e migrazione 2 data mart | Q4 2027 | 2.600 | 1.500 |
| A13 OrderDesk | Consolidate | Approva consolidamento | Order Intake UI/API, pilot 3 filiali | Q3 2027 | 420 | 550 |
| A22 ETLNight | Retire | Approva ritiro | Inventory job, freeze ETL, ingestion gestita | Q3 2027 | 550 | 1.600 |
| A12 PartnerWeb | Consolidate | Approva consolidamento | Customer & Partner Portal | Q3 2027 | 300 | 700 |
| A19 SafeWork EHS | Consolidate | Approva consolidamento | Migrazione in PeopleSuite EHS | Q2 2027 | 350 | 350 |
| A30 ForecastXL | Consolidate | Approva consolidamento | Forecast in lakehouse/AI platform | Q2 2027 | 300 | 350 |
| **Totale decisioni** | **22 app** | | | | **26.580** | **19.820** |

> **Nota sui numeri:** A24 assorbe la funzione gateway + event backbone; il suo run target sale da €0,5M a €1,7M (+€1,2M, indicato come savings negativo nel CSV) mentre A23 scende a zero. Il risparmio netto sul perimetro gateway/ESB è **€1,6M/anno** (A23 €2,8M − A24 €1,2M); aggiungendo il managed EDI (A28, +€0,6M) il beneficio netto complessivo di integrazione è **€2,2M/anno**.

### 4.3 Applicazioni mantenute (Retain)

| App | Motivo | Azione 2027 |
|---|---|---|
| A06 ParcelScan | Componente device stabile e a basso rischio | Integrazione API in Driver App, nessuna sostituzione |
| A08 FleetTel | SaaS maturo, costo contenuto | Rinnovo con clausola API/exit, integrazione telemetria |
| A11 CRM Cloud | SaaS strategico e sano | Ottimizzazione licenze, eventi cliente verso Customer 360 |
| A17 ProcureCloud | Commodity P2P a basso rischio | Integrazione P2P via API con ERP facade |
| A18 PeopleSuite HR | Piattaforma HCM stabile | Base per consolidare EHS, integrazione API |
| A20 GRC Shield | Conforme e a basso rischio | Risk register via API, evidenze NIS2 automatizzate |
| A25 ObservaCloud | Osservabilità matura | Standard OpenTelemetry, telemetria costo per servizio |
| A27 ITSM Cloud | Costo basso, processo standard | Automazione service catalog e change |

---

## 5. Business case e realizzo benefici

### 5.1 Profilo di cassa e benefici

| Voce (€M) | 2027 | 2028 | 2029 | 2030 | 2031 | 2027–2031 |
|---|---:|---:|---:|---:|---:|---:|
| Benefici run-rate realizzati | 3,22 | 14,22 | 19,82 | 19,82 | 19,82 | 76,90 |
| Investimento one-off | (15,58) | (11,00) | — | — | — | (26,58) |
| **Flusso netto** | **(12,37)** | **3,22** | **19,82** | **19,82** | **19,82** | **50,32** |
| Flusso netto cumulato | (12,37) | (9,15) | 10,68 | 30,50 | 50,32 | — |

> **NPV del programma @ 8% (investimento a t=0): +€4,32M su 3 anni, +€32,38M su 5 anni.**

**Assunzioni di realizzo:**

- Un'app completa genera il risparmio dal trimestre successivo alla data di completion: Q1 → 9 mesi nel 2027, Q2 → 6 mesi, Q3 → 3 mesi, Q4 → 0 mesi nel 2027.
- Run-rate exit: **Q1 2027 €1,62M → Q2 €3,22M → Q3 €8,02M → Q4 2027 €14,22M → Q4 2028 €19,82M**.
- Spesa one-off: €15,58M nel 2027 (di cui €5,80M in Q1), €11,00M nel 2028.
- WACC 8%, investimento trattato conservativamente come impiego a t=0 per il NPV; nessun valore terminale oltre il 2031.

### 5.2 Indicatori economici

| Metrica | 3 anni (2027–2029) | 5 anni (2027–2031) |
|---|---:|---:|
| Benefici cumulati | €37,26M | €76,90M |
| Investimento | €26,58M | €26,58M |
| Beneficio netto | **€10,68M** | **€50,32M** |
| ROI | **40,2%** | **189,3%** |
| NPV @ 8% | **+€4,32M** | **+€32,38M** |
| Payback cumulativo | ~30 mesi (giugno 2029) | — |

**Sensibilità (5 anni):** con benefici −20% il NPV resta positivo per **€20,6M**; con one-off +20% il NPV resta positivo per **€27,1M**; con WACC 10% il NPV 5 anni è **€28,8M**; nello scenario combinato benefici −20% e one-off +20% il NPV è comunque **+€15,3M**. Il caso regge quindi anche in uno scenario conservativo.

### 5.3 Effetto sulla spesa tecnologica

- Run applicativo: da **€50,85M** a **€31,03M** (−€19,82M).
- Nuova spesa AI (piattaforma + token, gestita in FinOps): **€1,2M nel 2027 → €2,2M nel 2028 → €3,4M nel 2029**; non è inclusa nel run target APM né nel NPV base.
- Spesa tecnologica run-rate 2029: circa **€67,6M** (€84,0M − €19,8M + €3,4M), **−19,5%** rispetto al 2026 a fronte di +10% di volume spedizioni.
- Costo run applicativo per spedizione: **€0,82 → €0,46** (−44%) su 62M → 68M spedizioni.
- Costi AI/token evitati rispetto a una traiettoria non governata: **€2,0M cumulati 2027–2029** (upside, non conteggiato nel business case).

---

## 6. Esecuzione, rischi e controlli

### 6.1 Exit criteria per azione

| Azione | Exit criteria obbligatori |
|---|---|
| Retire | Dati archiviati secondo retention e legal hold; integrazioni spente o reindirizzate; accessi revocati; contratto chiuso; evidenza nel CMDB/FinOps |
| Consolidate | Funzionalità equivalenti validate dall'utente; migrazione dati riconciliata 100%; integrazioni via API/eventi; vecchia app spenta e costo rimosso dal forecast |
| Modernize | Contratto API/eventi versionato; parallel run e reconciliation; SLO e runbook; FinOps tags; nessun ritorno al modulo legacy; costo target misurato per 2 cicli |
| Retain | Rinnovo con clausola API/exit; security review; dati classificati; owner e budget aggiornati |

### 6.2 Rischi principali e mitigazioni

| Rischio | Prob. | Impatto | Mitigazione |
|---|---|---:|---|
| Perdita di conoscenza sul monolite durante lo strangler | Alta | Alto | Code mining, pair programming con team legacy, contract test, documentazione viva, retention di 2 esperti fino a decommissioning |
| Freeze o regressioni in peak season | Media | Alto | Nessuna migrazione tra il 15 novembre e il 5 gennaio; migrazioni in finestre a basso volume; feature flag e rollback testato |
| Dipendenza da un singolo vendor SaaS | Media | Medio | Clausole API/exit, export dati, OIDC/standard aperti, revisione annuale del costo |
| Doppio costo temporaneo (run + trasformazione) | Alta | Medio | Budget di transizione nei €26,58M, benefit tracking mensile, spegnimento entro 30 giorni dall'exit criterion |
| Dati duplicati o riconciliazioni errate | Media | Alto | CDC/outbox, riconciliazione automatica, parallel run su billing e ordini, data quality owner |
| Scope creep | Media | Medio | Decisioni Q1 congelate; nuove richieste passano da Architecture Review e richiedono ADR |

### 6.3 Data dictionary del CSV

| Colonna | Tipo | Descrizione |
|---|---|---|
| `app_id`, `application` | string | Identificativo e nome dell'applicazione |
| `capability_ids` | string `;` | Capacità C01–C20 abilitate |
| `domain`, `owner` | string | Dominio di business e owner IT |
| `current_hosting`, `tech_stack` | string | Hosting e tecnologia attuali |
| `lifecycle_status` | string | Stato EOL/supporto e segnali di rischio |
| `annual_run_cost_eur_k` | int | Run as-is (€k/anno) |
| `business_value_1_5`, `strategic_fit_1_5`, `technical_risk_1_5`, `data_sensitivity_1_5` | int 1–5 | Input dello scoring |
| `integration_count`, `last_major_update_months` | int | Complessità di uscita e obsolescenza |
| `action` | enum | `Retire` / `Consolidate` / `Modernize` / `Retain` |
| `q1_decision`, `q1_execution_scope` | string | Decisione e attività Q1 2027 |
| `q1_spend_eur_k` | int | Spesa prevista nel Q1 2027 (€k) |
| `target_state`, `completion_quarter` | string | Stato target e trimestre di completamento |
| `one_off_cost_eur_k` | int | Investimento one-off (€k) |
| `target_run_cost_eur_k`, `annual_run_savings_eur_k` | int | Run target e risparmio annuo (€k); negativo = aumento |
| `priority_score` | decimal | Score 20–100 calcolato con la formula |
| `rationale` | string | Motivazione sintetica della decisione |

---

## 7. Collegamenti

- Capacità e mapping → [`01-business-capability-map.md`](01-business-capability-map.md)
- Architettura target e transizione → [`03-target-architecture.md`](03-target-architecture.md)
- FinOps e costi AI → [`04-finops-ai-governance.md`](04-finops-ai-governance.md)
- Roadmap e gate di finanziamento → [`05-roadmap-phases.md`](05-roadmap-phases.md)
- ADR rilevanti → [`adr/0002-api-gateway-and-event-standard.md`](../adr/0002-api-gateway-and-event-standard.md), [`adr/0006-strangler-composable-core.md`](../adr/0006-strangler-composable-core.md), [`adr/0007-finops-showback-chargeback.md`](../adr/0007-finops-showback-chargeback.md)
