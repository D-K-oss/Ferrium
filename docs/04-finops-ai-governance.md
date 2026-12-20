# 04 — FinOps e AI Governance

**Fasi TOGAF 10:** Technology Architecture (D), Implementation Governance (G), Change Management (H).  
**Obiettivo:** rendere costo cloud e costo AI **attribuibili, prevedibili e controllabili** senza rallentare i team; definire guardrail di sicurezza, resilienza e conformità per l'AI e per i servizi critici.  
**Artefatti operativi:** [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml) · [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego) · [`diagrams/finops-ai-guardrails.mmd`](../diagrams/finops-ai-guardrails.mmd) · [ADR-0004](../adr/0004-ai-token-guardrails.md) · [ADR-0007](../adr/0007-finops-showback-chargeback.md)

---

## 1. Modello operativo FinOps

### 1.1 Perché adesso

Oggi il costo tecnologico è gestito come un centro di costo unico: nessun team vede il costo delle proprie scelte, i picchi di token AI non sono attribuiti, il forecasting è un esercizio annuale. Con l'adozione di AI generativa e di un'architettura a piattaforma, il rischio è che la spesa variabile cresca più rapidamente del valore.

**Obiettivi 2027–2028:**

- **100%** della spesa cloud e AI attribuita a `capability_id`, team, servizio e use case AI entro Q4 2027.
- **70%+** dei costi in carico diretto ai team; i pool condivisi allocati con driver oggettivi.
- **Previsione** entro ±5% sul mese e ±8% sul trimestre.
- **Riduzione del 12–18%** dello spreco cloud (idle, over-provisioning, storage, commitment mancanti) e **€2,0M** di costi AI/token evitati in 3 anni rispetto a una traiettoria non governata.
- **Nessuna sorpresa**: budget e hard cap su ogni use case AI e su ogni servizio Tier 0/1.

### 1.2 Operating model e cadenza

| Ruolo | Responsabilità | Ownership |
|---|---|---|
| **FinOps Lead** (Platform Engineering / Finance) | Modello di allocazione, forecast, standard FOCUS, reporting, ottimizzazioni | Modello di costo e forecast |
| **Cloud Platform Team** | Tagging, landing zone policy, commitment, right-sizing, Kubecost/OpenCost | Efficienza infrastruttura |
| **Product Team / Service Owner** | Budget del servizio, decisioni di capacità, uso token, azioni correttive | Costo del proprio servizio/use case |
| **AI Product Owner** | Budget per use case, evidenza del valore, rispetto dei guardrail AI | Costo e rischio del use case AI |
| **Finance Business Partner** | Allocazione a cost center, chargeback, varianze, business case | Contabilizzazione e forecast finanziario |
| **Procurement / Vendor Management** | Rinnovi, clausole API/exit, ottimizzazione licenze SaaS | Costo contrattuale |
| **Architecture Review / FinOps Guild** | Guardrail, eccezioni, priorità di ottimizzazione | Policy e waivers |

**Cadenze:** stand-up settimanale FinOps (30 min, solo anomalie e azioni); chiusura mensile entro il giorno lavorativo 3, showback entro il giorno 5; forecast rolling 12 mesi aggiornato mensilmente; QBR con CTO/CFO; revisione trimestrale dei budget AI e delle Commitment.

### 1.3 Ciclo FinOps (Inform → Optimize → Operate)

```mermaid
flowchart LR
  subgraph INFORM["1. INFORM"]
    I1["Metering FOCUS<br/>cloud, API, token AI"]
    I2["Tagging e allocazione<br/>capability, team, servizio"]
    I3["Showback / chargeback<br/>e unit economics"]
  end
  subgraph OPTIMIZE["2. OPTIMIZE"]
    O1["Anomaly detection<br/>spesa e token"]
    O2["Right-sizing, commitment,<br/>storage lifecycle, model routing"]
    O3["Business case e priorità<br/>valore vs costo"]
  end
  subgraph OPERATE["3. OPERATE"]
    R1["Budget e hard cap<br/>per servizio e use case AI"]
    R2["Forecast rolling 12 mesi<br/>e capacity planning"]
    R3["Policy as code<br/>guardrail e waivers"]
  end
  INFORM --> OPTIMIZE --> OPERATE --> INFORM
  POLICY["Policy Engine<br/>OPA / Azure Policy / AI Gateway"] -.-> OPERATE
  FINOPS["FinOps Lead + Finance BP"] --> INFORM
  TEAMS["Product Team / AI Owner"] --> OPTIMIZE
  CTO["CTO + CFO QBR"] --> OPERATE
```

