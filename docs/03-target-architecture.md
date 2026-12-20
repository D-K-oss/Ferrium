# 03 — Architettura target API-first e composable

**Fasi TOGAF 10:** Information Systems Architectures (C) + Technology Architecture (D) + Transition Architectures (E/F).  
**Notazione:** C4 Model (Context + Container) per la comunicazione decisionale; ArchiMate 3.2 per la tracciabilità formale tra strategia, business, applicazioni e tecnologia.  
**Artefatti collegati:** [`c4-context.mmd`](../diagrams/c4-context.mmd) · [`c4-containers.mmd`](../diagrams/c4-containers.mmd) · [`archimate-model.archimate`](../diagrams/archimate-model.archimate) · [`archimate-model.png`](../diagrams/archimate-model.png) · [`migration-sequence.mmd`](../diagrams/migration-sequence.mmd)

---

## 1. Obiettivi e principi architetturali

L'architettura target sostituisce il monolite `FREIGHT-ONE` con un **ecosistema modulare di servizi di dominio**, esposti tramite API e eventi, circondato da piattaforme condivise per integrazione, dati, AI e operations.

| # | Principio | Implicazione verificabile | Guardrail |
|---|---|---|---|
| P1 | **API-first by default** | Ogni capacità esposta fuori dal dominio ha contratto OpenAPI 3.1 o AsyncAPI 3.0 versionato nel catalogo | `API-001`, `API-002` in [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego) |
| P2 | **Composable, non distribuito per moda** | 8 servizi di dominio con dati posseduti; nessuna orchestrazione di business nell'API gateway; coreografie via eventi + saga solo dove necessario | Architecture Review Tier 2 per nuovi domini |
| P3 | **Strangler, non big-bang** | Il monolite resta l'unico sistema di record finché il dominio non è estratto e riconciliato; nessun dual-write | [`adr/0006-strangler-composable-core.md`](../adr/0006-strangler-composable-core.md) |
| P4 | **Dati come prodotto** | Ogni dominio pubblica eventi e data product con contratto, owner, qualità e classificazione | `DATA-001`, `DATA-002` |
| P5 | **Zero-trust e EU-first** | OIDC/OAuth 2.1, workload identity, private endpoint, cifratura, residenza UE, log immutabili | `SEC-001`…`SEC-003` |
| P6 | **FinOps e AI Governance by design** | Tag obbligatori, budget token, model routing, DLP e kill switch prima del go-live | `FIN-001`, `AI-001`…`AI-003` |
| P7 | **Resilienza proporzionata al rischio** | Tier 0/1/2 con SLO, RTO/RPO, DR test e graceful degradation | `RES-001`, `RES-002` |
| P8 | **Piattaforme commodity, differenziazione interna** | SaaS per identità, CRM, HCM, procurement, observability; build per orchestrazione logistica, dati e AI | [`adr/0001-buy-vs-build-customer-identity.md`](../adr/0001-buy-vs-build-customer-identity.md) |

### 1.1 Cosa cambia rispetto all'as-is

| Dimensione | As-is 2026 | Target 2028 |
|---|---|---|
| Core transazionale | Monolite `FREIGHT-ONE` (.NET + Oracle, 1,1M LOC, 42 integrazioni) | 8 servizi di dominio su AKS, ciascuno con API/eventi e dati proprietari |
| Integrazione | ESB IBM IIB EOL + 36 flussi point-to-point, batch notturni | Kong Gateway + Azure Event Hubs (Kafka API) + managed EDI; 100% nuovi flussi via API/eventi |
| Canali | TrackWeb PHP EOL, PartnerWeb, OrderDesk PowerBuilder, DriverMate Xamarin | Customer & Partner Portal, Driver App React Native, Operations Console, API aperti |
| Dati | EDW Oracle + SSIS, latenza 24h, Excel critici | Lakehouse Databricks/Delta, CDC near-real-time, data product, semantic layer |
| AI | Pilota ombra DocsAI senza DPA, ForecastXL su Excel | AI Gateway centrale, model routing, DLP, token ledger, eval e kill switch |
| Identità | Account locali frammentati | Entra ID workforce + Entra External ID per clienti/partner; OIDC, MFA/passkeys, SCIM |
| Operations | Monitoraggio duplicato, niente vista costo/servizio | OpenTelemetry, SLO/error budget, FinOps showback/chargeback per capability |
| Fornitori | Lock-in su ESB, batch COBOL, PowerBuilder | Standard aperti (OIDC, OpenAPI, AsyncAPI, Kafka API, Delta Lake) e clausole exit |

---

## 2. C4 Level 1 — System Context

