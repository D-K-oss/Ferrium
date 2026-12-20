# ADR-0006 — Strangler Fig e core composable: 8 servizi di dominio attorno a FREIGHT-ONE

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO, CIO, Head of Architecture, Head of Operations, Head of Last Mile, CFO (delegato) |
| **Capacità impattate** | C01, C02, C03, C04, C05, C06, C07, C08, C09, C10, C11, C12, C13, C14, C15, C18, C20 |
| **Applicazioni / servizi** | A01 FREIGHT-ONE, A02, A03, A04, A05, A07, A09, A13, A14, A23, S1–S8 |
| **ADR collegati** | [ADR-0002](0002-api-gateway-and-event-standard.md), [ADR-0003](0003-cloud-provider-eu-landing-zone.md), [ADR-0005](0005-lakehouse-data-products.md), [ADR-0007](0007-finops-showback-chargeback.md) |

---

## 1. Contesto

`A01 FREIGHT-ONE TMS Core` è il cuore operativo di Ferrium:

- **€9,8M/anno** di run (19,3% del run applicativo APM), di cui gran parte in licenze, supporto e hardware;
- **1,1M di righe di codice** .NET/PowerBuilder, database Oracle, **42 integrazioni** point-to-point, moduli aggiunti in 15 anni;
- copre **6 capacità** (C01, C02, C03, C06, C08, C12) e concentra il rischio operativo: un incidente sul monolite blocca ordini, dispatch, tracking e billing;
- il rilascio è lento (in media 2 deploy/mese sui moduli core), con code freeze lunghi e conoscenza concentrata su pochi esperti;
- sono stati identificati 6 domini di business e 8 servizi target (S1–S8) attorno ai quali costruire l'architettura composable.

Le opzioni estreme sono entrambe rischiose: un **big-bang rewrite** di 2–3 anni bloccherebbe l'innovazione e concentrerebbe il rischio; mantenere il monolite rinvierebbe il problema di costo, agilità e obsolescenza, lasciando Ferrium esposta a EOL e lock-in.

## 2. Driver della decisione

1. **Nessuna interruzione del servizio:** ordini, dispatch, tracking e billing devono continuare a funzionare, soprattutto in peak season.
2. **Benefici progressivi:** ogni wave deve liberare valore (run-rate, capacità, velocità) e non solo "codice".
3. **Riduzione del rischio:** estrarre domini in modo incrementale, con rollback e confronto continuo con il legacy.
4. **Ownership chiara:** ogni dominio possiede i propri dati, API, SLO e costo.
5. **Costi di esecuzione inferiori al rewrite:** one-off complessivo di programma €26,58M contro un rewrite stimato ~€38M.
6. **Decommissioning:** il monolite deve essere spento a fine 2028, non restare come "shadow system".

## 3. Opzioni valutate

| Opzione | Descrizione | Stima costo / durata | Valutazione |
|---|---|---:|---|
| **A — Big-bang rewrite** | Nuova piattaforma completa, cutover unico | ~€38M, 24–30 mesi, rischio molto alto | Rischio blocco business, requisiti che cambiano, benefici tardivi, fallimento frequente |
| **B — Keep & surround** | Mantenere FREIGHT-ONE, aggiungere SaaS/API solo all'esterno | ~€4–6M/anno di run residuo + integrazioni | Non risolve costo, obsolescenza, lock-in e lentezza; complessità crescente |
| **C — Strangler Fig + core composable (scelta)** | Estrarre domini S1–S8 dietro API/eventi, con strangler proxy, ACL, CDC/outbox; spegnere A01 a Q4 2028 | **€6,8M one-off A01**, benefici da Q2 2027, decommissioning Q4 2028 | Rischio distribuito, benefici earl, team di dominio autonomi; richiede disciplina su dati, CDC e testing |
| **D — Lift & shift** | Spostare FREIGHT-ONE su cloud/container senza rifattorizzare | ~€8–10M one-off, run simile | Riduce capex data center ma non risolve accoppiamento, EOL, lentezza né costo applicativo |

*La stima del rewrite è illustrativa e basata su benchmark di complessità (1,1M LOC, 42 integrazioni, 6 capability): non è un preventivo vincolante.*

## 4. Decisione

Si adotta il pattern **Strangler Fig** per estrarre progressivamente il core in **8 servizi di dominio** (S1 Customer & Partner, S2 Order & Returns, S3 Pricing & Quote, S4 Dispatch & Routing, S5 Linehaul & Fleet, S6 Last Mile & POD, S7 Visibility & Events, S8 Billing & Settlement), con i seguenti vincoli architetturali:

1. **Un solo owner per dato:** durante la transizione il monolite resta owner dei domini non ancora estratti; il nuovo servizio legge via **API facade/ACL** o **CDC Debezium** e scrive solo quando il dominio è migrato. **Nessun dual-write**.
2. **Strangler proxy davanti ad A01:** Kong/strangler proxy instrada per URI/capability; percentuale di traffico ai nuovi servizi cresce con canary (5% → 25% → 100%) per segmenti di clienti/regioni.
3. **Eventi e outbox:** i nuovi servizi pubblicano eventi di dominio su Event Hubs (schema registry, CloudEvents); il transactional outbox garantisce coerenza tra transazione e pubblicazione. CDC dal DB Oracle del monolite alimenta eventi e lakehouse in read-only.
4. **Anti-Corruption Layer:** adapter sottili che traducono SOAP/flat file/tabelle Oracle nei contratti target; nessuna logica di business nell'ACL.
5. **Data ownership:** ogni S1–S8 possiede schema, API/eventi, SLO e data product; i dati storici vengono migrati per dominio con riconciliazione.
6. **Freeze funzionale del monolite:** dopo Q1 2027 nessun nuovo modulo o funzionalità su A01 (guardrail `LEG-001`), solo fix critici, sicurezza e migrazione. Le richieste evolutive passano dai servizi target o da ADR approvati.
7. **Exit criteria per wave:** nessuna wave chiude senza decommissioning o spegnimento di applicazioni legacy, riduzione del run-rate verificata da FinOps, SLO Tier 0 rispettati e riconciliazione.
8. **Peak season:** nessuna migrazione di dati o cambio di schema tra il 15 novembre e il 5 gennaio; capacity test a 2× il picco e piano di rollback testato.

### 4.1 Wave e decommissioning

| Wave | Ambito | Servizi/applicazioni legacy impattati | Exit criteria |
|---|---|---|---|
| **Wave 0 (Q1 2027)** | Fondamenta: gateway, eventi, identità, osservabilità, FinOps, AI Gateway, strangler proxy, CDC | Quick win A09, A15, A26, A29; freeze nuovi moduli A01; avvio A24 | Gateway/AI Gateway in produzione; 4 quick win chiusi; run-rate exit €1,62M |
| **Wave 1 (Apr–Dic 2027)** | S1, S2, S3, S4, S6, S7, S8; portali, Driver App, EDI; lakehouse base | A05, A12, A13, A19, A22, A30 spenti; A02, A10, A14, A04, A07, A23, A28, A24, A21, A03 | ≥70% ordini/billing su API native; billing e dispatch in parallel run con scostamento <0,1%; run-rate exit €14,22M |
| **Wave 2 (2028)** | S5 Linehaul & Fleet, cold-chain, ERP S/4HANA, WMS API, migrazione moduli residui, decommissioning A01 | A01 spento Q4 2028; A16 S/4HANA Cloud | 100% traffico su servizi target; A01 spento; DR test Tier 0 superato; benefit audit conferma €19,82M run-rate |

## 5. Conseguenze

### Positive

- **Risparmio run-rate A01:** da **€9,8M a €5,2M/anno** (−€4,6M/anno, −47%), con un one-off di €6,8M e payback semplice ~18 mesi. Include riduzione di licenze, hardware, supporto e AMS; la quota residua copre i servizi di dominio e l'integrazione.
- **Evita il rewrite**: nessun blocco di 2–3 anni, benefici progressivi dal Q2 2027, rischio distribuito su wave.
- **Decommissioning reale:** a fine 2028 A01 è spento; niente "shadow monolite" che continua a costare.
- **Autonomia dei team:** domini con API/eventi, SLO e costo propri; deployment frequency da 2/mese a ≥20/mese; lead time integrazione <1 giorno.
- **Migliore resilienza:** guasti isolati per dominio, dipendenze esplicite, possibilità di degradare servizi non critici.
- **Abilita lakehouse e AI:** eventi di dominio e CDC alimentano data product e use case AI con dati governati.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Complessità temporanea (monolite + nuovi servizi + CDC/proxy) | Alto | Architettura di transizione esplicita, ACL sottile, strangler proxy, runbook, Platform team dedicato |
| Rischio di regressioni su billing/dispatch | Alto | Parallel run obbligatorio, riconciliazione <0,1%, canary, feature flag, rollback testato |
| Disciplina outbox/CDC e idempotenza | Medio/Alto | Pattern standard, schema registry, contract test, monitoring lag CDC/DLQ, code review |
| Conoscenza del monolite concentrata su pochi esperti | Alto | Code mining, pair programming, retention di 2 esperti fino al decommissioning, documentazione viva |
| Coordinamento di 8 team di dominio | Medio | Product owner per dominio, ARB leggera, roadmap a wave, dipendenze e gate chiari |
| Scope creep / richieste di nuove funzionalità sul legacy | Alto | Guardrail `LEG-001`, freeze funzionale, backlog APM congelato, Architecture Review |
| Costo del doppio esercizio durante la transizione | Medio | Incluso nel one-off; spegnimenti a exit criterion; benefit tracking mensile |