*Figura 1 — Ciclo FinOps. Il dato di costo nasce nell'infrastruttura e nel gateway; l'azione è posseduta dai team; il controllo è automatizzato.*

---

## 2. Allocazione dei costi cloud e AI

### 2.1 Dimensioni di allocazione e tagging obbligatorio

Tutte le risorse cloud (IaC e risorse create da piattaforma) e tutte le chiamate AI devono avere i seguenti attributi. I primi otto sono **obbligatori**; `ai_use_case` è obbligatorio per qualsiasi workload AI.

| Tag / attributo | Esempio | Chi lo imposta | Regola di validazione |
|---|---|---|---|
| `cost_center` | `CC-4200-LastMile` | Finance / owner | Deve esistere in anagrafica cost center |
| `capability_id` | `C05` | Product team | Uno tra C01–C20; obbligatorio anche su risorse condivise tramite driver |
| `product_team` | `last-mile-platform` | Platform Engineering | Team in anagrafica; no valori liberi |
| `service` | `lastmile-svc` | Backstage/catalogo | Corrisponde a un servizio del catalogo |
| `environment` | `prod` / `staging` / `dev` | Pipeline | Enum; `dev`/`staging` senza budget prod |
| `owner` | `team-lastmile@ferrium.example` | Team | Alias valido o gruppo |
| `data_classification` | `confidential` | Data owner | Enum: public/internal/confidential/restricted |
| `budget_code` | `OPEX-2027-Q3-LM` | Finance | Budget approvato e non scaduto |
| `ai_use_case` | `UC-014-document-extraction` | AI Product Owner | Registro use case AI; stato `approved` obbligatorio in prod |
| `model_id` / `model_version` | `gpt-4.1-mini` / `2026-xx` | AI Gateway | Allowlist e versione pinnata |

**Enforcement:** Azure Policy nega la creazione di risorse prive dei tag obbligatori; i workload AKS ereditano i tag tramite label/namespace e policy di ammissione; l'AI Gateway rifiuta le richieste senza `ai_use_case` e JWT valido. Le risorse non conformi vengono messe in quarantena logica e segnalate entro 24 ore. Target: **≥98% di copertura tag**, **<1% di spesa non allocata**.

### 2.2 Regole di allocazione

| Tipo di costo | Quota | Metodo di allocazione | Driver | Frequenza |
|---|---:|---|---|---|
| Costi diretti (compute, storage, licenze SaaS, token AI di un use case) | ~64% | Attribuzione diretta al `cost_center` / `capability_id` / `ai_use_case` | Metri fatturati o token ledger | Mensile |
| **API & Event Platform** (Kong, Event Hubs, schema registry, egress API) | ~10% | Pool condiviso ripartito tra i domini | 50% chiamate API fatturabili, 25% eventi pubblicati/consumati, 25% servizi registrati nel catalogo | Mensile |
| **Osservabilità** (metriche, log, tracce, SIEM) | ~8% | Pool condiviso | 60% volume telemetria (GB), 40% numero di servizi e ambienti | Mensile |
| **Data Platform** (lakehouse, storage, job cluster) | ~10% | Pool condiviso + diretto per job | 70% consumo compute/storage per data product, 30% numero di data product | Mensile |
| **Network & Sicurezza condivisa** (hub, private endpoint, WAF, DDoS) | ~8% | Pool condiviso | 70% data transfer/endpoint, 30% criticità del servizio | Trimestrale |
| Costi corporate non attribuibili (postazioni, tool individuali) | — | Budget centrale IT | Testate / cost center | Annuale |