```mermaid
C4Context
  title System Context - Ferrium Composable Logistics Platform (Target 2028)

  Person(customer, "Cliente B2B", "Azienda cliente: ordini, tracking, documenti, fatture")
  Person(driver, "Driver ultimo miglio", "Consegna, POD, anomalie")
  Person(partner, "Vettore partner", "Capacita, viaggi, documenti, settlement")
  Person(ops, "Operations e Customer Service", "Pianificazione, eccezioni, assistenza")
  Person(finance, "Finance e Controlling", "Fatturazione, incassi, controlling")

  System(platform, "Ferrium Composable Logistics Platform", "Core API-first: ordini, dispatch, visibilita, POD, billing, dati e AI governati")
  System_Ext(legacy, "FREIGHT-ONE (legacy)", "Monolite TMS in erosione via Strangler Fig fino a Q4 2028")
  System_Ext(route, "Route Optimization SaaS", "Motore di routing e ottimizzazione vincoli")
  System_Ext(wms, "WarehousePro WMS", "Esecuzione magazzino e cross-dock esposta via API")
  System_Ext(erp, "SAP S/4HANA Cloud", "ERP finance, procurement, master data finance")
  System_Ext(crm, "CRM Cloud", "Sales, account, pipeline")
  System_Ext(telemetry, "Telematics e IoT providers", "FleetTel, sensori temperatura e porte")
  System_Ext(customer_idp, "Entra External ID (CIAM)", "Identita clienti e partner")
  System_Ext(workforce_idp, "Microsoft Entra ID", "Identita workforce, MFA, accessi privilegiati")
  System_Ext(regulators, "SDI, Dogana, Autorita NIS2", "e-invoicing, dichiarazioni, incident reporting")
  System_Ext(obs, "ObservaCloud e Azure Monitor", "Telemetria, log, SLO e alerting")
  System_Ext(edi, "Managed EDI/B2B Gateway", "AS2, EDIFACT, onboarding partner")
  System_Ext(ai_providers, "Azure OpenAI EU e modelli EU", "Modelli linguistici e di embedding dietro AI Gateway")

  Rel(customer, platform, "Crea ordini, traccia, scarica documenti", "HTTPS / API / Portale")
  Rel(partner, platform, "Scambia capacita, tracking, documenti", "API / EDI / Portale")
  Rel(driver, platform, "Riceve consegne, invia POD", "App mobile / API")
  Rel(ops, platform, "Gestisce eccezioni e pianificazione", "Console / API")
  Rel(finance, platform, "Fatturazione, riconciliazione, controlling", "Console / API")
  Rel(platform, legacy, "Legge e scrive durante la transizione via facade e CDC", "API / CDC")
  Rel(platform, route, "Richiede ottimizzazione rotte", "HTTPS / API")
  Rel(platform, wms, "Sincronizza ordini e movimenti", "API / eventi")
  Rel(platform, erp, "Scambia fatture, ordini, anagrafiche", "API / eventi")
  Rel(platform, crm, "Sincronizza clienti e attivita commerciali", "API / eventi")
  Rel(platform, telemetry, "Riceve posizioni e alert cold-chain", "MQTT / API")
  Rel(platform, customer_idp, "Delega autenticazione B2C e B2B", "OIDC / SCIM")
  Rel(platform, workforce_idp, "SSO workforce e workload identity", "OIDC / OAuth 2.1")
  Rel(platform, edi, "Scambia ordini e documenti B2B", "API / AS2")
  Rel(platform, regulators, "Invia e-invoice e segnalazioni", "API / PEC")
  Rel(platform, ai_providers, "Inferenza tramite AI Gateway", "mTLS / API")
  Rel(platform, obs, "Esporta metriche, log e tracce", "OTLP")

  UpdateLayoutConfig($c4ShapeInRow="4", $c4BoundaryInRow="1")
```

*Decisioni chiave leggibili dal contesto:* il cliente e il partner sono attori di prima classe (self-service e API), il monolite è un **sistema esterno temporaneo**, e gli LLM sono **fornitori dietro un gateway interno**, mai chiamati direttamente dalle applicazioni. La figura completa è in [`c4-context.mmd`](../diagrams/c4-context.mmd).

---

## 3. C4 Level 2 — Container

