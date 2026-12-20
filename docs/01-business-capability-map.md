# 01 — Business Capability Map

**Fase TOGAF 10:** Architecture Vision (A) + Business Architecture (B) → input a Information Systems Architecture (C) e Opportunities & Solutions (E).  
**Azienda di riferimento:** Ferrium Logistics S.p.A. (fittizia) — logistica integrata: linehaul, contract logistics, ultimo miglio.

---

## 1. Contesto e metodo

La mappa descrive **cosa** Ferrium deve saper fare per eseguire la strategia, non **come** è organizzata oggi. Ogni capacità è stabile rispetto ai cambi organizzativi, è owned da un responsabile di business e viene valutata su:

- **Importanza strategica (1–5):** contributo alla proposta di valore, alla crescita e alla resilienza.
- **Maturità as-is (1–5):** efficacia ed efficienza operative, qualità dei dati, automazione, esperienza cliente/dipendente.
- **Maturità target 2028 (1–5):** livello necessario per sostenere il piano commerciale e operativo.
- **Copertura applicativa:** applicazioni che abilitano la capacità (ID di [`02-apm-rationalization.csv`](02-apm-rationalization.csv)).

**Scala di maturità:** 1 = manuale/frammentato · 2 = strumenti legacy con eccezioni · 3 = standardizzato · 4 = automatizzato, API-first, misurato · 5 = differenziante, predittivo, miglioramento continuo.

La mappa è organizzata in **4 domini** e **20 capacità di livello 1** (Livello 2 solo dove serve a chiarire lo scope). È il riferimento unico per APM, architettura target, roadmap e allocazione FinOps: ogni risorsa cloud e ogni costo applicativo è taggato con `capability_id` (`C01`–`C20`).

```mermaid
flowchart LR
  subgraph CL["Core Logistics"]
    C01["C01 Order Capture & Onboarding"]
    C02["C02 Dispatch & Route Optimization"]
    C03["C03 Linehaul, Fleet & Driver Ops"]
    C04["C04 Warehouse & Cross-Dock"]
    C05["C05 Last-Mile & Proof of Delivery"]
    C06["C06 Track & Trace & Visibility"]
    C07["C07 Telematics & Cold-Chain"]
    C08["C08 Returns & Exceptions"]
  end
  subgraph CC["Commercial & Customer"]
    C09["C09 Pricing, Quoting & Contracts"]
    C10["C10 Customer & Partner Self-Service"]
    C11["C11 Sales & Partner Network"]
    C12["C12 Billing, Settlement & Revenue Assurance"]
  end
  subgraph CS["Corporate Services"]
    C13["C13 Finance & Controlling"]
    C14["C14 Procurement & Vendor Management"]
    C15["C15 Workforce, Safety & Compliance"]
    C16["C16 Enterprise Risk, Cyber & Compliance"]
  end
  subgraph DT["Data & Technology"]
    C17["C17 Data, Analytics & Forecasting"]
    C18["C18 Integration & API Management"]
    C19["C19 IT Operations & Observability"]
    C20["C20 AI Decision Support & Automation"]
  end
  C01 --> C02 --> C03 --> C04 --> C05 --> C06
  C06 --> C12
  C05 --> C08 --> C12
  C09 --> C01
  C10 --> C06
  C11 --> C09
  C12 --> C13
  C17 --> C20
  C18 -.-> CL
  C18 -.-> CC
  C19 -.-> DT
```

*Figura 1 — Mappa di livello 1. Le frecce rappresentano le dipendenze di valore principali, non flussi di processo esaustivi. Sorgente Mermaid inclusa in questo documento e renderizzata su GitHub/portale.*

---

## 2. Mappa delle 20 capacità