**Regola di nettezza:** i pool condivisi non applicano markup; il tasso di allocazione è pubblicato ogni trimestre e tracciato nel FinOps Data Store. I ricavi interni tra team sono solo di showback/chargeback gestionale, senza impatto contabile esterno.

### 2.3 Da showback a chargeback

| Fase | Periodo | Cosa vede il team | Cosa cambia |
|---|---|---|---|
| **Showback trasparente** | Q1–Q2 2027 | Costo per servizio, capability, ambiente e use case AI; unit economics; budget vs actual | I team correggono voluntarily; il FinOps Lead affianca i primi 3 use case AI |
| **Chargeback pilota** | Q3–Q4 2027 | Addebito gestionale ai cost center per costi diretti e pool condivisi; token AI addebitati all'owner del use case | Budget dei team integrati nel piano; soglie di approvazione per nuovi carichi |
| **Chargeback completo** | 2028 | 100% della spesa tecnologica allocata; variance review nel QBR | Nuovi use case AI e servizi senza budget approvato non vanno in produzione |

---

## 3. Budget, forecast e unit economics

### 3.1 Baseline e target di spesa

| Voce | 2026 / as-is | 2027 | 2028 | 2029 |
|---|---:|---:|---:|---:|
| Run applicativo APM nel conto economico dell'anno (€M) | 50,85 | 47,6 | 36,6 | 31,03 |
| di cui cloud/hosting (€M, illustrativo, al netto di €0,5M/anno di DR e landing zone) | 18,60 | 17,9 | 15,8 | 14,90 |
| Spesa AI piattaforma + token (€M) | ~0,1 (piloti ombra) | 1,20 | 2,20 | 3,40 |
| Costi AI/token evitati vs traiettoria non governata (€M) | — | 0,30 | 0,70 | 1,00 |
| **Spesa tecnologica di conto economico nell'anno (€M)** | **84,0** | **82,0** | **72,0** | **67,6** |

> Il run applicativo 2027–2029 è coerente con il profilo di realizzo del business case: €47,6M nel 2027 (€50,85M − €3,22M realizzati), €36,6M nel 2028 (€50,85M − €14,22M) e €31,03M a regime dal 2029. La spesa tecnologica 2029 è €84,0M − €19,82M + €3,4M di AI = €67,58M; la spesa AI è aggiuntiva e non è inclusa nel NPV base. La vista di run-rate exit a fine 2028 è €66,4M (inclusi €2,2M AI); nel 2029 sale a €67,6M per l'aumento degli use case AI finanziati dai risparmi.

### 3.2 Unit economics

| KPI | Formula | Baseline 2026 | Target fine 2027 | Target fine 2028 | Owner |
|---|---|---:|---:|---:|---|
| **Costo run applicativo per spedizione** | Run-rate exit run applicativo / spedizioni annue | €0,82 | €0,56 | €0,46 | CIO / FinOps |
| **Costo cloud per 1.000 spedizioni** | Costo cloud / spedizioni × 1.000 | €300 | €272 | €224 | Cloud Platform |
| **Costo API per 1.000 chiamate** | Costo piattaforma API/eventi / chiamate × 1.000 | €0,11 | €0,08 | €0,06 | Platform Engineering |
| **Costo data platform per data product** | Costo data platform / data product attivi | n/d | €95k | €70k | Data & Analytics |
| **Costo AI per documento elaborato** | Token + piattaforma / documenti | n/d | €0,0032 | €0,0029 | AI Product Owner |
| **Costo AI per ticket assistito** | Costo use case copilot / ticket assistiti | n/d | ≤ €0,45 | ≤ €0,35 | Customer Experience |
| **Forecast accuracy (MAPE)** | Errore assoluto medio % | 18% | 15% | 11% | Data & Analytics |
| **Tag coverage** | Spesa con tag validi / spesa totale | ~55% | ≥95% | ≥98% | FinOps Lead |
| **Untagged spend** | Spesa non allocata / spesa totale | ~18% | <2% | <1% | FinOps Lead |
| **Commitment coverage** | Spesa coperta da savings plan/reserved / spesa eleggibile | ~20% | 55% | 70% | Cloud Platform |
| **Forecast accuracy mese** | \|Actual − Forecast\| / Actual | ±16% | ±8% | ±5% | FinOps + Finance |
| **Idle non-prod** | Costo ambienti non-prod idle / costo non-prod | ~22% | <10% | <5% | Platform Engineering |