```mermaid
C4Container
  title Container Diagram - Ferrium Target Architecture (API-first, composable)

  Person(customer, "Cliente B2B", "Ordini, tracking, documenti")
  Person(driver, "Driver", "Consegne e POD")
  Person(partner, "Vettore partner", "Capacita, viaggi, documenti, settlement")
  Person(ops, "Operations e CS", "Eccezioni e assistenza")
  Person(finance, "Finance", "Fatturazione e controlling")

  System_Boundary(edge, "Edge, Identity e API") {
    Container(gateway, "API & Event Gateway", "Kong Gateway Enterprise", "OAuth2.1, rate limit, WAF, routing, API catalog, AI proxy")
    Container(identity, "Identity Broker", "Entra ID + Entra External ID", "SSO workforce, CIAM clienti/partner, workload identity, SCIM")
  }

  System_Boundary(experience, "Experience Layer") {
    Container(portal, "Customer & Partner Portal", "Next.js su AKS", "Self-service ordini, tracking, documenti, B2B partner")
    Container(driverapp, "Driver App", "React Native", "Task consegna, POD offline-first, anomalie")
    Container(console, "Operations Console", "React + BFF", "Eccezioni, dispatch assistito, customer service")
  }

  System_Boundary(core, "Composable Core - 8 domini su AKS") {
    Container(customer_svc, "Customer & Partner Service", "Java / Spring Boot", "Anagrafica clienti e partner, onboarding, consensi")
    Container(order_svc, "Order & Returns Service", "Java / Spring Boot", "Ordini, validazione, resi ed eccezioni")
    Container(pricing_svc, "Pricing & Quote Service", "Java / Spring Boot", "Listini, regole prezzo, quotazioni e margine")
    Container(dispatch_svc, "Dispatch & Routing Service", "Java / Spring Boot", "Piani di dispatch, orchestrazione routing SaaS")
    Container(fleet_svc, "Linehaul & Fleet Service", "Java / Spring Boot", "Viaggi, driver, veicoli, capacita")
    Container(lastmile_svc, "Last Mile & POD Service", "Java / Spring Boot", "Task di consegna, POD, evidenze")
    Container(visibility_svc, "Visibility & Event Service", "Go / Node.js", "Event log spedizioni, ETA, cold-chain alert, webhook")
    Container(billing_svc, "Billing & Settlement Service", "Java / Spring Boot", "Fatturazione, settlement, riconciliazione, revenue assurance")
    Container(events, "Event Backbone", "Azure Event Hubs - Kafka API", "Eventi di dominio CloudEvents, schema registry, DLQ, replay")
  }

  System_Boundary(platform, "Platform, Data e AI") {
    Container(integration, "Managed EDI / B2B Adapter", "Servizio gestito + adapter", "AS2, EDIFACT, API partner")
    Container(lakehouse, "Lakehouse & Data Products", "Databricks + Delta Lake + Unity Catalog", "Bronze/Silver/Gold, CDC, data contract, semantic layer")
    Container(ai_gateway, "AI Gateway & Services", "Kong AI Gateway + Azure OpenAI EU", "Model routing, token budget, DLP, RAG, eval, kill switch")
    ContainerDb(finops, "FinOps Data Store", "FOCUS + Cost Management + Kubecost", "Allocazione costi, showback, budget, anomalie, token ledger")
    Container(obs, "Observability", "OpenTelemetry + ObservaCloud", "Metriche, tracce, log, SLO, error budget")
  }

  System_Ext(legacy, "FREIGHT-ONE (legacy)", "Monolite in strangler fino a Q4 2028")
  System_Ext(route, "Route Optimization SaaS", "Motore di ottimizzazione")
  System_Ext(wms, "WarehousePro WMS", "Magazzino e cross-dock")
  System_Ext(erp, "SAP S/4HANA Cloud", "ERP finance e procurement")
  System_Ext(crm, "CRM Cloud", "Sales e account")
  System_Ext(edi_ext, "Partner EDI / API", "Vettori e clienti B2B")
  System_Ext(sdi, "SDI / e-invoicing", "Fatturazione elettronica")

  Rel(customer, portal, "Usa", "HTTPS")
  Rel(partner, portal, "Usa", "HTTPS")
  Rel(driver, driverapp, "Usa", "HTTPS / offline")
  Rel(ops, console, "Usa", "HTTPS")
  Rel(finance, console, "Usa", "HTTPS")
  Rel(portal, gateway, "Chiama API", "HTTPS / OIDC")
  Rel(driverapp, gateway, "Chiama BFF e API", "HTTPS / OIDC")
  Rel(console, gateway, "Chiama API", "HTTPS / OIDC")
  Rel(gateway, identity, "Valida token", "OIDC")
  Rel(gateway, order_svc, "Instrada /orders /returns", "HTTP/gRPC")
  Rel(gateway, pricing_svc, "Instrada /quotes /pricing", "HTTP/gRPC")
  Rel(gateway, dispatch_svc, "Instrada /dispatch-plans", "HTTP/gRPC")
  Rel(gateway, lastmile_svc, "Instrada /deliveries /pod", "HTTP/gRPC")
  Rel(gateway, visibility_svc, "Instrada /tracking", "HTTP/gRPC")
  Rel(gateway, billing_svc, "Instrada /invoices /settlements", "HTTP/gRPC")
  Rel(gateway, ai_gateway, "Instrada richieste AI", "HTTPS / mTLS")
  Rel(order_svc, events, "Pubblica eventi ordine/reso", "Kafka")
  Rel(pricing_svc, events, "Pubblica eventi pricing", "Kafka")
  Rel(dispatch_svc, events, "Pubblica eventi dispatch", "Kafka")
  Rel(fleet_svc, events, "Pubblica eventi viaggio", "Kafka")
  Rel(lastmile_svc, events, "Pubblica eventi consegna/POD", "Kafka")
  Rel(billing_svc, events, "Pubblica eventi billing", "Kafka")
  Rel(visibility_svc, events, "Consuma eventi e pubblica stato", "Kafka")
  Rel(dispatch_svc, route, "Chiama ottimizzatore", "HTTPS / API")
  Rel(order_svc, legacy, "Facade e CDC in transizione", "API / CDC")
  Rel(lastmile_svc, legacy, "Facade in transizione", "API")
  Rel(dispatch_svc, wms, "Sincronizza movimenti", "API / eventi")
  Rel(billing_svc, erp, "Registra fatture", "API / eventi")
  Rel(billing_svc, sdi, "Invia e-invoice", "API / PEC")
  Rel(customer_svc, crm, "Sincronizza account", "API / eventi")
  Rel(integration, gateway, "Espone API partner", "HTTPS / mTLS")
  Rel(integration, edi_ext, "Scambia EDI", "AS2 / EDIFACT")
  Rel(order_svc, integration, "Ordini B2B", "Kafka")
  Rel(events, lakehouse, "Streaming CDC e CDC capture", "Kafka / Auto Loader")
  Rel(lakehouse, ai_gateway, "Fornisce dati e feature governate", "Unity Catalog")
  Rel(customer_svc, ai_gateway, "Richiede estrazione documenti", "HTTPS")
  Rel(ai_gateway, lakehouse, "Legge knowledge base e log", "API")
  Rel(gateway, obs, "Esporta telemetria", "OTLP")
  Rel(events, obs, "Esporta metriche", "OTLP")
  Rel(gateway, finops, "Esporta metering API e token", "FOCUS / eventi")
  Rel(lakehouse, finops, "Esporta costi e usage", "FOCUS")

  UpdateLayoutConfig($c4ShapeInRow="4", $c4BoundaryInRow="2")
```

*Decisioni chiave leggibili dal container diagram:*

- **Un solo punto di ingresso nord-sud** per API, eventi e AI: `API & Event Gateway` (Kong) con identità federata. I partner B2B entrano da API/mTLS o EDI gestito.
- **8 servizi di dominio**, non 30 microservizi: il confine è la capacità/bounded context, non la tabella. I servizi condividono l'Event Backbone e possiedono i propri dati.
- **Il gateway non orchestra**: routing, auth, quota e policy. La logica di business vive nei servizi; le transazioni lunghe usano eventi e saga.
- **Dati e AI sono piattaforme**: il lakehouse è alimentato da CDC/eventi, l'AI Gateway è l'unico punto di accesso ai modelli.
- **FinOps è un container logico**: riceve metering API/token e costi FOCUS, produce showback/chargeback e alimenta i guardrail.
- La figura completa è in [`c4-containers.mmd`](../diagrams/c4-containers.mmd).