| ID | Dominio | Capacità (L1) | Cosa comprende (L2 sintetico) | Imp. strategica | Maturità as-is | Target 2028 | Gap | Applicazioni abilitanti |
|---|---|---|---|---:|---:|---:|---:|---|
| C01 | Core Logistics | **Order Capture & Customer Onboarding** | acquisizione ordini multicanale, validazione, onboarding cliente, master data | 5 | 2 | 4 | −2 | **A01**, A13 |
| C02 | Core Logistics | **Dispatch Planning & Route Optimization** | pianificazione carichi, ottimizzazione rotte, assegnazione vettori, what-if | 5 | 2 | 4 | −2 | **A01**, A02 |
| C03 | Core Logistics | **Linehaul, Fleet & Driver Operations** | esecuzione linehaul, gestione flotta, turni, coaching driver, app mobile | 5 | 3 | 4 | −1 | **A01**, A04, A08 |
| C04 | Core Logistics | **Warehouse & Cross-Dock Execution** | inbound, stoccaggio, picking, cross-dock, inventory, slotting | 4 | 3 | 4 | −1 | **A03** |
| C05 | Core Logistics | **Last-Mile Delivery & Proof of Delivery** | routing ultimo miglio, consegna, POD, gestione tentativi, esperienza destinatario | 5 | 3 | 4 | −1 | **A04**, A06 |
| C06 | Core Logistics | **Track & Trace & Visibility** | eventi di spedizione near-real-time, ETA predittivo, eccezioni, visibilità cliente | 4 | 2 | 4 | −2 | **A01**, A05, A08 |
| C07 | Core Logistics | **Telematics & Cold-Chain Monitoring** | telemetria veicoli, temperatura catena del freddo, alerting, conformità pharma | 4 | 2 | 4 | −2 | **A07**, A08 |
| C08 | Core Logistics | **Returns & Exception Management** | resi, reclami, gestione anomalie, autorizzazioni, ciclo di recupero | 3 | 2 | 3 | −1 | **A01**, A09 |
| C09 | Commercial & Customer | **Pricing, Quoting & Contract Management** | listini, regole di prezzo, quotazioni, contratti, sconti, marginalità | 4 | 2 | 4 | −2 | **A10** |
| C10 | Commercial & Customer | **Customer & Partner Self-Service** | portale cliente, portale partner/vettore, richieste self-service, visibilità documenti | 4 | 2 | 4 | −2 | A05, A12 |
| C11 | Commercial & Customer | **Sales & Partner Network Management** | pipeline, account, contratti commerciali, rete vettori partner, performance | 3 | 3 | 4 | −1 | **A11**, A12 |
| C12 | Commercial & Customer | **Billing, Settlement & Revenue Assurance** | tariffazione, fatturazione, e-invoicing, settlement vettori, riconciliazione, crediti | 5 | 2 | 4 | −2 | **A01**, A14, A15 |
| C13 | Corporate Services | **Finance & Controlling** | contabilità, chiusura, controlling, tesoreria, pianificazione finanziaria | 4 | 3 | 4 | −1 | **A16** |
| C14 | Corporate Services | **Procurement & Vendor Management** | sourcing, ordini d'acquisto, contratti fornitori, spese, vendor risk | 3 | 3 | 4 | −1 | A16, A17 |
| C15 | Corporate Services | **Workforce, Safety & Compliance** | HR core, pianificazione turni, formazione, sicurezza sul lavoro, infortuni, compliance HR | 4 | 3 | 4 | −1 | **A18**, A19 |
| C16 | Corporate Services | **Enterprise Risk, Cyber & Compliance** | risk register, controlli, audit, NIS2/GDPR evidence, continuità, terze parti | 5 | 3 | 4 | −1 | **A20** |
| C17 | Data & Technology | **Data, Analytics & Forecasting** | data platform, data product, BI, domanda, capacità, costi, qualità dati | 4 | 2 | 4 | −2 | **A21**, A22, A30 |
| C18 | Data & Technology | **Integration & API Management** | API gateway, event backbone, EDI/B2B, API catalog, lifecycle e contratti | 5 | 2 | 4 | −2 | **A23**, A24, A28 |
| C19 | Data & Technology | **IT Operations & Observability** | monitoraggio, SLO, incident/problem/change, service catalog, capacity | 4 | 3 | 4 | −1 | A25, A26, A27 |
| C20 | Data & Technology | **AI Decision Support & Automation** | AI use case, automazione documentale, previsioni, assistenti, guardrail e valutazione | 4 | 1 | 3 | −2 | A29, A30 |