*Spedizioni: 62M nel 2026, ~65M nel 2027, 68M nel 2028. I target "fine anno" di run applicativo e cloud sono su base run-rate exit (risparmi APM a regime: €14,22M a fine 2027 → run applicativo €36,63M / 65M = €0,56; €19,82M a fine 2028 → €31,03M / 68M = €0,46). Il conto economico dell'anno riflette il realizzo progressivo della tabella 3.1 (€0,73 nel 2027 e €0,54 nel 2028 su base in-year).*

### 3.3 Leve di ottimizzazione e guardrail di budget

| Leva | Meccanismo | Risparmio atteso | Guardrail |
|---|---|---|---|
| **Commitment** | Savings plan 1 anno su baseline stabile (65–75% della spesa eleggibile); reserved capacity per database e cluster | 18–25% sul compute coperto | Nessun impegno >12 mesi senza approvazione CFO; rivedere a ogni cambio di architettura |
| **Right-sizing continuo** | Raccomandazioni Kubecost/OpenCost, revisione mensile, limiti/requests obbligatori | 8–12% | Non applicare a Tier 0 senza capacity test |
| **Spot per batch** | Job di analytics/ETL non critici, rendering, ambienti di test | 40–60% sul compute batch | Mai per Tier 0/1, mai per job con SLA; interruzione gestita con checkpoint |
| **Storage lifecycle** | Tiering automatico dopo 30/90/365 giorni, deduplica, retention per classificazione | 10–15% sullo storage | Retention legale e GDPR validate dal DPO |
| **Ambienti non-prod** | Spegnimento programmato notte/weekend, ambienti effimeri per PR | 25–35% del non-prod | Eccedenze solo con TTL e owner |
| **AI model routing e caching** | Modello piccolo di default, cache prompt, batch, output cap, RAG mirato | 55–72% sul costo token | Eval quality gate e human review per use case ad alto rischio |
| **Licenze SaaS** | Rinnovo basato su utilizzo reale, clausole API/exit, dismissione moduli duplicati | 5–12% | Nessun rinnovo pluriennale senza piano di portabilità |

**Budget guardrail:**

- **Soft alert all'80%** del budget mensile (servizio, team, use case AI); **hard cap al 100%** con blocco automatico delle nuove richieste non critiche.
- **Anomaly detection:** spesa giornaliera >20% sopra la media 7 giorni **e** >€1.500/giorno; token giornalieri >25% sopra la media 7 giorni **e** >€200/giorno; notifica a FinOps e owner entro 1 ora, ticket automatico.
- **Override:** solo per use case safety-critical o Tier 0, con approvazione congiunta di Product Owner e FinOps Lead, registrato e con scadenza massima 7 giorni.
- **Nuovi servizi/use case:** senza budget code, owner e (per AI) `ai_use_case` approvato, la pipeline di deploy e l'AI Gateway rifiutano la richiesta.

---

## 4. AI Token FinOps

### 4.1 Metering e token ledger

L'AI Gateway emette per ogni richiesta un record nel **Token Ledger** con: `request_id`, `trace_id`, `team`, `cost_center`, `capability_id`, `ai_use_case`, `model_id`, `model_version`, `input_tokens`, `cached_input_tokens`, `output_tokens`, `tool_calls`, `latency_ms`, `status`, `guardrail_flags`, `estimated_cost_eur`, `timestamp`. I dati sono riconciliati mensilmente con la fattura del provider e con il budget.

```text
Costo use case = Σ (input_tokens/1M × prezzo_input
                 + cached_input_tokens/1M × prezzo_cached
                 + output_tokens/1M × prezzo_output)
                 + quota_piattaforma_AI
```

- **Attribuzione:** 100% del costo variabile al `ai_use_case`; la quota di piattaforma AI (gateway, osservabilità, eval, sicurezza) è allocata per 70% ai token consumati e 30% al numero di use case attivi.
- **Showback:** report mensile per use case con costo, volume, costo per unità di business (documento, ticket, previsione) e qualità (accuratezza, tasso di correzione umana).
- **Chargeback:** dal Q3 2027 i costi AI sono addebitati al cost center owner del use case; nessun costo AI resta nel centro di costo IT centrale.