---

## 4. ArchiMate 3.2 — modello formale e tracciabilità

Il modello ArchiMate è fornito come file nativo **Archi** ([`diagrams/archimate-model.archimate`](../diagrams/archimate-model.archimate), apribile con Archi 5.x) e come export PNG/SVG. Copre cinque layer:

| Layer ArchiMate | Elementi chiave | Relazioni principali |
|---|---|---|
| **Strategy** | Capacità C01–C20, value stream, outcome 2028 | `Realization` capability → outcome; `Serving` servizio → capability |
| **Business** | Attori (Cliente B2B, Driver, Partner, Operations, Finance), ruoli, servizi di business, processi Order-to-Cash / Plan-to-Deliver | `Assignment` processo → ruolo; `Realization` processo → business service |
| **Application** | 8 servizi di dominio, API/eventi, data object, AI Gateway, Lakehouse, portali, sistemi esterni | `Serving` servizio → processo; `Access` servizio → dati; `Triggering` eventi |
| **Technology** | AKS, Event Hubs, API Gateway, Entra ID, Azure Databricks, Key Vault, ObservaCloud, rete/private endpoint, DR | `Hosting`/`Deployment` runtime → applicazioni; `Communication` rete |
| **Implementation & Migration** | Wave 0/1/2, work package, plateau, gap (A01, A23, A05, A14…) | `Realization` work package → servizio; `Triggering` wave → milestone |

```mermaid
flowchart TB
  subgraph ST["Strategy"]
    CAP["Capacita C01-C20<br/>Value stream"]
    OUT["Outcome 2028<br/>-39% run, first-time delivery 98,5%"]
  end
  subgraph BIZ["Business"]
    ACT["Attori<br/>Cliente B2B, Driver, Partner, Ops, Finance"]
    BS["Business service<br/>Order-to-Cash, Plan-to-Deliver, Returns"]
    PROC["Processi<br/>Order, Dispatch, Delivery, Billing"]
  end
  subgraph APP["Application"]
    CORE["8 servizi di dominio<br/>Order, Pricing, Dispatch, Fleet, LastMile, Visibility, Billing, Customer"]
    EXP["Canali<br/>Portal, Driver App, Operations Console, API"]
    PLAT["Piattaforme<br/>API/Event Gateway, AI Gateway, Lakehouse"]
  end
  subgraph TECH["Technology"]
    INFRA["Azure EU<br/>AKS, Event Hubs (Kafka API), API Gateway"]
    SEC["Identity & Security<br/>Entra ID, Key Vault, WAF, Private Endpoint"]
    OPS["Operations<br/>OpenTelemetry, ObservaCloud, FinOps"]
  end
  subgraph IMPL["Implementation & Migration"]
    W1["Wave 0-1<br/>Q1-Q4 2027"]
    W2["Wave 2<br/>Q4 2027-Q4 2028"]
  end
  CAP --> OUT
  OUT -. "realized by" .-> BS
  ACT --> BS --> PROC
  PROC -. "served by" .-> CORE
  CORE --> EXP
  CORE -. "uses" .-> PLAT
  PLAT -. "hosted on" .-> INFRA
  EXP --> SEC
  INFRA --> OPS
  W1 -. "realizes" .-> CORE
  W2 -. "decommissions legacy" .-> CORE
```

*Figura 3 — Vista ArchiMate semplificata (la fonte completa con elementi, relazioni e viste è nel file `.archimate`).*

### 4.1 Export del modello

![ArchiMate target model — vista principale](../diagrams/archimate-model.png)

*Se il PNG non fosse visibile, aprire [`archimate-model.png`](../diagrams/archimate-model.png) oppure [`archimate-model.svg`](../diagrams/archimate-model.svg). Per rigenerare il PNG: `python scripts/export_archimate_png.py`.*

Il file `.archimate` è stato costruito con ID stabili e viste modificabili. La vista "Ferrium Target Architecture 2028" è esportata anche in PNG (per presentazioni CTO/CFO) e SVG (scalabile, testuale, adatto a slide). La vista "Transition Roadmap" mostra i plateaus e i gap chiusi dalle wave.

---

## 5. Catalogo dei servizi di dominio

| # | Servizio (bounded context) | Capacità | API sincrone principali | Eventi pubblicati (CloudEvents v1) | Dati posseduti | Tier SLO | Sorgente legacy | Wave |
|---|---|---|---|---|---|---|---|---|
| S1 | **Customer & Partner** | C01 (onboarding), C11 | `/v1/customers`, `/v1/partners`, `/v1/consents` | `customer.onboarded.v1`, `customer.updated.v1`, `partner.updated.v1` | Customer master, partner profile, consensi | 1 | A01, A11, A12 | 1 |
| S2 | **Order & Returns** | C01, C08 | `POST /v1/orders`, `GET /v1/orders/{id}`, `POST /v1/returns` | `order.created.v1`, `order.confirmed.v1`, `order.exception.v1`, `return.requested.v1`, `return.approved.v1` | Ordini, righe, resi, stato eccezione | 0 | A01, A13, A09 | 1 |
| S3 | **Pricing & Quote** | C09 | `/v1/quotes`, `/v1/pricing-rules`, `/v1/margin-simulations` | `quote.created.v1`, `quote.accepted.v1`, `price.published.v1` | Regole di prezzo, quotazioni, contratti commerciali | 1 | A10 | 1 |
| S4 | **Dispatch & Routing** | C02 | `/v1/dispatch-plans`, `/v1/routes/optimize`, `/v1/assignments` | `dispatch.planned.v1`, `route.optimized.v1`, `trip.assigned.v1` | Piani, assegnazioni, snapshot routing | 0 | A01, A02 | 1 |
| S5 | **Linehaul & Fleet** | C03 | `/v1/trips`, `/v1/drivers`, `/v1/vehicles`, `/v1/shifts` | `trip.started.v1`, `trip.completed.v1`, `driver.shift.changed.v1`, `vehicle.telemetry.v1` | Viaggi, disponibilità driver/veicoli, turni | 1 | A01, A04, A08 | 2 |
| S6 | **Last Mile & POD** | C05 | `/v1/deliveries`, `/v1/pod`, `/bff/driver/*` | `delivery.attempted.v1`, `delivery.completed.v1`, `pod.captured.v1`, `delivery.exception.v1` | Task di consegna, POD, evidenze | 1 | A04, A06 | 1 |
| S7 | **Visibility & Events** | C06, C07 | `/v1/shipments/{id}/tracking`, `/v1/subscriptions`, `/v1/coldchain/alerts` | `shipment.status.changed.v1`, `eta.updated.v1`, `coldchain.alert.v1`, `notification.requested.v1` | Event log spedizione, ETA, stato alert | 1 | A01, A05, A07, A08 | 1 |
| S8 | **Billing & Settlement** | C12 | `/v1/invoices`, `/v1/settlements`, `/v1/reconciliations` | `invoice.issued.v1`, `settlement.calculated.v1`, `payment.matched.v1`, `revenue.leakage.detected.v1` | Fatture, settlement, riconciliazioni | 0 | A14, A15, A01 | 1–2 |

