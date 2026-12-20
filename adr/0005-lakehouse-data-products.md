# ADR-0005 — Lakehouse e Data Products su Azure Databricks + Delta Lake

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO, CIO, Head of Data/AI, DPO, CISO, Head of Finance Systems, CFO (delegato) |
| **Capacità impattate** | C17, C20; abilita C02, C06, C07, C12, C13, C16 |
| **Applicazioni / servizi** | A21 EDW Oracle, A22 ETLNight, A30 ForecastXL, Lakehouse & Data Products (S1–S8), AI Gateway |
| **ADR collegati** | [ADR-0003](0003-cloud-provider-eu-landing-zone.md), [ADR-0004](0004-ai-token-guardrails.md), [ADR-0007](0007-finops-showback-chargeback.md) |

---

## 1. Contesto

I dati di Ferrium sono oggi organizzati attorno a un **EDW Oracle (A21, €3,4M/anno)** alimentato da **ETLNight (A22, €1,6M/anno)**, con migliaia di job notturni, forte dipendenza da competenze proprietarie e latenza di **24 ore** per i dati operativi. I forecast critici di domanda e capacità vivono in file Excel (A30 ForecastXL) gestiti da pochi esperti; i team di operations e finance non hanno una vista affidabile e tempestiva di spedizioni, capacità, costi e cold-chain.

L'architettura target richiede:

- dati di dominio near-real-time per tracking, eccezioni, billing, cold-chain e operazioni;
- ownership del dato per dominio (S1–S8) e un catalogo/lineage condiviso;
- una base dati governata per forecast, pricing, revenue assurance e use case AI;
- residenza UE, classificazione, retention, mascheramento PII e controllo costi.

Il modello attuale non è in grado di sostenere questi requisiti senza costi e rischi crescenti.

## 2. Driver della decisione

1. **Time-to-data:** ridurre la latenza dei dati operativi da 24 ore a <15 minuti.
2. **Costo:** uscire da EDW ed ETL legacy e ridurre il costo per data product.
3. **Governance:** ownership per dominio, catalogo, lineage, contratti dati, qualità misurabile.
4. **Scala e streaming:** ingestione CDC/eventi, batch e uso AI/ML sullo stesso substrato.
5. **Apertura e portabilità:** formati aperti (Delta/Parquet), SQL, standard dbt e possibilità di uscita.
6. **Sicurezza e conformità:** residenza UE, ACL granulari, cifratura, mascheramento PII, audit.

## 3. Opzioni valutate

| Opzione | Descrizione | Run annuo (stima) | Valutazione |
|---|---|---:|---|
| **A — Upgrade EDW on-prem/Oracle** | Potenziare Oracle Exadata/EDW e rinnovare SSIS/ETL | ~€5,2M (inclusi nuovi hardware/appliance e supporto) | Costo elevato, latenza batch, innovazione dati/AI limitata, competenze in esaurimento |
| **B — Data mesh puro** | Dati decentralizzati nei domini con stack autonomi, solo federazione | ~€3,8M ma con duplicazioni e costi operativi crescenti | Ownership chiara ma troppa complessità e costo di piattaforme multiple per Ferrium |
| **C — Lakehouse Databricks + Delta Lake + Unity Catalog (scelta)** | Piattaforma dati unica su Azure EU, medallion bronze/silver/gold, data product per dominio, dbt/Power BI, streaming e batch | **€1,9M** (Databricks, storage, orchestrazione, supporto; A22 a zero) | Unisce scala, streaming e governance; costo variabile da presidiare; lock-in mitigato da Delta/Parquet/SQL/dbt |
| **D — Data warehouse cloud + ELT separato** | Warehouse SaaS (es. Snowflake/BigQuery) con nuovo ELT e streaming a parte | ~€3,2M | Buono per BI/SQL, meno integrato con ML/streaming e ingegneria dati; richiede più componenti |