### 4.2 Esempio di ottimizzazione: estrazione documenti di trasporto

**Scenario:** 1,2M documenti/anno; baseline con modello large, 2.400 token input e 350 token output per documento; prezzi illustrativi large €3,00/M input, €12,00/M output.

| Voce | Baseline | Ottimizzato con guardrail | Note |
|---|---:|---:|---|
| Documenti/anno | 1.200.000 | 1.200.000 | Volume invariato |
| Modello | Large 100% | Small 70% / Large 30% | Routing per complessità documento |
| Token input/doc | 2.400 | 2.400 | Nessun taglio cieco del contesto |
| Token output/doc | 350 | 250 | Output schema rigido + max token |
| Cache input | 0% | 50% | Prompt di sistema e schemi ricorrenti |
| Retry/overhead | — | 5% | Hard cap retry e validazione a monte |
| **Costo annuo** | **€13.680** | **€3.827** | **−72%** |
| **Costo per documento** | **€0,0114** | **€0,0032** | **−72%** |
| Qualità | Baseline | ≥ baseline su golden set | Quality gate obbligatorio prima del routing |

**Calcolo ottimizzato:** small model 840k documenti (input €0,45/M, output €1,80/M, cached €0,1125/M) → €945; large model 360k documenti (input €3,00/M, output €12,00/M, cached €0,75/M) → €2.700; subtotale €3.645; +5% retry = **€3.827**. La riduzione del modello o della cache non è consentita se l'eval di qualità scende sotto soglia.

### 4.3 Leve AI FinOps e ownership

| Leva | Cosa fa il team | Cosa fa la piattaforma/AI Gateway | Metrica di controllo | Owner |
|---|---|---|---|---|
| **Model routing** | Dichiara la classe di complessità e la sensibilità del dato | Instrada a modello piccolo/large; fallback su modello EU secondario | Costo per unità di business; quality score | AI Product Owner + Platform |
| **Prompt caching** | Separa prompt stabile da variabile | Cache condivisa per tenant/use case; invalidazione su versione prompt | Cache hit rate ≥50% sui use case ad alto volume | Platform |
| **Output discipline** | Output strutturato, max token, schema | Rifiuta output oltre cap; retry massimo 2 | Token output / richiesta; % retry | AI Product Owner |
| **RAG mirato** | Seleziona fonti approvate e top-k | Limita contesto, cita fonti, ACL su indici | Token input / risposta; precision@k | Data + AI Product Owner |
| **Batch e asincrono** | Sposta elaborazioni non interattive fuori picco | Batch API, coda, priorità | % workload batch; costo per batch | Product Team |
| **Budget e quote** | Definisce budget e priorità | Soft 80%, hard cap 100%, quota per team/use case | Varianza budget; costo evitato | FinOps + AI Product Owner |
| **Kill switch** | Sa come degradare a processo manuale | Blocca use case/modello/provider in <1 minuto | Tempo di arresto; impatto operativo | AI Product Owner + SRE |
| **Retirement** | Disattiva use case senza valore | Congela chiavi e cancellazione log | Costo evitato; numero use case attivi | AI Governance Committee |

---

## 5. AI Governance

### 5.1 Inventario e classificazione del rischio

Nessun use case AI può essere sviluppato o acquistato senza registrazione. La registrazione avviene tramite l'**AI Use Case Intake** ([`templates/ai-use-case-intake.yaml`](../templates/ai-use-case-intake.yaml)) o la issue template GitHub [`.github/ISSUE_TEMPLATE/ai-use-case.yml`](../.github/ISSUE_TEMPLATE/ai-use-case.yml), alimenta il Registro AI e attiva i guardrail dell'AI Gateway descritti in questo documento. La classificazione combinata **EU AI Act + rischio operativo Ferrium** determina il percorso di approvazione:

| Tier Ferrium | Definizione | Esempi in Ferrium | Percorso minimo | Review |
|---|---|---|---|---|
| **R0 — Proibito** | Pratiche vietate dall'EU AI Act o contrarie ai diritti fondamentali | Social scoring, manipolazione, riconoscimento emozioni sul lavoro, sorveglianza biometrica indiscriminata | Non ammesso; blocco nel registro use case | Respinto automaticamente |
| **R1 — Minimo** | Produttività interna, dati non personali o aggregati, nessun effetto legale | Ricerca interna su knowledge base, summarization di report aggregati, supporto coding | Registro + guardrail AI Gateway; DPIA non richiesta salvo PII | Self-service + audit trimestrale |
| **R2 — Limitato / Trasparenza** | Interazione con clienti/dipendenti, PII, contenuti generati, supporto a decisioni | Copilot customer service, estrazione documenti con PII, forecast di capacità, routing assistito | Registro, DPIA se PII, valutazione qualità, human-in-the-loop, trasparenza all'utente | Architecture Review Tier 1 + DPO se PII |
| **R3 — Alto rischio** | Decisioni su persone, credito, sicurezza, occupazione, componenti di sicurezza o obblighi legali | Screening HR, valutazione performance, scoring creditizio, decisioni automatiche cold-chain/safety | Tutto R2 + FRIA, documentazione tecnica, sorveglianza umana, logging rafforzato, test di robustezza e cybersicurezza, approvazione legale/DPO | Architecture Review Tier 2 + AI Governance Committee |

**Regola di default:** la classificazione usa i tier R0–R3; se un use case non è classificabile con certezza, viene trattato come **R3** fino a parere dell'AI Governance Committee. Per HR, credito e safety la decisione finale resta **umana**; l'AI può preparare evidenze e suggerimenti, non decidere.

### 5.2 Ruoli e RACI

| Attività | AI Governance Committee | AI Product Owner | DPO | CISO | Platform / AI Gateway | Architecture Review | Internal Audit |
|---|---|---|---|---|---|---|---|
| Definire policy e risk appetite | **A/R** | C | C | C | I | C | C |
| Registrare e classificare use case | A | **R** | C | C | C | C | I |
| DPIA / FRIA | C | R | **A/R** | C | I | C | I |
| Approvazione Tier 1 | I | R | C | C | C | **A** | I |
| Approvazione Tier 2 / R3 | **A** | R | R | C | C | R | I |
| Implementare guardrail di piattaforma | A | C | C | R | **R** | C | I |
| Valutazione qualità, bias, drift | C | **R** | C | I | R | I | C |
| Monitoraggio costi e token | C | R | I | I | **R** | I | I |
| Incidente AI e kill switch | A | **R** | C | C | R | I | I |
| Audit e evidenze | **A** | C | C | C | C | C | **R** |

**AI Governance Committee:** CTO (chair), CIO, CISO, DPO, Head of Data/AI, Head of Compliance, un rappresentante business. Riunione mensile; decisioni asincrone con SLA 5 giorni lavorativi.

### 5.3 Guardrail di sicurezza e privacy