**Sistemi di record mantenuti (SaaS/upgrade):** CRM Cloud (A11), PeopleSuite (A18 + modulo EHS), SAP S/4HANA Cloud (A16), WarehousePro WMS (A03, upgrade + API adapter), Route Optimization SaaS (sostituisce A02 dietro S4), Managed EDI/B2B (sostituisce A28), GRC Shield (A20), ObservaCloud (A25), ITSM Cloud (A27).

### 5.1 Regole di ownership e integrazione

- **Un solo owner per dato:** Customer master → S1; Order → S2; Pricing rules/quote → S3; Dispatch plan/route → S4; Trip/driver/vehicle availability → S5; Delivery/POD → S6; Shipment event log/ETA → S7; Invoice/settlement → S8. Gli altri domini leggono via API o proiezioni eventi, mai via accesso diretto al database.
- **Nessun dual-write:** durante la transizione, la sincronizzazione con il monolite avviene tramite **outbox + CDC (Debezium)** o API facade; il dominio target è l'unico writer del dato di cui è owner. Per i domini non ancora estratti, il monolite resta owner e il nuovo servizio legge da facade/CDC.
- **Saga solo per processi multi-dominio:** Order-to-Dispatch-to-Delivery-to-Billing usa coreografia eventi e compensazioni esplicite (es. `order.cancelled` → rilascio capacità, storno piano). Evitare orchestrazione distribuita nel gateway.
- **Idempotenza e ordinamento:** chiave di idempotenza su tutte le API di scrittura; partizionamento eventi per `shipment_id`/`order_id`; consumer idempotenti e dedup su `event_id`.

---

## 6. Standard API, eventi e contratti

| Area | Standard | Regola |
|---|---|---|
| API sincrone | OpenAPI 3.1 + JSON, `application/problem+json` (RFC 9457) | Contratto versionato nel catalogo; lint Spectral in CI; breaking change solo major |
| Eventi | AsyncAPI 3.0 + CloudEvents 1.0 + schema registry (Avro/JSON Schema) | Compatibilità `BACKWARD_TRANSITIVE`; nome `dominio.aggregato.azione.v1`; DLQ e replay documentati |
| Versionamento | URI major `/v1`, minor additivo | Deprecation via header `Deprecation`/`Sunset`; finestra minima 6 mesi; nessuna rimozione senza migrazione |
| Autenticazione | OAuth 2.1 / OIDC per utenti e workload; mTLS per partner; passkey per CIAM | Nessuna API key statica; token a vita breve; scope minimi per endpoint |
| Resilienza | Timeout, retry con jitter, circuit breaker, bulkhead, rate limit per client | Nessuna chiamata sincrona a catena >2 hop nel percorso critico |
| Osservabilità | W3C Trace Context (`traceparent`), OpenTelemetry, correlation ID | Ogni API/evento ha metriche, log strutturati, trace e SLO associati |
| Sicurezza | OWASP API Top 10, validazione schema, output encoding, allowlist | Gateway + servizio entrambi validano; nessun dato sensibile nei log |
| Documentazione | Developer Portal, esempi, changelog, owner e SLA | API senza owner/SLO non entra in produzione (`API-003`) |

### 6.1 Esempio di contratto: `POST /v1/orders`

```yaml
openapi: 3.1.0
info:
  title: Order & Returns Service
  version: 1.0.0
  description: Order intake API-first. Owner: Order Domain Team. Tier: 0.
paths:
  /v1/orders:
    post:
      operationId: createOrder
      security:
        - oauth2ClientCredentials: [orders:write]
      parameters:
        - name: Idempotency-Key
          in: header
          required: true
          schema: { type: string, maxLength: 64 }
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/OrderCreate'
      responses:
        '201':
          description: Ordine creato
          headers:
            Location:
              schema: { type: string }
        '400': { $ref: '#/components/responses/Problem' }
        '409': { $ref: '#/components/responses/Problem' }
        '422': { $ref: '#/components/responses/Problem' }
components:
  securitySchemes:
    oauth2ClientCredentials:
      type: oauth2
      flows:
        clientCredentials:
          tokenUrl: https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token
          scopes: { orders:write: "Creazione ordini" }
  schemas:
    OrderCreate:
      type: object
      required: [customerId, pickup, delivery, lines]
      properties:
        customerId: { type: string, example: "CUST-004128" }
        pickup: { $ref: '#/components/schemas/Location' }
        delivery: { $ref: '#/components/schemas/Location' }
        lines:
          type: array
          minItems: 1
          items: { $ref: '#/components/schemas/OrderLine' }
    Location:
      type: object
      required: [country, postalCode, city]
      properties:
        country: { type: string, pattern: '^[A-Z]{2}$', example: IT }
        postalCode: { type: string, example: "20126" }
        city: { type: string, example: Milano }
        lat: { type: number, format: double }
        lon: { type: number, format: double }
    OrderLine:
      type: object
      required: [sku, quantity]
      properties:
        sku: { type: string }
        quantity: { type: integer, minimum: 1 }
        serviceLevel: { type: string, enum: [STANDARD, EXPRESS, COLD_CHAIN] }
  responses:
    Problem:
      description: Errore RFC 9457
      content:
        application/problem+json:
          schema:
            type: object
            required: [type, title, status]
            properties:
              type: { type: string, format: uri }
              title: { type: string }
              status: { type: integer }
              detail: { type: string }
              instance: { type: string, format: uri }
```

