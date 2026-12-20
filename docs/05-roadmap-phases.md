# 05 — Roadmap, fasi e governo del valore

**Fasi TOGAF 10:** Phase E (Opportunities & Solutions), Phase F (Migration Planning), Phase G (Implementation Governance), Phase H (Change Management).  
**Orizzonte:** dicembre 2026 – dicembre 2028, con ottimizzazione continua dal 2029.  
**Investimento:** €26,58M one-off; **beneficio run-rate:** €19,82M/anno a fine 2028; **payback:** ~30 mesi.

---

## 1. Principi di piano

1. **Valore per wave, non per progetto.** Ogni wave chiude con applicazioni spente, costo rimosso e capability maturata; nessun beneficiario a fine programma.
2. **Prima le fondamenta, poi l'estrazione.** API/Event Gateway, identità, osservabilità, FinOps tagging e AI Gateway sono prerequisiti della Wave 1, non un progetto IT separato.
3. **Il monolite resta acceso finché serve.** Nessun big-bang; nessun congelamento del business; peak season senza migrazioni.
4. **Finanziamento a gate.** Le tranche successive si sbloccano solo con exit criteria verificati e benefit confermati da FinOps.
5. **Change integrato nel delivery.** Product owner di dominio, enablement, formazione e comunicazione fanno parte delle wave; non sono un'attività accessoria.
6. **Una sola fonte di verità.** Il CSV APM è il backlog di razionalizzazione; la roadmap è il calendario; FinOps è il registro dei benefici.

```mermaid
gantt
    title Ferrium Modernization Roadmap 2027-2028
    dateFormat YYYY-MM-DD
    axisFormat %Y-%m
    todayMarker off

    section Fondamenta
    Phase 0 Mobilize e decisioni Q1         :done, p0, 2026-12-01, 2027-01-31
    Wave 0 Piattaforma, guardrail, quick win :active, w0, 2027-01-15, 2027-03-31
    Gate 1 - Q1 exit review                 :milestone, g1, 2027-03-31, 0d

    section Wave 1 - Revenue e clienti
    S1 Customer, S2 Order, S3 Pricing       :w1a, 2027-04-01, 2027-07-31
    S4 Dispatch, S6 Last Mile, S7 Visibility:w1b, 2027-06-01, 2027-10-15
    Portali, Driver App, S8 Billing         :w1c, 2027-07-01, 2027-12-15
    Decommissioning A05 A12 A13 A19 A22 A30 :crit, w1d, 2027-08-01, 2027-12-15
    Gate 2 - Fine Wave 1 e run-rate 14,2M   :milestone, g2, 2027-12-15, 0d

    section Wave 2 - Core e decommissioning
    S5 Linehaul and Fleet, Cold-chain IoT   :w2a, 2028-01-15, 2028-06-30
    ERP S/4HANA Cloud e API facade          :w2b, 2028-01-15, 2028-11-30
    WMS API upgrade e migrazione data mart  :w2c, 2028-02-01, 2028-08-31
    Migrazione moduli residui e spegnimento A01 :crit, w2d, 2028-06-01, 2028-12-15
    Gate 4 - Benefit audit e chiusura       :milestone, g4, 2028-12-15, 0d

    section Peak freeze
    Change freeze 15 nov - 5 gen            :vert, 2027-11-15, 2028-01-05
```

*Figura 1 — Roadmap semplificata. Le sezioni "Peak freeze" sono finestre di cambio congelato (15 novembre – 5 gennaio). La sorgente è inclusa in questo documento; una versione Gantt è disponibile anche nel portale.*

---

## 2. Fasi e criteri di uscita