**Legenda:** grassetto = applicazione primaria/orchestratore della capacità; applicazioni in corsivo assente = nessuna. I gap sono calcolati come `Target 2028 − Maturità as-is`.

### 2.1 Lettura strategica

- **Differenziare (gap 2, importanza ≥4):** C01, C02, C06, C07, C09, C10, C12, C17, C18, C20. Sono le capacità su cui costruire vantaggio: orchestrazione, visibilità, esperienza, dati e AI. Qui si concentra il **build composable** e l'estrazione dal monolite.
- **Industrializzare (gap 1):** C03, C04, C05, C11, C13, C14, C15, C16, C19. Si migliorano con upgrade controllati, SaaS e automazione; non richiedono riscritture.
- **Eccellenza obbligatoria:** C12, C16, C18. Un errore in fatturazione/settlement, compliance o integrazione ha impatto diretto su ricavi, audit e continuità operativa.
- **Capacità abilitante trasversale:** C18 (Integration & API) è il prerequisito di ogni altra modernizzazione. Per questo il primo investimento di piattaforma è l'API & Event Platform, non un nuovo applicativo.

---

## 3. Value stream e catena del valore

Ferrium opera tre business unit: **Network & Linehaul**, **Contract Logistics** e **Last Mile**. Le capacità si combinano in sei value stream end-to-end:

| Value stream | Cliente / beneficiario | Capacità coinvolte | KPI di stream (baseline → target 2028) | Sistemi critici oggi |
|---|---|---|---|---|
| **Order-to-Cash** | Cliente B2B | C01, C09, C02, C06, C12, C13, C10 | Order-to-invoice 4,5 gg → 1 g; error rate ordini 3,8% → <0,5%; DSO 54 → 42 gg | A01, A10, A14, A13 |
| **Plan-to-Deliver** | Cliente, destinatario, operations | C02, C03, C04, C05, C07, C06, C19 | Empty km 8% → 4,5%; first-time delivery 96,2% → 98,5%; cold-chain alert MTTA 18 min → <2 min | A01, A02, A03, A04, A07 |
| **Returns-to-Credit** | Cliente, finance | C08, C06, C10, C12 | Ciclo reso 5,5 gg → 2 gg; note di credito automatiche 35% → 85% | A09, A01, A14 |
| **Source-to-Pay** | Procurement, finance | C14, C13, C16 | Ciclo acquisto 12 gg → 6 gg; spesa sotto contratto 68% → 90% | A17, A16 |
| **Hire-to-Retire & Safety** | People, operations | C15, C16, C19 | Incident reporting < 15 min; formazione obbligatoria 94% → 99% | A18, A19 |
| **Data-to-Decision** | CTO, CFO, operations | C17, C20, C18, C16 | Forecast MAPE 18% → 11%; time-to-data 24h → <15 min; decisioni spiegabili al 100% | A21, A22, A30, A29 |

```mermaid
flowchart LR
  subgraph Cliente
    B2B["Cliente B2B"]
    DEST["Destinatario"]
  end
  subgraph Ferrium["Ferrium — value stream Plan-to-Deliver / Order-to-Cash"]
    ONB["Onboarding & Ordini<br/>C01"]
    PLAN["Pianificazione & Routing<br/>C02"]
    EXEC["Linehaul, Hub & Ultimo miglio<br/>C03 C04 C05"]
    VIS["Visibilità & Eccezioni<br/>C06 C07 C08"]
    BILL["Fatturazione & Settlement<br/>C12"]
    DATA["Dati, Forecast & AI<br/>C17 C20"]
  end
  subgraph Abilitanti["Piattaforma abilitante"]
    API["API & Event Platform<br/>C18"]
    SEC["Rischio, Cyber & Compliance<br/>C16"]
    OPS["IT Operations & Observability<br/>C19"]
  end
  B2B --> ONB --> PLAN --> EXEC --> VIS --> BILL --> B2B
  EXEC --> DEST
  VIS --> DEST
  DATA -.-> PLAN
  DATA -.-> VIS
  API -.-> Ferrium
  SEC -.-> Ferrium
  OPS -.-> Ferrium
```