*Stime illustrative a regime (run annuo della piattaforma dati e dei workload inclusi), coerenti con il run target APM: A21 €1,9M + A22 €0.*

## 4. Decisione

Si costruisce un **lakehouse su Azure Databricks** nella regione EU primaria, con **Delta Lake** e **Unity Catalog**, alimentato da eventi/CDC e batch, organizzato secondo il modello medallion e governato per **data product di dominio**:

1. **Ingestione:** Event Hubs/CDC (Debezium) per gli eventi di dominio e le tabelle del monolite durante la transizione; Auto Loader per batch e file; API per dati master (SAP S/4HANA Cloud, CRM, PeopleSuite, WMS, telemetria).
2. **Livelli:** **Bronze** (raw, append-only, schema enforced), **Silver** (conformato, deduplicato, PII gestita/redatta), **Gold** (data product di dominio, semantic model per BI/ML).
3. **Data product:** ogni dominio S1–S8 pubblica almeno un data product con contratto (schema, freschezza, qualità, owner, classificazione, retention) e SLO. Esempi: `shipment_events_360` (S7), `order_backlog_daily` (S2), `billing_reconciliation` (S8), `coldchain_compliance` (S7), `capacity_forecast` (C17/C20).
4. **Trasformazioni e consumo:** dbt per modellazione e test; Spark/Structured Streaming per streaming; Power BI come semantic layer per finance/operations; feature store/ML per forecast e anomaly detection.
5. **Governance:** Unity Catalog per ACL, lineage, audit e classificazione; mascheramento/tokenizzazione PII; ambienti separati; retention e cancellazione allineate a GDPR; accesso ai dati solo via piattaforma, mai ai DB operativi.
6. **FinOps dati:** cluster policy con tag obbligatori, job cluster effimeri, autoscaling, spot per job non critici, limiti di budget per team/dominio e revisione mensile del costo per data product (guardrail `FIN-001`).

### 4.1 Confini e non-obiettivi

- Il lakehouse **non** è il database transazionale dei servizi di dominio: i servizi S1–S8 mantengono i propri store operativi e pubblicano eventi/dati.
- Non si costruisce un monolite dati centralizzato: la piattaforma è condivisa, ma l'ownership dei data product è dei domini.
- A30 ForecastXL non è solo un problema di storage: il forecast viene migrato come data product + modello, con eval e ownership (C17/C20).

## 5. Conseguenze

### Positive

- **Run-rate data platform da €5,0M a €1,9M/anno** (A21 da €3,4M a €1,9M, A22 da €1,6M a €0) con un risparmio di **€3,1M/anno**; one-off A21 €2,6M + A22 €0,55M = **€3,15M**, payback ~12 mesi.
- **Time-to-data da 24 ore a <15 minuti** per gli eventi operativi; dati pronti per tracking, billing, cold-chain e forecast.
- Ownership chiara del dato, catalogo e lineage unificati, qualità testata in pipeline; audit e conformità semplificati.
- Base unica per BI, forecast, anomaly detection e AI (RAG su fonti approvate e feature per modelli).
- Uscita dalle competenze e dai costi dell'EDW/ETL legacy.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Costo variabile Databricks (DBU/compute) e rischio di sprawl di cluster/job | Medio/Alto | Cluster policy, job cluster, tag obbligatori, budget per dominio, anomalie di costo, revisione mensile; target costo/data product |
| Dipendenza dal vendor e dalle competenze Spark/Delta | Medio | Formati aperti Delta/Parquet, SQL/dbt portabili, formazione interna, test annuale di portabilità |
| Latenza/qualità dei dati in tempo reale dipendono da CDC e dalla qualità a monte | Medio/Alto | Contratti dati, test di qualità, monitoring lag CDC, reconciliation, data owner di dominio |
| Cambiamento organizzativo: i team di dominio devono possedere i propri dati | Alto | Data product owner nel team, enablement, data governance, KPI di adozione; sponsorship CTO/Head of Data |
| Sicurezza e privacy nel data lake (PII, dati clienti) | Alto | Unity Catalog ACL, mascheramento, classificazione, DLP, ambienti separati, DPIA e audit |
| Costo di migrazione dei data mart e doppio esercizio temporaneo | Medio | Migrazione per domini, riconciliazione, spegnimento a exit criterion, nessun dual-write transazionale |