| Fase | Periodo | Obiettivo | Deliverable principali | Exit criteria | Spesa | Run-rate exit |
|---|---|---|---:|---|---:|---:|
| **Phase 0 — Mobilize** | Dic 2026 – Gen 2027 | Costituire il programma, approvare decisioni Q1, preparare piattaforma e contratti | Business case approvato, 8 ADR, 22 decisioni APM, RACI, baseline FinOps, gare/contratti, landing zone design, piano di comunicazione | CTO+CFO approvano piano e tranche Q1; owner assegnati; 100% app nel CSV con azione | — | — |
| **Phase 1 — Fondamenta e Q1 wave** | Gen – Mar 2027 | Piattaforma minima operativa, guardrail attivi, 4 quick win chiusi | Azure EU landing zone, AKS GitOps, Kong + Event Hubs, Entra External ID, AI Gateway, OTel/ObservaCloud, FinOps tagging, strangler proxy + CDC, A24 upgrade avviato; A09/A15/A26/A29 chiusi | Gateway e AI Gateway in prod su 3 API pilota; 100% risorse taggate; 4 quick win spenti; SLO base misurati; Architecture Review operativo | €5,80M | **€1,62M** |
| **Phase 2 — Wave 1 Revenue & Clienti** | Apr – Dic 2027 | Estrarre domini customer-facing e revenue; consolidare canali e piattaforma API/eventi | S1, S2, S3, S4, S6, S7, S8 in produzione; Customer & Partner Portal; Driver App; A02 SaaS; A23 → Kong/Event Hubs; A21 lakehouse; A28 managed EDI; A05/A12/A13/A19/A22/A30 spenti | ≥70% ordini e billing su API native; billing e dispatch in parallel run con scostamento <0,1%; Tier 0 SLO rispettati per 2 mesi; 6 applicazioni spente | €9,78M (resto 2027) | **€14,22M** |
| **Phase 3 — Wave 2 Core & Decommissioning** | Gen – Dic 2028 | Completare il core, migrare ERP e dati, spegnere FREIGHT-ONE | S5 Linehaul & Fleet, cold-chain IoT, WMS upgrade + API, SAP S/4HANA Cloud + API facade, completamento lakehouse, A01 decommissioning | 100% traffico su servizi target; A01 spento; DR test Tier 0 superato; benefit audit conferma €19,82M run-rate; zero waiver scaduti | €11,00M | **€19,82M** |
| **Phase 4 — Optimize & Institutionalize** | 2029+ | Far funzionare il modello senza programma | FinOps continuo, AI use case scale con eval, architecture governance federata, ulteriori ottimizzazioni unit cost | Unit cost in miglioramento; SLO rispettati; 0 incidenti SEV-1 AI; benefici sostenuti | run | €19,82M + upside |

---

## 3. Q1 2027 in dettaglio

Q1 è il trimestre decisionale e di piattaforma: si prendono tutte le decisioni APM, si costruiscono i guardrail e si chiudono i quick win senza toccare il core in modo rischioso.

| Mese | Workstream | Attività chiave | Output / gate |
|---|---|---|---|
| **Gennaio** | Programma & APM | Kick-off, validazione 22 decisioni, firma contratti quick win, baseline FinOps, avvio Architecture Review, approvazione ADR 0001–0008 | Backlog Q1 congelato; owner e budget per servizio; tranche Q1 rilasciata |
| **Gennaio** | Piattaforma | Landing zone Azure EU, AKS GitOps, Kong Gateway e Event Hubs, Entra External ID, AI Gateway, tagging policy | Ambienti dev/staging operativi; policy OPA in CI |
| **Febbraio** | Quick win | Spegnimento A15 InvoiceMail, migrazione A29 DocsAI su AI Gateway, preparazione dismissione A09 ReturnsHub e A26 Monitoring | Evidenze di spegnimento, test DLP/budget token, redirect A09 |
| **Febbraio** | Strangler & dati | Strangler proxy e CDC su ordini/spedizioni; lakehouse bronze; contratti S1–S4; RFP Route SaaS chiusa; decision gate S/4HANA | API facade su A01; eventi ordine in staging; decision record S/4HANA |
| **Marzo** | Quick win & gate | Chiusura A09, A15, A26, A29; pilot API/portale; test di carico; FinOps showback #1; Gate 1 | 4 quick win chiusi; run-rate exit €1,62M; report Q1 a CTO/CFO |