*Figura 2 — Value stream operativo e capacità abilitanti. La piattaforma API/eventi e i controlli di rischio sono trasversali a tutti gli stream.*

---

## 4. Business Capability → Application mapping

La matrice seguente collega ogni capacità alle applicazioni censite in APM. La mappatura è **molti-a-molti**: il monolite `A01 FREIGHT-ONE` copre sei capacità e questo spiega sia il suo valore sia il rischio di concentrazione.

| ID | Capacità | Primaria | Applicazioni di supporto | Criticità di copertura |
|---|---|---|---|---|
| C01 | Order Capture & Customer Onboarding | A01 | A13 | Doppio canale (monolite + OrderDesk EOL), onboarding manuale |
| C02 | Dispatch Planning & Route Optimization | A01 | A02 | Route engine custom su Java EOL; nessuna API pubblica |
| C03 | Linehaul, Fleet & Driver Operations | A01 | A04, A08 | Driver app instabile; telemetria in silo SaaS |
| C04 | Warehouse & Cross-Dock Execution | A03 | — | WMS solido ma on-prem, integrazioni batch |
| C05 | Last-Mile Delivery & Proof of Delivery | A04 | A06 | POD duplicato tra DriverMate e ParcelScan |
| C06 | Track & Trace & Visibility | A01 | A05, A08 | Tracking frammentato, eventi non standardizzati |
| C07 | Telematics & Cold-Chain Monitoring | A07 | A08 | IoT e telemetria separati; alert manuali |
| C08 | Returns & Exception Management | A01 | A09 | App dedicata a basso valore e rischio EOL |
| C09 | Pricing, Quoting & Contract Management | A10 | — | Regole di prezzo nel codice; quotazioni lente |
| C10 | Customer & Partner Self-Service | A05/A12 | — | Due portali legacy sovrapposti, bassa adozione |
| C11 | Sales & Partner Network Management | A11 | A12 | CRM sano; integrazione con portale partner da rifare |
| C12 | Billing, Settlement & Revenue Assurance | A14 | A01, A15 | Batch COBOL fragili, e-invoicing separato |
| C13 | Finance & Controlling | A16 | — | ERP fortemente personalizzato; chiusura 9 gg |
| C14 | Procurement & Vendor Management | A17 | A16 | Buona copertura SaaS; integrazione con ERP da esporre via API |
| C15 | Workforce, Safety & Compliance | A18 | A19 | Duplicazione EHS tra SafeWork e PeopleSuite |
| C16 | Enterprise Risk, Cyber & Compliance | A20 | — | Evidenze NIS2 e risk register in silo |
| C17 | Data, Analytics & Forecasting | A21 | A22, A30 | EDW + ETL + Excel; latenza 24h e forecast non presidiato |
| C18 | Integration & API Management | A24 | A23, A28 | ESB centrale EOL, EDI punto-punto, gateway OSS sotto dimensionato |
| C19 | IT Operations & Observability | A25 | A26, A27 | Monitoraggio duplicato; nessuna vista costo/servizio |
| C20 | AI Decision Support & Automation | A29 | A30 | Piloti ombra non governati; nessun inventario AI |

### 4.1 Concentrazione e sovrapposizioni