## 6. Ritorno economico

| Voce (€M/anno) | As-is | Target | Delta |
|---|---:|---:|---:|
| A21 EDW Oracle | 3,40 | 1,90 | −1,50 |
| A22 ETLNight | 1,60 | 0,00 | −1,60 |
| **Totale perimetro EDW + ETL** | **5,00** | **1,90** | **−3,10** |

- **Risparmio run-rate:** **€3,1M/anno** (−62%), incluso nel run target di €31,03M e nel business case APM.
- **One-off:** A21 €2,6M + A22 €0,55M = **€3,15M** (all'interno del budget di programma €26,58M); payback semplice **~12,2 mesi**.
- **Beneficio adiacente:** A30 ForecastXL consolidato nel lakehouse/AI platform con risparmio di €0,35M/anno (one-off €0,3M), contabilizzato nell'azione di consolidamento del forecast.
- **Benefici non monetizzati:** riduzione errori di forecast (MAPE 18% → 11%), decisioni su dati near-real-time, base per use case AI, riduzione del rischio di compliance.

## 7. Guardrail e implementazione

| Guardrail | Implementazione | Evidenza |
|---|---|---|
| `DATA-001` | Classificazione, retention e residenza UE per ogni dataset | Catalogo Unity, tag, DPIA |
| `DATA-002` | Data product con owner, freschezza, quality check e contratto | Contratto dati, test dbt, dashboard freschezza |
| `SEC-003` | Dati confidential/restricted con cifratura, ACL e mascheramento PII; private endpoint | Audit Unity, report DLP |
| `FIN-001` / `FIN-002` | Tag e budget code su job cluster e risorse; budget per dominio | FinOps dashboard, Azure Policy |
| `API-002` | Nessun accesso diretto ai DB operativi dei domini | Review architetturale, richieste di accesso |

**Piano di adozione:**

- **Q1 2027:** workspace Databricks, Unity Catalog, bronze ingestion da Event Hubs/CDC per ordini e spedizioni; baseline FinOps e policy cluster; primi contratti dati.
- **Q2–Q3 2027:** silver/gold per tracking, capacità, billing; migrazione dei data mart critici (2 iniziali); forecast come data product + modello; dismissione dei job ETL non più necessari.
- **Q4 2027:** spegnimento di A22 ETLNight, migrazione completa del perimetro EDW selezionato; A21 in run ridotto/target; data product per cold-chain e compliance.
- **2028:** completamento migrazione con ERP S/4HANA, ottimizzazione costo/data product, dismissione definitiva dell'EDW legacy.

## 8. Trigger di rivalutazione

- Costo Databricks/piattaforma >120% del budget per due trimestri o costo per data product >€100k/anno.
- Freschezza o qualità sotto SLO per due settimane consecutive su data product Tier 0/1.
- Cambio di pricing/condizioni del vendor o nuove opzioni di mercato con vantaggio >20% sul TCO.
- Nuovi requisiti regolatori su residenza, retention o sovranità dei dati.
- Fallimento del test annuale di portabilità (Delta/Parquet/SQL/dbt) o difficoltà di uscita.
- Crescita dei domini o dei workload oltre le capacità di governance del modello attuale (necessità di revisione della piattaforma).

## 9. Collegamenti

- Architettura dati e AI → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md) §7
- FinOps e AI Governance → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- APM A21, A22, A30 → [`docs/02-apm-rationalization.csv`](../docs/02-apm-rationalization.csv)
- ADR AI token → [ADR-0004](0004-ai-token-guardrails.md)
- Policy tagging → [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml)
- Indice ADR → [`adr/README.md`](README.md)