**Q1 exit review (Gate 1) — criteri:** 4 quick win completati con evidenza; gateway e AI Gateway in produzione con SLO; tagging ≥95%; decisioni su 22 app registrate; contratto Route SaaS e decision gate ERP; nessun incidente SEV-1; budget Q1 ≤€5,8M.

---

## 4. Piano trimestrale e valore

| Trimestre | Focus | Completamenti / decommissioning | Run-rate exit cumulato | Spesa one-off di fase |
|---|---|---|---:|---:|
| **Q1 2027** | Fondamenta + quick win | A09, A15, A26, A29; gateway/AI Gateway; 22 decisioni APM | €1,62M | €5,80M |
| **Q2 2027** | Wave 1a: Order, Customer, Pricing | A19, A30, A05; S1, S2, S3 in produzione | €3,22M | (nel 2027) |
| **Q3 2027** | Wave 1b: Dispatch, Last Mile, Visibility | A02, A04, A10, A12, A13, A22 | €8,02M | (nel 2027) |
| **Q4 2027** | Wave 1c: Billing, portali, piattaforma | A03, A07, A14, A21, A23, A24, A28 | €14,22M | €15,58M totale 2027 |
| **Q1–Q2 2028** | Wave 2a: Fleet, WMS, cold-chain, ERP design | S5 e cold-chain in produzione; ERP build; migrazione data mart | €14,22M | (nel 2028) |
| **Q3 2028** | Wave 2b: ERP go-live, migrazione moduli residui | S/4HANA Cloud in produzione; moduli A01 residui migrati | €14,22M | (nel 2028) |
| **Q4 2028** | Wave 2c: decommissioning e benefit audit | A01 spento; A16 chiuso; DR test; benefit audit | **€19,82M** | €11,00M totale 2028 |

**Benefici realizzati nel conto economico (non run-rate exit):** 2027 €3,22M; 2028 €14,22M; 2029 €19,82M. Vedi [`02-apm-model.md`](02-apm-model.md) §5.

---

## 5. Budget e finanziamento

### 5.1 Envelope di investimento (€26,58M)

| Envelope | Contenuto | One-off (€M) | Quota | Fase di spesa |
|---|---|---:|---:|---|
| **A — Retire & quick win** | Uscita, archiviazione, redirect, integrazione e-invoicing; 4 app | 0,94 | 3,5% | Q1–Q3 2027 |
| **B — Consolidate** | Portali, EHS, EDI, ESB → gateway/eventi, AI pilot consolidation, forecast | 3,34 | 12,6% | Q1 2027–Q4 2027 |
| **C — Modernize core & canali** | FREIGHT-ONE strangler, Route SaaS, WMS, Driver App, cold-chain, pricing, billing, ERP | 18,30 | 68,8% | 2027–2028 |
| **D — Modernize data, integration & piattaforma** | Lakehouse, Kong/Event Hubs, managed EDI | 4,00 | 15,0% | 2027–2028 |
| **Totale** | | **26,58** | **100%** | |

> Il budget include piattaforma, migrazioni, parallel run, test, costi di uscita e sicurezza. PMO, change management e Architecture Review sono coperti da capacità interna e dal budget IT esistente; non sono aggiunti al one-off. Eventuali sforamenti richiedono approvazione CFO e un nuovo business case.

### 5.2 Profilo di cassa e tranche

| Periodo | Cassa one-off | Benefici realizzati | Flusso netto | Gate di rilascio |
|---|---:|---:|---:|---|
| Q1 2027 | €5,80M | ~€0,0M | (€5,80M) | **Gate 0**: approvazione business case e piano |
| Q2–Q4 2027 | €9,78M | €3,22M | (€6,56M) | **Gate 1** (fine Q1): exit criteria Q1 e benefici confermati |
| 2028 | €11,00M | €14,22M | +€3,22M | **Gate 2** (fine Q3 2027): wave 1 in produzione, SLO e run-rate ≥€8M; **Gate 3** (fine Q2 2028): ERP e S5 on track |
| 2029 | — | €19,82M | +€19,82M | **Gate 4** (fine 2028): benefit audit, A01 spento |
| **Totale 2027–2029** | **€26,58M** | **€37,26M** | **+€10,68M** | |