## 6. Ritorno economico

| Voce | Valore | Note |
|---|---:|---|
| Run as-is A01 | €9,8M/anno | Licenze, hardware, supporto, AMS |
| Run target A01 | €5,2M/anno | Servizi di dominio, integrazione, quota residua |
| **Risparmio run-rate A01** | **€4,6M/anno** | −47%; incluso nel run target APM di €31,03M |
| One-off A01 | €6,8M | Gate, API facade, CDC, strangler, migrazioni, decommissioning |
| Payback semplice A01 | **~18 mesi** | 6,8 / 4,6 |
| One-off programma completo | €26,58M | Include piattaforma, applicazioni, dati, migrazioni |
| Rewrite big-bang evitato (stima) | ~€38M | Minore one-off, rischio e tempo; benefici anticipati di ~9 mesi |
| Valore dei benefici anticipati vs rewrite | ~€3,0M PV | Stima illustrativa: ~9 mesi su €4,6M/anno scontati all'8% |

- **Benefici non monetizzati:** disponibilità dei servizi Tier 0 ≥99,95%, minore downtime, maggiore velocità di cambiamento, minore dipendenza da competenze rare, migliore esperienza cliente e dipendente.
- **Coerenza col business case:** il risparmio di A01 (€4,6M) è la voce principale del programma; il totale run-rate a regime resta €19,82M/anno.

## 7. Guardrail e implementazione

| Guardrail | Regola | Verifica |
|---|---|---|
| `LEG-001` | Nessun nuovo modulo su A01; solo fix/migrazione | CI + change management |
| `API-001` / `API-002` / `API-003` | Contratti versionati, no accesso diretto ai DB, owner/SLO | CI + catalogo API |
| `RES-001` / `RES-002` | Tier 0 con SLO, RTO/RPO, fallback e circuit breaker | Dashboard SLO, DR test, game day |
| `REV-001` | Decisioni trasversali con ADR | ArchiMate/registro ADR |
| `FIN-001` | Tag FinOps su ogni servizio e risorsa | FinOps showback/chargeback |

**Piano operativo:**

- **Gen–Mar 2027:** strangler proxy, CDC ordini/spedizioni, ACL, contratti S1–S4, baseline metriche e rollback; quick win.
- **Apr–Dic 2027:** estrazione S1, S2, S3, S4, S6, S7, S8; portali e Driver App; parallel run billing/pricing/dispatch; spegnimento delle applicazioni consolidate; migrazione moduli A01 per capability.
- **2028:** S5, cold-chain, WMS API, ERP S/4HANA + API facade; migrazione moduli residui; test DR; decommissioning A01 in Q4 2028 con archiviazione e retention.
- **Gate 4 (fine 2028):** verifica che nessun modulo o dato attivo risieda più su A01 e che il run-rate sia €19,82M.

## 8. Trigger di rivalutazione

- Avanzamento di estrazione <70% delle capability pianificate entro Q2 2028 o slittamento >6 settimane su due milestone consecutive.
- Incidente SEV-1/2 su ordini, dispatch o billing causato dalla transizione, o scostamento di riconciliazione >0,1%.
- Lag CDC >5 minuti o perdita di eventi oltre la soglia tollerata in due occasioni.
- Costi one-off >110% del budget di A01 o necessità di rewrite di un modulo oltre il perimetro.
- Cambio sostanziale del vendor ERP/WMS o fusione/acquisizione che modifica i confini di dominio.
- Benefici attesi non confermati da FinOps a fine 2027 (run-rate exit <€12M).

## 9. Collegamenti

- Architettura target, servizi e transizione → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md)
- APM A01 e decisioni Q1 → [`docs/02-apm-model.md`](../docs/02-apm-model.md), [`docs/02-apm-rationalization.csv`](../docs/02-apm-rationalization.csv)
- Roadmap e gate → [`docs/05-roadmap-phases.md`](../docs/05-roadmap-phases.md)
- Diagramma di migrazione → [`diagrams/migration-sequence.mmd`](../diagrams/migration-sequence.mmd)
- Indice ADR → [`adr/README.md`](README.md)