> Questo estratto è illustrativo: il contratto completo e i test di conformità vivono nel repository del servizio e vengono validati in CI con Spectral e contract test.

---

## 7. Architettura dati e AI

### 7.1 Lakehouse e data product

- **Piattaforma:** Azure Databricks su ADLS Gen2 con **Delta Lake** e **Unity Catalog** (EU region), alimentata da CDC Debezium/Event Hubs, batch e API; Job cluster policy e tag FinOps obbligatori; dbt per trasformazioni e test; Power BI come semantic layer.
- **Medallion:** Bronze (raw, append-only, schema enforced), Silver (conformato, deduplicato, PII gestita), Gold (data product di dominio, semantic model).
- **Data product:** ogni dominio pubblica almeno un data product con contratto (schema, freschezza, qualità, owner, classificazione) e SLO. Esempi: `shipment_events_360` (S7), `order_backlog_daily` (S2), `billing_reconciliation` (S8), `coldchain_compliance` (S7).
- **Master data:** Customer (S1), Location (S1), Shipment (S2/S7), Vehicle/Driver (S5), Employee (PeopleSuite). Ownership esplicita e stewardship nel catalogo.
- **Requisiti:** time-to-data <15 min per eventi operativi; lineage end-to-end; retention per classificazione; nessun accesso diretto ai DB operativi; mascheramento/tokenizzazione PII nei dati di test.

### 7.2 AI Platform e use case

```mermaid
flowchart LR
  APP["Applicazioni e servizi di dominio"] -->|"OAuth2.1 / mTLS"| GW["AI Gateway<br/>Kong AI Gateway"]
  GW --> POLICY["Policy & Guardrail<br/>DLP, prompt injection, PII, allowlist, quota"]
  POLICY --> ROUTER["Model Router<br/>costo, latenza, classificazione dato"]
  ROUTER --> M1["Modello piccolo EU<br/>default 70%"]
  ROUTER --> M2["Modello large EU<br/>solo casi complessi"]
  ROUTER --> CACHE["Prompt cache & batch"]
  POLICY --> LEDGER["Token Ledger FinOps<br/>budget per use case e team"]
  GW --> RAG["RAG su Lakehouse<br/>fonti approvate e ACL"]
  GW --> EVAL["Eval & Drift<br/>golden set, feedback, red team"]
  GW --> LOG["Audit log & tracing<br/>redatto, 30 giorni"]
  GW -. "kill switch" .-> APP
```

*Figura 4 — Flusso di una richiesta AI: nessuna chiamata diretta ai provider, ogni token è attribuito e ogni uso è valutato.*

Use case approvati e relativo rischio (dettaglio in [`04-finops-ai-governance.md`](04-finops-ai-governance.md)):

| Use case | Capacità | Modello / approccio | Dati | Human-in-the-loop | Tier rischio | Costo target |
|---|---|---|---|---|---|---:|
| Estrazione documenti di trasporto (DocsAI) | C20, C01 | Small model + OCR, routing a large solo per anomalie | documenti cliente, PII tokenizzata | Sì su scostamenti > soglia | Medio | €0,003/doc |
| Forecast domanda e capacità | C17, C20 | Modelli statistici/ML su lakehouse, non LLM | dati aggregati | Revisione planner | Medio | incluso nel data product |
| Copilot customer service | C10, C20 | RAG su knowledge base approvata | dati cliente minimizzati | Sì, risposta suggerita | Medio | ≤ €0,35/ticket |
| Routing assistito | C02, C20 | Modello di ottimizzazione + euristiche, LLM solo per spiegazioni | dati operativi | Sì, approvazione planner | Medio | per piano |
| Cold-chain anomaly detection | C07 | Regole + ML su telemetria, LLM solo per summary | dati sensori | Sì, alert a operatore | Medio | per evento |

**Guardrail architetturali AI:** nessuna decisione autonoma su sicurezza, credito, HR o obblighi legali; output trattato come input non fidato (encoding, validazione, nessuna esecuzione automatica di tool finanziari); fonti RAG con ACL e citazione; logging redatto; kill switch per use case e per modello; fallback a processo manuale se il gateway o il provider non sono disponibili.

---

## 8. Sicurezza, resilienza e operations

### 8.1 Sicurezza zero-trust

| Controllo | Implementazione |
|---|---|
| Identità workforce | Entra ID, MFA/passkey, PIM per ruoli privilegiati, conditional access |
| Identità clienti/partner | Entra External ID, MFA, B2B federation, SCIM per provisioning partner |
| Identità workload | Workload identity federata su AKS, nessun secret nei manifest; Key Vault + External Secrets |
| Rete | Hub-and-spoke, private endpoint per PaaS, egress controllato, WAF/DDoS sul gateway, NetworkPolicy default-deny |
| Dati | Cifratura in transito TLS 1.3 e a riposo; CMK per Tier 0; classificazione e DLP; backup immutabili |
| Applicazioni | SAST/DAST/SCA, SBOM, image signing, OPA admission policy, least privilege, nessun accesso DB cross-dominio |
| AI | AI Gateway, prompt/response scanning, allowlist modelli, no training su dati Ferrium, log redatti, kill switch |
| Rilevazione | SIEM/SOAR, audit log immutabili, correlazione con OTel, alert su anomalie di accesso e costo |