---

## 6. Dipendenze e percorso critico

```mermaid
flowchart LR
  A["Decisioni APM Q1<br/>22 app"] --> B["API/Event Gateway<br/>Kong + Event Hubs"]
  A --> C["Identità<br/>Entra ID + External ID"]
  A --> D["FinOps tagging<br/>e AI Gateway"]
  B --> E["S1 Customer<br/>S2 Order<br/>S3 Pricing"]
  C --> F["Customer & Partner Portal"]
  E --> F
  B --> G["S4 Dispatch<br/>S6 Last Mile<br/>S7 Visibility"]
  E --> G
  B --> H["S8 Billing<br/>& Settlement"]
  G --> H
  H --> I["Wave 1 exit<br/>€14,22M"]
  B --> J["Lakehouse<br/>bronze/silver"]
  J --> K["Data product<br/>e Forecast"]
  A --> L["Decision gate<br/>S/4HANA"]
  L --> M["ERP S/4HANA<br/>e API facade 2028"]
  I --> N["Wave 2<br/>Fleet, WMS, cold-chain"]
  M --> O["Decommissioning<br/>FREIGHT-ONE Q4 2028"]
  N --> O
```

*Figura 2 — Percorso critico semplificato. I ritardi su gateway, identità o event backbone spostano l'intera Wave 1; il decision gate ERP va chiuso entro febbraio 2027 per rispettare il go-live 2028.*

| Dipendenza | Impatta | Owner | Mitigazione |
|---|---|---|---|
| Contratto Route SaaS e API | S4, A02, Wave 1 | Procurement + Network Ops | RFP in Q1, clausola API/exit, fallback motore attuale |
| Entra External ID e onboarding clienti/partner | Portali, API B2B, S1 | CIO + CISO | Tenant separato, migrazione progressiva, feature flag per cliente |
| Event Hubs, schema registry e CDC | Tutti i domini, lakehouse | Platform Engineering | Capacity test, DLQ/replay, dual-read durante transizione |
| Decision gate S/4HANA Cloud | A16, Wave 2, budget 2028 | CFO + CIO | Decisione entro febbraio 2027; se negativo, estensione ECC e facade API |
| WMS vendor upgrade | C04, S4/S6, peak season | Contract Logistics | Finestra Q2–Q3, nessuna migrazione in peak, rollback |
| Capacità team e competenze AKS/Kafka | Tutte le wave | CTO + HR | Platform team dedicato, pair con system integrator, formazione, assunzioni mirate |
| Dati e riconciliazione billing | S8, benefit, audit | Finance Systems + Data | Parallel run, reconciliation automatica, data owner |

---

## 7. Rischi, controlli e gestione del cambiamento

| Rischio | Prob. | Impatto | Risposta | Owner | Trigger / indicatore |
|---|---|---|---|---|---|
| Sovraccarico dei team di dominio | Alta | Medio | Ridurre scope per wave, product team dedicati, disaccoppiare "must" da "nice", stop WIP | CTO | >15% slippage su due milestone consecutive |
| Regressione in billing o dispatch | Media | Alto | Parallel run, canary, feature flag, rollback, test di riconciliazione | Service Owner | Scostamento >0,1% o errore Tier 0 |
| Aumento costi AI non governato | Media | Medio | Hard cap, model routing, chargeback, revisione mensile use case | FinOps + AI Governance | Varianza >10% o uso ombra rilevato |
| Resistenza al cambiamento | Media | Medio | Change champion per dominio, formazione, comunicazione trasparente, quick win visibili | Head of Change | Adozione portale < target; ticket di supporto |
| Dipendenze vendor non rispettate | Media | Alto | Clausole contrattuali, exit plan, alternative in gara, escalation mensile | Procurement | Ritardo >2 settimane su milestone critica |
| Incidente cyber durante la migrazione | Bassa | Alto | Zero-trust, penetration test, SIEM, incident playbook, nessuna apertura diretta | CISO | Alert SEV-1/2, finding critici |
| Data quality insufficiente per AI/forecast | Alta | Medio | Data contract, qualità in pipeline, ownership, campionamento e feedback | Data & Analytics | Freschezza/completezza sotto soglia |
| Scope creep da nuovi use case | Alta | Medio | Intake unico, prioritizzazione trimestrale, budget separato, Architecture Review | Program Board | Nuove richieste fuori piano >5% capacità |