| Dominio | Guardrail | Implementazione / enforcement | Evidenza |
|---|---|---|---|
| **Dati e privacy** | Minimizzazione, finalità, residenza UE, no training provider, retention definita | DPA con i provider; Azure OpenAI EU Data Boundary; nessun dato Ferrium usato per training; DLP e redazione PII prima dell'invio; log AI 30 giorni (o zero retention per use case R3) | DPIA, DPA, registro trattamenti, report DLP |
| **Prompt injection e output** | Input e output trattati come non fidati; nessuna esecuzione automatica di tool sensibili | Prompt/response scanning, delimitazione contenuti esterni, validazione schema output, encoding, allowlist tool, conferma umana per azioni finanziarie/legali | Test red team, log guardrail, checklist go-live |
| **Accesso ai dati (RAG)** | Solo fonti approvate, ACL ereditate, citazione delle fonti | Indici gestiti in Unity Catalog/enti approvati; retrieval filtrato per identità; nessun bypass ACL | Report accessi, audit catalogo |
| **Modelli e supply chain** | Solo modelli e provider in allowlist, versione pinnata, SBOM AI | AI Gateway model registry, firma immagini, revisione fornitori, clausole di audit e uscita | Inventario modelli, contratto, registro versioni |
| **Qualità e bias** | Golden set, eval pre-release, monitoraggio drift e feedback umano | Eval automatica in CI, threshold minimi di accuratezza, revisione campione, monitoring drift | Report eval, dashboard drift |
| **Human oversight** | Decisioni ad alto impatto sempre umane; trasparenza verso l'utente | Design pattern "human-in-the-loop"; indicazione "contenuto generato da AI" dove richiesto; escalation | Design review, log approvazioni |
| **Resilienza** | Nessun single point of failure AI; degradazione a processo manuale | Timeout, circuit breaker, provider fallback EU, coda di rielaborazione, kill switch; test di indisponibilità provider | Test DR, runbook, incident post-mortem |
| **Secure SDLC** | Threat modeling per use case R2/R3, SAST/DAST/SCA, secret scanning | Pipeline CI/CD con guardrail OPA, revisione codice, pen test annuale | Pipeline report, pen test |
| **Monitoraggio e audit** | Log immutabili, tracing, alert su uso anomalo | SIEM/SOAR, token ledger, alert su accessi e costi anomali, audit trail delle modifiche ai prompt | Dashboard, audit log |

### 5.4 Compliance normativa

| Normativa / framework | Requisiti applicabili a Ferrium | Come li copriamo | Ownership |
|---|---|---|---|
| **GDPR** | Base giuridica, minimizzazione, DPIA per trattamenti ad alto rischio, DPA, diritti interessati, trasferimenti extra-UE | Registro trattamenti, DPIA per use case R2/R3, DPA con provider, dati in regioni UE, retention e cancellazione, procedura DSAR | DPO + Legal |
| **EU AI Act** | Inventario e classificazione rischio; obblighi di trasparenza; per high-risk: FRIA, qualità dati, documentazione tecnica, log, sorveglianza umana, robustezza e cybersicurezza | Registro AI, classificazione R0–R4, gate di conformità prima del go-live, documentazione tecnica e log; formazione obbligatoria; nessun uso vietato | AI Governance Committee + Legal |
| **NIS2** (entità importante nel trasporto/logistica, da confermare con Legal) | Misure di gestione del rischio cyber, continuità, supply chain, segnalazione incidenti: early warning 24h, notifica 72h, relazione finale entro 1 mese | SGSI, registro fornitori critici, piano continuità/DR, playbook incidenti, evidenze da GRC Shield, test periodici | CISO + Risk & Compliance |
| **DORA** | Non direttamente applicabile salvo evoluzioni verso servizi finanziari/regolati; principi di resilienza operativa allineati | Test DR, exit strategy fornitori ICT, registro contratti, gestione incidenti | CISO / Legal (verifica annuale) |
| **ISO/IEC 27001 e 42001** | Best practice per gestione sicurezza e sistema di gestione AI | Roadmap di certificazione 2027–2028; controlli mappati nel GRC; audit interno | CISO + Head of AI |
| **PCI DSS** | Scope minimizzato: nessun storage di dati carta; eventuali pagamenti solo tramite provider certificato | Tokenizzazione e provider PCI; nessun dato carta nei sistemi Ferrium | Finance / CISO |

> **Nota:** le valutazioni normative sono illustrative e vanno validate con DPO, Legal e consulenti specializzati. Ferrium non fornisce consulenza legale.

### 5.5 Incident management AI

| Severità | Esempi | Tempo di risposta | Azioni |
|---|---|---|---|
| **SEV-1** | Uso vietato, fuga di dati personali, decisione AI con impatto legale/safety, compromissione del gateway | ≤15 minuti, war room | Kill switch uso/modello/provider; contenimento; notifica CISO/DPO/Legal; valutazione obblighi NIS2/GDPR; post-mortem entro 5 giorni |
| **SEV-2** | Allucinazioni sistematiche, prompt injection rilevato, drift oltre soglia, costo >200% budget | ≤1 ora | Disabilitare use case o modello; rollback versione prompt/modello; comunicazione product owner; post-mortem entro 10 giorni |
| **SEV-3** | Degrado qualità, errore isolato, anomalia costo contenuta | ≤1 giorno lavorativo | Correzione backlog, monitoraggio, aggiornamento eval |