- **Concentrazione sul monolite:** `A01` è l'unica applicazione primaria per C02, C03, C06 e C08, e concorre a C01, C12. Vale **€9,8M/anno** (19,3% del run applicativo). È il primo target di priorità APM (score 91,7/100).
- **Sovrapposizioni da consolidare:** due portali (A05/A12), due sistemi di monitoraggio (A25/A26), due strumenti EHS (A18/A19), due pipeline AI (A29/A30), due gateway di integrazione (A23/A24/A28). Sono i candidati naturali a **Consolidate**.
- **Applicazioni senza capacità unica:** A06 ParcelScan è un componente dispositivo di C05, A27 ITSM è un abilitatore di C19. Vengono mantenuti e integrati via API, non duplicati.
- **Capacità senza applicazioni dedicate:** C18 e C20 oggi sono "piattaforme" o piloti, non prodotti con ownership chiara. La roadmap assegna un **product owner** e un **team di piattaforma** a entrambe.

---

## 5. Priorità di investimento e outcome attesi

| Priorità | Capacità | Iniziativa architetturale | Outcome misurabile 2028 | Wave |
|---|---|---|---|---|
| P0 | C18 Integration & API | API & Event Platform (Kong + Event Hubs), ritiro ESB | 100% nuove integrazioni via API/eventi; lead time integrazione <1 g; €1,6M run-rate netto | Q1–Q4 2027 |
| P0 | C12 Billing & Revenue | Billing & Settlement service, e-invoicing API | DSO 54 → 42 gg; correzioni fattura 4,5% → <1% | Q1–Q4 2027 |
| P0 | C01/C02 Order & Dispatch | Estrazione Order Intake e Dispatch facade, sostituzione OrderDesk e RouteMaster | error rate ordini <0,5%; empty km 4,5% | Q1–Q3 2027 |
| P1 | C06/C10 Visibility & Portal | Customer & Partner Portal, Track & Trace API | self-service 25% → 65%; chiamate WISMO −40% | Q2–Q4 2027 |
| P1 | C17 Data & C20 AI | Lakehouse, data product, AI Gateway | time-to-data <15 min; forecast MAPE 11%; 100% use case AI registrati | Q1–Q4 2027 |
| P1 | C07 Cold-Chain | Azure IoT + eventi, regole come servizio | alert MTTA <2 min; perdite cold-chain −30% | Q1–Q4 2027 |
| P2 | C13/C14 ERP & Procurement | Decision gate S/4HANA Cloud, clean core, API facade | chiusura 9 → 5 gg; 90% spesa sotto contratto | Q1 2027 decisione · 2028 migrazione |
| P2 | C16 Risk & Compliance | Evidenze NIS2 automatizzate, AI risk register | 100% controlli critici con evidenza automatica | Q2–Q4 2027 |

---

## 6. Come la mappa viene mantenuta

- **Owner:** ogni capacità ha un **Capability Owner** di business; ogni applicazione un **Application Owner** IT. La mappa è revisionata trimestralmente in sede di **Architecture Review Board** (vedi [`06-architecture-review-governance.md`](06-architecture-review-governance.md)).
- **Fonte unica:** i codici `C01`–`C20` sono la chiave di join tra APM, costi cloud/AI (FinOps), rischi e roadmap. Un cambiamento di perimetro si riflette in tutti gli artefatti.
- **Trigger di aggiornamento:** nuova capacità strategica, M&A, cambio di modello operativo, nuovo regolamento (es. estensione EU AI Act/NIS2), superamento soglia di spesa o incidente Tier 0.
- **Misura:** la maturità viene rivalutata con evidenze (KPI operativi, audit, test di resilienza), non con autovalutazioni.

## 7. Collegamenti

- Modello APM e decisioni Q1 → [`02-apm-model.md`](02-apm-model.md), [`02-apm-rationalization.csv`](02-apm-rationalization.csv)
- Architettura target e mapping servizi → [`03-target-architecture.md`](03-target-architecture.md)
- Roadmap e investimenti → [`05-roadmap-phases.md`](05-roadmap-phases.md)
- Allineamento TOGAF 10 → [`07-togaf10-adm-mapping.md`](07-togaf10-adm-mapping.md)