### 8.2 Tier di servizio e resilienza

| Tier | Servizi | Disponibilità | RTO | RPO | Strategia DR | Test |
|---|---|---|---:|---:|---|---|
| **0 — Critical** | S2 Order, S4 Dispatch, S8 Billing, WMS gateway | 99,95% | 1 h | 5 min | Attivo/passivo su regione EU secondaria; replication continua; runbook di failover | Failover due volte/anno + game day |
| **1 — High** | S1 Customer, S3 Pricing, S5 Fleet, S6 Last Mile, S7 Visibility, Portale, Driver App | 99,9% | 4 h | 15 min | Warm standby/pilot light, backup cross-region | Test annuale + restore trimestrale |
| **2 — Standard** | Operations Console, data product non critici, ambienti interni | 99,5% | 24 h | 4 h | Backup/restore, IaC rebuild | Restore semestrale |
| **3 — Low** | Dev/test, sandbox, tool interni | 99,0% | 72 h | 24 h | Ricostruzione da GitOps | Annuale |

### 8.3 Pattern di resilienza e continuità

- **Degrado controllato:** se S4 o il route SaaS non rispondono, dispatch usa piano precedente e coda di rielaborazione; se l'AI Gateway non risponde, DocsAI e copilot tornano a flusso manuale senza bloccare ordini o consegne.
- **Peak season:** cambio codice congelato dal 15 novembre al 5 gennaio; capacity test a 2× il picco storico; pre-scaling AKS e coda Event Hubs; runbook "Black Week" con war room e rollback.
- **Backup e DR:** backup immutabili, restore testato, IaC ricostruibile; DR region EU secondaria; nessun failover automatico non presidiato per Tier 0.
- **Error budget:** se un servizio Tier 0 consuma >50% dell'error budget mensile, le feature vengono congelate e il team lavora su affidabilità fino a recupero.

### 8.4 Requisiti non funzionali

| Categoria | Requisito target | Verifica |
|---|---|---|
| Latenza | p95 API Tier 0 ≤ 400 ms; Tier 1 ≤ 600 ms; tracking near-real-time ≤ 30 s | Test di carico e SLO dashboard |
| Throughput | 500 req/s sostenute, 1.500 req/s burst; 4M eventi/giorno al picco | Load test pre-release e peak test |
| Disponibilità | 99,95% Tier 0; 99,9% Tier 1 | SLO e error budget |
| Scalabilità | Scaling orizzontale automatico; isolamento noisy neighbor per tenant critico | HPA/KEDA e test multi-tenant |
| Sicurezza | 0 segreti nel codice; 0 finding critical/high aperti in produzione | Secret scanning, SAST/DAST, CSPM |
| Privacy | Dati personali solo in regioni UE; DPIA per use case ad alto rischio | Privacy by design gate, audit |
| Sostenibilità | Tag carbonio/costo per workload; right-sizing trimestrale | FinOps & GreenOps dashboard |
| Auditability | 100% decisioni architetturali con ADR; 100% API con owner e SLO | Catalogo API + Architecture Review |

---

## 9. Architetture di transizione (Strangler Fig)

La transizione è divisa in **3 wave + fondamenta**. Ogni wave produce un **plateau** funzionante e misurabile, non un ambiente parziale non rilasciabile.

```mermaid
sequenceDiagram
  autonumber
  participant C as Cliente / Canale
  participant G as API Gateway / Strangler Proxy
  participant N as Nuovo servizio di dominio
  participant E as Event Backbone
  participant M as FREIGHT-ONE (legacy)
  participant D as Lakehouse / FinOps

  C->>G: POST /v1/orders (OAuth2.1)
  G->>N: route per capability C01
  N->>N: valida ordine e idempotenza
  alt Dominio estratto (Wave 1+)
    N->>E: order.created.v1 (outbox)
    N-->>G: 201 Created + Location
    G-->>C: 201 Created
    E-->>D: CDC / stream verso lakehouse
    E-->>M: sync facade solo per moduli non ancora estratti
  else Dominio ancora nel monolite
    N->>M: chiamata facade / ACL
    M-->>N: risposta
    N-->>G: risposta normalizzata
    G-->>C: risposta
  end
  Note over M,E: La percentuale di traffico nativa cresce per wave.<br/>Nessun dual-write: un solo owner per dato.
```

*Figura 5 — Flusso di transizione. Sequenza completa in [`migration-sequence.mmd`](../diagrams/migration-sequence.mmd).*