### 7.1 Organizzazione e operating cadence

- **Program Board:** CTO (chair), CFO, CIO, CISO, Head of Data/AI, Head of Operations, Head of Commercial; riunione quindicinale, decisioni su gate, budget e rischi.
- **Architecture Review Board:** come da [`06-architecture-review-governance.md`](06-architecture-review-governance.md); non è un collo di bottiglia per i team: decide solo su Tier 2/3 e su waivers.
- **Product team di dominio:** un team per servizio S1–S8, owner end-to-end di API, dati, SLO e costo (FinOps). Platform Engineering gestisce gateway, eventi, dati/AI e osservabilità come prodotto interno.
- **Cadenza:** stand-up FinOps settimanale; wave review bisettimanale; QBR CTO/CFO trimestrale; benefit audit semestrale; retrospettiva di programma a fine wave.
- **Comunicazione:** dashboard unica con roadmap, SLO, FinOps e benefici; changelog pubblico interno per i clienti dei servizi.

---

## 8. KPI di programma e benefici

| KPI | Baseline 2026 | Fine 2027 | Fine 2028 | Fonte |
|---|---:|---:|---:|---|
| Run-rate saving realizzato (€M/anno) | 0 | 14,22 | 19,82 | CSV APM + FinOps |
| Applicazioni legacy dismesse / consolidate | 0 | 8 | 11 | CMDB |
| % transazioni core su API native | ~0% | ≥70% | 100% | API Gateway analytics |
| Lead time integrazione (giorni) | 6 | 2 | <1 | Catalogo API + DORA |
| Deploy frequency servizi core | 2/mese | 8/mese | ≥20/mese | CI/CD |
| Change failure rate | 18% | 10% | <5% | Incident/change |
| MTTR Tier 0 | 3,5 h | 1,5 h | <45 min | Osservabilità |
| Time-to-data eventi operativi | 24 h | 1 h | <15 min | Lakehouse SLA |
| Forecast MAPE | 18% | 15% | 11% | Data & Analytics |
| First-time delivery | 96,2% | 97,2% | 98,5% | Operations |
| Costo run applicativo per spedizione | €0,82 | €0,56 | €0,46 | FinOps / spedizioni (run-rate exit) |
| Spesa AI evitata cumulata (€M) | — | 0,30 | 1,00 | Token Ledger / FinOps |
| Use case AI con eval e owner | 0% | 100% | 100% | Registro AI |
| Architecture Review auto-approvate | n/d | ≥70% | ≥80% | CI/Review log |
| Waiver scaduti | n/d | 0 | 0 | Registro waiver |
| Dipendenti formati su nuovi processi/guardrail | 0% | 85% | 95% | HR/LMS |

---

## 9. Collegamenti

- Capacità e valore → [`01-business-capability-map.md`](01-business-capability-map.md)
- APM e decisioni Q1 → [`02-apm-model.md`](02-apm-model.md), [`02-apm-rationalization.csv`](02-apm-rationalization.csv)
- Architettura target e wave → [`03-target-architecture.md`](03-target-architecture.md)
- FinOps/AI Governance → [`04-finops-ai-governance.md`](04-finops-ai-governance.md)
- Review e guardrail → [`06-architecture-review-governance.md`](06-architecture-review-governance.md)
- Mapping TOGAF 10 → [`07-togaf10-adm-mapping.md`](07-togaf10-adm-mapping.md)