**Kill switch:** ogni use case deve avere un interruttore documentato (feature flag + policy AI Gateway) testato almeno una volta prima del go-live e poi semestralmente. Il kill switch deve degradare a un processo manuale noto, non lasciare l'utente senza alternativa.

---

## 6. Dashboard, KPI e guardrail automatici

### 6.1 KPI cruscotto CTO/CFO

| Area | KPI | Target |
|---|---|---:|
| Economia | Run-rate saving realizzato vs piano | ≥100% del piano cumulato |
| Economia | Costo run applicativo per spedizione | €0,46 nel 2028 |
| Economia | Varianza forecast mensile | ≤±5% |
| FinOps | Spesa allocata con tag validi | ≥98% |
| FinOps | Costo evitato cloud + AI (cumulato) | ≥€2,0M AI + €3,7M cloud nel 2029 |
| AI | Use case AI registrati / attivi | 100% / 100% con owner e budget |
| AI | Costo per documento / ticket | −72% / ≤€0,35 |
| AI | Quality gate superati | 100% dei rilasci |
| Rischio | Incidenti SEV-1 AI | 0 |
| Rischio | Kill switch testati | 100% use case R2/R3 |
| Conformità | DPIA/FRIA completate prima del go-live | 100% |
| Conformità | Waiver scaduti | 0 |
| Resilienza | SLO Tier 0 rispettato | ≥99,95% |
| Persone | Team con budget e unit cost visibili | 100% entro Q4 2027 |

### 6.2 Matrice dei guardrail

| ID | Guardrail | Enforcement | Bloccante? | Owner | Evidenza |
|---|---|---|---|---|---|
| `FIN-001` | Tag FinOps obbligatori su ogni risorsa/servizio | Azure Policy + OPA in CI | Sì | FinOps Lead | Policy report, CI log |
| `FIN-002` | Budget approvato per servizio/use case | Pipeline deploy + AI Gateway | Sì | Finance BP | Budget code valido |
| `AI-001` | Use case registrato e classificato R1–R3 | AI Gateway e catalogo | Sì | AI Governance | Registro AI |
| `AI-002` | Modello in allowlist e versione pinnata | AI Gateway policy | Sì | Platform | Model registry |
| `AI-003` | DLP/redazione PII e residenza EU | AI Gateway + DPA | Sì | DPO / CISO | Report DLP, DPA |
| `AI-004` | Budget token, quota e kill switch configurati | AI Gateway + GitOps | Sì | AI Product Owner | Config e test |
| `AI-005` | Eval quality gate e human oversight per R2/R3 | CI eval + design review | Sì | AI Product Owner | Eval report, design record |
| `SEC-001` | OAuth 2.1/OIDC o mTLS su API esposte | API lint + gateway | Sì | CISO | Contract test |
| `SEC-002` | Nessun segreto nel codice; cifratura e private endpoint | Secret scanning, IaC policy | Sì | CISO | Scan report |
| `DATA-001` | Classificazione dati e residenza UE | Catalogo + policy | Sì | Data Owner | Data contract |
| `RES-001` | SLO, RTO/RPO e DR test per Tier 0/1 | Review + runbook | Sì | SRE | SLO report, DR test |
| `RES-002` | Degrado controllato e kill switch per dipendenze critiche | Design review + game day | Sì per Tier 0 | SRE | Game day report |

### 6.3 Collegamenti

- Architettura e AI Gateway → [`03-target-architecture.md`](03-target-architecture.md)
- Roadmap e budget → [`05-roadmap-phases.md`](05-roadmap-phases.md)
- Review e waiver → [`06-architecture-review-governance.md`](06-architecture-review-governance.md)
- Policy tagging → [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml)
- Policy as code → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego)
- ADR AI → [`adr/0004-ai-token-guardrails.md`](../adr/0004-ai-token-guardrails.md)
- ADR FinOps → [`adr/0007-finops-showback-chargeback.md`](../adr/0007-finops-showback-chargeback.md)