| Wave | Finestra | Servizi e capability | Applicazioni legacy / azione | Plateaus e exit criteria | Run-rate exit |
|---|---|---|---|---|---:|
| **Wave 0 — Fondamenta** | Gen–Mar 2027 | Landing zone Azure EU, AKS GitOps, Kong Gateway, Event Hubs, Entra ID/External ID, OSS/OTel, FinOps tagging, AI Gateway, strangler proxy + CDC | Quick win: A09, A15, A26, A29 dismessi/migrati; freeze nuovi moduli su A01; A24 upgrade avviato | API gateway e AI Gateway in produzione per 3 API pilota; 100% risorse taggate; 100% use case AI registrati; 4 quick win chiusi | €1,62M |
| **Wave 1 — Estrazione revenue e clienti** | Apr–Dic 2027 | S1 Customer & Partner, S2 Order & Returns, S3 Pricing, S4 Dispatch, S6 Last Mile & POD, S7 Visibility, S8 Billing; portali e Driver App; EDI top partner | Dismissione A05, A12, A13, A19, A22, A30; A14→S8, A02→SaaS, A10→S3, A04→S6; A23→A24/Event Hubs; A21 lakehouse; A28 managed EDI | ≥70% ordini e billing su API native; billing in parallel run riconciliato; SLO Tier 0 rispettati per 2 mesi; App A05/A12/A13 spente | €14,22M (Q4 2027) |
| **Wave 2 — Completamento core e decommissioning** | Gen–Dic 2028 | S5 Linehaul & Fleet, cold-chain su Event Hubs, WMS API, ERP S/4HANA Cloud + API facade, migrazione completa data mart, AI use case scale | A01: migrazione moduli residui e decommissioning Q4 2028; A03 upgrade completato; A07 su Azure IoT; A16 S/4HANA Cloud; A28 completato; A04/A06 integrati | 100% traffico su nuovi servizi; A01 spento; backup/DR testati; benefit audit conferma €19,82M run-rate | €19,82M (Q4 2028) |
| **Wave 3 — Ottimizzazione continua** | 2029+ | FinOps continuo, consolidamento AI, autonomia team, ulteriori unit cost reduction | Nessuna applicazione legacy nel perimetro; remains only Retain SaaS | Unit cost e SLO in miglioramento continuo; zero waiver scaduti; AI spend entro budget | €19,82M + ottimizzazioni |

### 9.1 Regole di migrazione

1. **Nessun big-bang:** ogni servizio va live con feature flag e percentuale di traffico crescente (canary 5% → 25% → 100%) su segmenti di clienti/regioni.
2. **Parallel run obbligatorio** per billing, pricing e dispatch: confronto output nuovo vs monolite per almeno 2 cicli di fatturazione o 4 settimane; soglia di scostamento <0,1% sui totali.
3. **Change freeze peak season:** nessuna migrazione di dati o cambiamento di schema tra il 15 novembre e il 5 gennaio.
4. **Exit criterion misurabile:** nessuna wave chiude senza decommissioning o riduzione di costo verificata in FinOps.
5. **Rollback:** ogni rilascio ha un piano di rollback testato; il monolite non viene modificato se non per fix critici fino alla sua dismissione.

### 9.2 Architettura di transizione — integrazione col monolite

- **Strangler proxy** davanti a `FREIGHT-ONE`: instrada per URI/capability; i domini estratti vanno a nuovi servizi, il resto al monolite.
- **Anti-Corruption Layer (ACL):** adapter che traducono i modelli legacy (SOAP, flat file, tabelle Oracle) nei contratti target; nessuna logica di business nel ACL.
- **CDC / Outbox:** Debezium cattura cambiamenti dal DB Oracle del monolite e li pubblica su Event Hubs; per i nuovi servizi si usa il transactional outbox verso Kafka. CDC è read-only e non sostituisce l'ownership.
- **Eventi di dominio:** nomi e payload versionati; schema registry con compatibilità; replay per ricostruire proiezioni.
- **Dati storici:** migrazione per dominio con riconciliazione; nessun big-bang di cutover del database; archiviazione di `FREIGHT-ONE` secondo retention dopo lo spegnimento.

---

## 10. Tracciabilità delle decisioni architetturali

| Decisione | ADR | Elementi impattati | Ritorno economico |
|---|---|---|---|
| Buy vs build su identità clienti/partner | [ADR-0001](../adr/0001-buy-vs-build-customer-identity.md) | Entra External ID, portali, API | −€2,2M TCO 5 anni; time-to-market −9 mesi |
| Gateway API e event backbone standard | [ADR-0002](../adr/0002-api-gateway-and-event-standard.md) | Kong, Event Hubs, S1–S8, EDI | €1,6M/anno netto; latency integrazione −83% |
| Cloud provider e landing zone EU | [ADR-0003](../adr/0003-cloud-provider-eu-landing-zone.md) | AKS, PaaS EU, DR | −€3,7M/anno cloud run-rate; 99,95% Tier 0 |
| Guardrail token AI | [ADR-0004](../adr/0004-ai-token-guardrails.md) | AI Gateway, use case C17/C20 | €2,0M costi evitati in 3 anni; −72% costo/documento |
| Lakehouse e data product | [ADR-0005](../adr/0005-lakehouse-data-products.md) | Lakehouse, S7, forecasting | €3,1M/anno run-rate su EDW+ETL; time-to-data −99% |
| Strangler e core composable | [ADR-0006](../adr/0006-strangler-composable-core.md) | S1–S8, FREIGHT-ONE, roadmap | Benefici anticipati di ~9 mesi; evita rewrite €38M |
| FinOps showback → chargeback | [ADR-0007](../adr/0007-finops-showback-chargeback.md) | Tag, FinOps store, tutti i domini | −12–18% cloud waste; base per €3,7M saving |
| Architecture Review leggera | [ADR-0008](../adr/0008-lightweight-architecture-review.md) | Guardrail, CI, ADR, waiver | ≥70% auto-approvazioni; lead time review −60% |

## 11. Collegamenti

- Capacità e value stream → [`01-business-capability-map.md`](01-business-capability-map.md)
- APM e decisioni Q1 → [`02-apm-model.md`](02-apm-model.md)
- FinOps, sicurezza, resilienza e AI governance → [`04-finops-ai-governance.md`](04-finops-ai-governance.md)
- Roadmap e budget → [`05-roadmap-phases.md`](05-roadmap-phases.md)
- Architecture Review e guardrail → [`06-architecture-review-governance.md`](06-architecture-review-governance.md)
- Modello ArchiMate → [`diagrams/archimate-model.archimate`](../diagrams/archimate-model.archimate)
