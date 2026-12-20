# 06 — Architecture Review e Governance leggera

**Fase TOGAF 10:** Phase G (Implementation Governance) + Phase H (Change Management), con input da Phase E/F.  
**Obiettivo:** abilitare i team di prodotto con **guardrail automatici in CI**, mantenendo revisione umana solo per cambiamenti ad alto rischio, costo o impatto.  
**Artefatti operativi:** [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego) · [`policies/architecture_guardrails_test.rego`](../policies/architecture_guardrails_test.rego) · [`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml) · [`templates/architecture-contract.md`](../templates/architecture-contract.md) · [`templates/adr-template.md`](../templates/adr-template.md) · [`diagrams/review-workflow.mmd`](../diagrams/review-workflow.mmd) · [ADR-0008](../adr/0008-lightweight-architecture-review.md)

---

## 1. Principi

1. **Guardrail, non gate.** La maggior parte dei cambiamenti rispetta policy note: viene approvata automaticamente dai controlli in CI (< 5 minuti), senza riunioni.
2. **Rischio e costo determinano il percorso.** Non tutti i cambi meritano una review: solo quelli che introducono un dominio, cambiano un Tier 0, superano soglie di costo o trattano AI/dati sensibili.
3. **Policy as code, versione nel repository.** I guardrail sono in `policies/` e versionati con Git; una modifica alle regole richiede una PR e un test. Il portale e la CI usano la stessa fonte.
4. **Decisioni documentate e datate.** Ogni scelta trasversale ha un ADR; ogni servizio ha un Architecture Contract con owner, SLO, dati e costo.
5. **Nessun waiver eterno.** Ogni deroga ha scadenza, compensazione, owner e viene chiusa automaticamente alla scadenza; il registro dei waiver è visibile nel dashboard.
6. **Time-boxed e asincrono di default.** Tre tier di review umana con SLA di **2 / 5 / 10 giorni lavorativi**; oltre lo SLA la richiesta scala automaticamente e viene notificata.
7. **Semplice da spiegare a un CFO.** Ogni review Tier 3 dichiara costo, beneficio, rischio e ritorno atteso; se non è quantificabile, non è una decisione architetturale ma un esperimento di prodotto.

```mermaid
flowchart LR
  REQ["Richiesta di cambiamento<br/>PR + review request YAML"] --> AUTO["Controlli automatici<br/>schema, OPA, API lint, FinOps, security"]
  AUTO -->|"violazione bloccante"| FIX["Fix richiesto<br/>nessuna review umana"]
  AUTO -->|"conforme e rischio basso"| SELF["Auto-approvazione<br/>&lt; 5 minuti"]
  AUTO -->|"necessita revisione"| CLASS["Tiering automatico<br/>Tier 1 / 2 / 3"]
  CLASS -->|"Tier 1 - 2 gg"| T1["Fast-track async<br/>1-2 architetti"]
  CLASS -->|"Tier 2 - 5 gg"| T2["Domain Review<br/>Domain architect + Security/FinOps"]
  CLASS -->|"Tier 3 - 10 gg"| T3["Architecture Review Board<br/>CTO, CISO, Platform, Data/AI"]
  T1 --> DEC["Decisione<br/>approva / approva con condizioni / respingi"]
  T2 --> DEC
  T3 --> DEC
  DEC --> ADC["ADR + Architecture Contract<br/>se applicabile"]
  ADC --> CAT["Catalogo servizi e osservabilità<br/>SLO, tag FinOps, AI registry"]
  CAT --> FEED["Evidenze per review successiva<br/>metriche e varianze"]
  FEED -.-> AUTO
```

*Figura 1 — Flusso end-to-end: i controlli automatici classificano e instradano; la review umana interviene solo dove serve e produce contratti verificabili.*

---

## 2. Tier di review

### 2.1 Matrice tiering

| Tier | Quando si applica | Attori | SLA | Modalità | Output |
|---|---|---|---:|---|---|
| **Tier 0 — Auto** | Cambio within guardrail: patch, configurazione, nuovo endpoint in un dominio esistente con contratto valido, ambienti non-prod, nuovi data product conformi | Pipeline CI + policy engine | **< 5 min** | Automatico | Check verde + log di audit |
| **Tier 1 — Fast-track** | Nuovo servizio/API in un dominio esistente; nuova integrazione API/evento; employee-facing AI R1; delta costo annuo < €20k; cambi a Tier 2 senza rischio | 1–2 architecture reviewer (domain architect + rotazione) | **2 giorni lavorativi** | Asincrono su PR/Issue; commenti e approvazione | Decision record, eventuali condizioni |
| **Tier 2 — Domain Review** | Nuovo dominio o servizio Tier 0/1; cambi a SLO/RTO/RPO; introduzione/modifica di dati confidential/restricted; AI R2; EDI/B2B nuovo; delta costo annuo €20k–€100k; eccezione a guardrail | Domain architect + Security + FinOps + Data/AI (se applicabile); DPO se PII | **5 giorni lavorativi** | Asincrono, call solo se richiesta; verbale sintetico | Decision record, condizioni, waiver se necessario |
| **Tier 3 — Architecture Review Board** | Cambio di piattaforma/fornitore, nuovo cloud o regione; architettura di un nuovo dominio critico; AI R3; spesa one-off > €250k; impatto multi-dominio o su continuità; deviazione da un ADR | ARB: CTO (chair), Head of Architecture, CISO, Head of Platform Engineering, Head of Data/AI, FinOps Lead, domain architect; invitati CFO/DPO/Legal/Procurement | **10 giorni lavorativi** | Sessione dedicata (60 min) + pre-read; decisione asincrona se non urgente | Decision record + ADR + business case + piano di verifica |

**Regola di classificazione:** il tier più alto tra tutti i trigger vince. In assenza di informazioni, il richiedente deve dichiarare `unknown` e il sistema forza **Tier 2** fino a classificazione completa (per AI R3 sempre).

### 2.2 Trigger di escalation e de-escalation

| Segnale | Effetto |
|---|---|
| Delta di spesa annua > €100k o one-off > €250k | Alza a **Tier 3** |
| Nuovo trattamento PII, dati dangerous/restricted, trasferimento extra-UE | Alza a **Tier 2** (Tier 3 se nuovo fornitore o regione) |
| Use case AI classificato R3 / FRIA necessaria | Alza a **Tier 3** + AI Governance Committee |
| Richiesta di deroga a guardrail `SEC-*`, `AI-*` bloccante | Alza a **Tier 3** (o respinta se non derogabile) |
| Richiesta incompleta o guardrail rosso | Rinviata al richiedente, non consuma SLA |
| Cambio confinato a un ambiente di sviluppo/test | De-escalation a **Tier 0** (solo guardrail) |
| Duplicato di uma richiesta esistente o riuso di un servizio del catalogo | De-escalation a **Tier 0** se il servizio è conforme |

### 2.3 Decisioni possibili

- **Approvato:** può procedere; il catalogo registra servizio, owner, SLO, dati e tag.
- **Approvato con condizioni:** procede solo dopo aver soddisfatto condizioni tracciate (owner, data, scadenza); la CI verifica le condizioni prima del deploy in produzione.
- **Respinto:** motivazione, alternativa suggerita, possibilità di riproporre con nuove evidenze.
- **Deferred / Need info:** entro lo SLA; non è una decisione finale e deve avere owner e data di risposta.

Le decisioni sono registrate nella issue/PR di riferimento e, per Tier 2/3, nel registro delle decisioni architetturali con ID (`AR-YYYY-NNN`). Le decisioni che cambiano uno standard o una scelta strutturale producono un **ADR** secondo [`templates/adr-template.md`](../templates/adr-template.md).

---

## 3. Ruoli e responsabilità

| Ruolo | Responsabilità di governance | Cadenza | Tempo stimato |
|---|---|---|---:|
| **Architecture Review Board (ARB)** | Decide Tier 3, approva ADR, risolve escalation, rivede policy e waiver aggregati | Bisettimanale (60 min) + sessione straordinaria | ~2 h/mese per membro |
| **Head of Architecture** | Mantiene il modello architetturale, il catalogo e i guardrail; chair delegate dell'ARB; owner del ciclo di vita degli ADR | Continua | 20% FTE |
| **Domain Architect** | Review Tier 1/2 per il proprio dominio; coaching dei team; coerenza dei contratti API/eventi | Settimanale | 20–30% FTE |
| **Architecture Review Office (ARO)** | Triage delle richieste, verifica completezza, calendarizzazione, registro decisioni, SLA e metriche | Giornaliera | 0,5 FTE |
| **Platform Engineering** | Implementa guardrail in CI, admission policy, Azure Policy, AI Gateway e tagging; fornisce template self-service | Continua | Incluso nel platform team |
| **Security & CISO** | Approva eccezioni di sicurezza; mantiene `SEC-*`; verifica SBOM, segreti, cifratura e residenza; incidenti | Settimanale | ~10% FTE |
| **FinOps Lead** | Verifica `FIN-*`, budget, business case, unit cost e chargeback; approva delta > €20k | Mensile | ~10% FTE |
| **Data Governance / DPO** | Classificazione dati, DPIA, residenza, retention, diritti interessati; review per PII | Al bisogno | ~5–10% FTE |
| **AI Governance Committee** | Classificazione R1–R3, approva use case R3, valuta eval e incidenti AI; decide R0/R4 | Mensile | ~2 h/mese per membro |
| **Product Team / Service Owner** | Prepara la richiesta, esegue i controlli in locale, rispetta le condizioni, possiede SLO, costo e contratto del servizio | Continuo | Incluso nel delivery |
| **Internal Audit** | Campiona decisioni, waiver e conformità; verifica l'efficacia dei controlli | Semestrale | ~5% FTE |

> **Regola anti-burocrazia:** una riunione ARB non è un forum informativo. Le proposte si leggono prima; la riunione serve solo a decidere su opzioni, rischio e costo. Se manca il pre-read, la decisione si rinvia.

---

## 4. Workflow operativo

### 4.1 Intake

La richiesta di review è un file YAML versionato nella PR (o compilato dalla issue template `.github/ISSUE_TEMPLATE/architecture-review.yml`). Il template di riferimento è [`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml), che contiene:

- identificativi: titolo, richiedente, dominio, capability (`C01`–`C20`), servizio, ambiente;
- classificazione: tipo di cambiamento, tier del servizio, nuova architettura o modifica, `change_type`;
- sezione **API**: esposta, contratto OpenAPI/AsyncAPI, versione, autenticazione, owner, SLO, deprecation policy, integrazione diretta a DB;
- sezione **security**: segreti nel codice, cifratura a riposo/in transito, private endpoint, classificazione, regione, DLP;
- sezione **data**: se data product, owner, freschezza, qualità, retention;
- sezione **resilience**: tier, SLO, RTO/RPO, test DR, fallback, circuit breaker, timeout, retry;
- sezione **ai**: utilizzo, `use_case_id`, risk tier, modello e versione, allowlist provider, budget token, kill switch, eval suite, human oversight, DPIA/FRIA, training su dati Ferrium, residenza EU, presenza PII;
- sezione **finops/tags**: gli 8 tag obbligatori e `budget_code`;
- sezione **legacy/adr**: nuovo modulo su A01, necessità di ADR, path ADR, condizioni di verifica.

### 4.2 Pipeline automatica (pre-review)

1. **Schema validation:** il file YAML viene validato contro lo schema del template; campi `unknown` ammessi solo se motivati e forzano Tier 2.
2. **Policy evaluation:** `opa test` sui test dei guardrail e `conftest test` sull'input (o `opa eval` con input JSON derivato). Le violazioni **bloccanti** impediscono il merge e la review; i warning sono visibili ma non bloccanti.
3. **API/contract lint:** Spectral su OpenAPI/AsyncAPI, verifica owner e versione, presenza di esempi, error model RFC 9457, assenza di campi sensibili negli schema.
4. **FinOps check:** presenza degli 8 tag, `budget_code` valido, stima del delta di costo (se disponibile) e soglie di escalation.
5. **Security check:** secret scanning, IaC scan, verifica cifratura/private endpoint/residenza per la classificazione dichiarata.
6. **Tiering:** il workflow assegna automaticamente il tier (0/1/2/3), il label e il calendario SLA.
7. **Catalog registration:** se approvato, il servizio viene registrato nel catalogo con owner, tier, SLO, dipendenze, API ed eventuali data product.

### 4.3 Review umana e decisione

- **Tier 1:** il domain architect assegna a sé o a un altro reviewer; commenti sulla PR; approvazione o richiesta modifiche entro 2 giorni lavorativi. Nessuna riunione.
- **Tier 2:** review asincrona; Security e FinOps obbligatori se tocchi le relative aree; verbale nella issue. Se la proposta coinvolge PII, DPO è obbligatorio. SLA 5 giorni.
- **Tier 3:** pre-read 48h prima; ARB valuta opzioni, business case, rischi e dipendenze; decisione con quorum (CTO o delegato + almeno 3 funzioni tra Architettura, Security, Platform, Data/AI, FinOps). Dissenso registrato. SLA 10 giorni dalla completezza.
- **Condizioni:** ogni condizione ha owner, scadenza e verifica; senza verifica, il deploy in produzione resta bloccato dalla pipeline.

### 4.4 Dopo l'approvazione

- **Architecture Contract** compilato secondo [`templates/architecture-contract.md`](../templates/architecture-contract.md) e allegato al catalogo/servizio.
- **ADR** per decisioni strutturali, con stato `proposed` → `accepted` nella decisione ARB; trigger di rivalutazione espliciti.
- **Registrazione SLO e FinOps:** dashboard di osservabilità, budget code, chargeback; AI use case registrato nell'AI registry.
- **Follow-up:** verifica a 90 giorni per i cambiamenti che hanno condizioni; a 12 mesi per i Tier 3; trigger anticipato se cambia costo (>15%), classificazione dati, provider, SLO o se si verifica un incidente SEV-1/2.

---

## 5. Guardrail automatici

### 5.1 Set di guardrail e enforcement

| ID | Guardrail | Controllo automatico | Bloccante | Dove viene applicato |
|---|---|---|---|---|
| `API-001` | API esposta deve avere contratto OpenAPI 3.1 o AsyncAPI 3.0 versionato | Presenza `api.contract` e `api.version` | Sì | CI + catalogo API |
| `API-002` | Nessun accesso diretto cross-dominio a database o integrazione point-to-point non dichiarata | `api.direct_db_access == false`, `integration_style` in API/eventi | Sì | CI + architecture review |
| `API-003` | Ogni API ha owner, SLO e owner del servizio; deprecation policy per API esposte | Campi `api.owner`, `api.deprecation_policy`, `api.tier` | Sì | Catalogo + CI |
| `SEC-001` | Autenticazione OAuth 2.1/OIDC o mTLS su API esposte; divieto di API key statiche | Check `api.auth` | Sì | CI + Kong Gateway |
| `SEC-002` | Nessun segreto nel codice/manifest; cifratura a riposo e in transito in produzione; Key Vault/External Secrets | Secret scanning + `security.*` | Sì | CI + Azure Policy + admission |
| `SEC-003` | Dati confidential/restricted solo con private endpoint, CMK e DLP | Check classificazione + `private_endpoint` | Sì | CI + Azure Policy |
| `DATA-001` | Classificazione, retention e residenza UE dichiarate per ogni workload/dato | Campi `security.region`, `data.retention_days` | Sì | CI + catalogo dati |
| `DATA-002` | Data product con owner, freschezza (SLO) e quality check | Campi `data.*` | Sì | CI + lakehouse |
| `FIN-001` | 8 tag FinOps obbligatori su workload/risorse | Check `workload.tags` e `capability_id` in C01–C20 | Sì | CI + Azure Policy + Kubecost |
| `FIN-002` | `budget_code` approvato e non scaduto per ambienti prod | Check budget + scadenza | Sì | CI + AI Gateway |
| `RES-001` | Tier, SLO, RTO/RPO e DR test dichiarati per Tier 0/1 | Campi `resilience.*` | Sì | CI + review Tier 3 |
| `RES-002` | Tier 0 con fallback di degrado e circuit breaker documentati | Campi `resilience.fallback`, `circuit_breaker` | Sì | CI + design review |
| `AI-001` | Use case AI registrato e classificato (R1–R3; R0/R4 vietati) | `ai.use_case_id`, `ai.risk_tier` | Sì | CI + AI Gateway + AI registry |
| `AI-002` | Modello in allowlist e versione pinnata | `ai.model_id`, `ai.model_version`, `provider_allowlisted` | Sì | AI Gateway + CI |
| `AI-003` | Residenza EU, nessun training provider su dati Ferrium | `ai.eu_residency`, `ai.training_on_ferrium_data` | Sì | AI Gateway + DPA |
| `AI-004` | Budget token, quota e kill switch configurati | `ai.token_budget_eur > 0`, `ai.kill_switch` | Sì | AI Gateway + CI |
| `AI-005` | Eval suite e human oversight per R2/R3; FRIA per R3; DPIA se PII | `ai.eval_suite`, `ai.human_oversight`, `ai.fria_ref`, `ai.dpia_ref` | Sì | CI + AI Governance |
| `LEG-001` | Freeze nuovi moduli su `FREIGHT-ONE` A01 (solo fix critici/migrazione) | `legacy.new_module_on_a01 == false` | Sì | CI + change management |
| `REV-001` | Decisione trasversale senza ADR non approvabile | `workload.change_type == "cross_cutting"` → `adr.path` | Sì | CI + review |

I guardrail sono implementati in [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego) e testati in [`policies/architecture_guardrails_test.rego`](../policies/architecture_guardrails_test.rego). I controlli `FIN-001` includono anche la validazione dell'elenco di tag in [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml).

### 5.2 Come eseguire i controlli

```bash
# Test delle policy (richiede OPA, oppure usa il binario scaricato in CI)
opa test policies -v

# Valutazione di una richiesta (esempio: input JSON derivato dal YAML)
conftest test --policy policies --input request.json
# oppure senza Conftest:
opa eval --data policies --input request.json "data.ferrium.guardrails.deny"

# Validazione complessiva del repository (struttura, link, CSV, XML, policy)
python scripts/validate_repo.py
```

In CI GitHub Actions (`.github/workflows/ci.yml`): `opa test` sul set di policy, validazione del repository, build del portale statico e smoke test del container. La pipeline di ogni servizio può importare la stessa cartella `policies/` via Rego o consumare l'endpoint di policy; le modifiche ai guardrail richiedono una PR approvata da Security/Architecture.

### 5.3 Cosa succede in caso di violazione

| Violazione | Effetto immediato | Azione |
|---|---|---|
| Guardrail bloccante in PR | Merge bloccato; la richiesta non entra in review | Il team corregge o chiede un waiver (se derogabile) |
| Guardrail bloccante in deploy (admission/Azure Policy) | Deploy in produzione respinto; risorsa in quarantena logica | Rimediare o escalation a Platform Engineering |
| Guardrail bloccante su AI Gateway | Richiesta rifiutata (HTTP 403 con `problem+json` e ID policy) | Correggere configurazione/registro use case |
| Warning non bloccante | Evidenza nel report; possibile condizione | Correggere entro la scadenza o accettare come debito tracciato |
| Ripetizione dello stesso warning in 2 sprint | Diventa condizione e viene incluso nel backlog del team | Review successiva verifica la chiusura |

---

## 6. Waiver ed eccezioni

Un waiver è una deviazione **motivata, temporanea, visibile e compensata** da un guardrail. Non è un modo per evitare la sicurezza o la conformità.

### 6.1 Regole

| Regola | Dettaglio |
|---|---|
| **Non derogabili** | `AI-001` (uso vietato/R0/R4), `AI-003` training provider su dati Ferrium, `SEC-002` segreti nel codice, `SEC-001` autenticazione su API prod, residenza UE per dati personali, `LEG-001` nuovi moduli sul monolite |
| **Durata** | Massimo **90 giorni**; `renewalAllowed: false` in [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml). Nessun rinnovo automatico né proroga *in-place*: qualsiasi estensione richiede approvazione del tier superiore, piano di rimozione e un **nuovo waiver datato** che sostituisce il precedente; oltre → richiesta respinta |
| **Contenuto minimo** | Guardrail, motivazione, rischio, compensazione, owner, data di scadenza, evidenza |
| **Approvazione** | Tier 1: Head of Architecture; Tier 2: ARB delegate + Security (se sicurezza); Tier 3: ARB; sempre con registrazione |
| **Scadenza** | Alla scadenza il waiver si chiude automaticamente; se il controllo torna rosso la pipeline/risorsa viene bloccata. Nessun rinnovo automatico. |
| **Visibilità** | Elenco pubblico interno aggiornato; conteggio waiver scaduti e attivi nel QBR CTO/CFO; audit semestrale |
| **Divieto** | Nessun waiver silenzioso, verbale o senza scadenza. Nessun waiver per guardrail non derogabili. |

### 6.2 Formato del waiver

```yaml
waiver_id: W-2027-014
guardrail_id: RES-002
service: legacy-billing-adapter
requested_by: finance-systems-team
owner: head-of-architecture
justification: "Adapter temporaneo verso il monolite fino al decommissioning Q4 2028"
compensating_controls:
  - "Circuit breaker e timeout 3s sul proxy strangler"
  - "Monitoraggio error rate e alert SEV-2"
  - "Nessuna modifica di schema senza parallel run"
expires_on: 2027-09-30
status: approved
approved_by: architecture-review-board
```

> Il registro dei waiver è il file [`governance/waiver-register.yaml`](../governance/waiver-register.yaml) in questo repository. `scripts/validate_repo.py` verifica che ogni waiver attivo abbia scadenza ≤ 90 giorni, owner, compensazioni e che nessun waiver risulti scaduto; in CI la pipeline di governance fallisce se un waiver oltrepassa la data di scadenza o tenta un rinnovo automatico (`renewalAllowed: false`).

---

## 7. ADR e Architecture Contract

### 7.1 ADR

Un **Architecture Decision Record** è obbligatorio quando la decisione:

- introduce o cambia uno standard (API, eventi, identità, dati, osservabilità, AI);
- seleziona/elimina un fornitore o piattaforma con costo > €50k/anno o lock-in pluriennale;
- cambia un principio o un guardrail;
- ha impatto su più domini o su un Tier 0;
- deroga a un ADR esistente.

Flusso: bozza (`proposed`) → discussione nella PR/issue → approvazione ARB (o AI Governance Committee per ADR AI) → `accepted` → eventuale `superseded` con nuovo ADR che linka il precedente. Gli ADR accettati non si modificano nei fatti: si sostituiscono. Template: [`templates/adr-template.md`](../templates/adr-template.md). Indice e stato: [`adr/README.md`](../adr/README.md).

### 7.2 Architecture Contract

Per ogni servizio/API/data product approvato, l'**Architecture Contract** (template [`templates/architecture-contract.md`](../templates/architecture-contract.md)) dichiara:

- identità del servizio, owner, dominio, capability, tier;
- API/eventi esposti e consumati, standard applicati, versionamento e deprecation;
- dati posseduti, classificazione, residenza, retention, DPI/DPIA se applicabile;
- SLO, RTO/RPO, strategia di degrado, dipendenze critiche;
- costo, budget code, tag FinOps e unit economics;
- guardrail e waiver attivi;
- condizioni di review e data di rivalidazione.

Il contratto è parte del catalogo dei servizi; un servizio senza contratto valido non può passare in produzione (guardrail `REV-001`/`API-003`). La verifica di conformità avviene in CI e nei controlli trimestrali.

---

## 8. Metriche di governance

| Metrica | Definizione | Target 2027 | Target 2028 | Fonte |
|---|---|---:|---:|---|
| **Auto-approval rate** | PR/cambi approvati da Tier 0 / totale cambi | ≥60% | ≥70% | CI + registro review |
| **Review lead time mediano** | Dalla completezza alla decisione | ≤3 gg | ≤2 gg | Registro review |
| **SLA compliance** | Richieste decise entro lo SLA del tier | ≥90% | ≥95% | Registro review |
| **Guardrail pass rate** | Pipeline verdi al primo tentativo | ≥75% | ≥85% | CI |
| **ADR coverage** | Decisioni trasversali con ADR approvato | 100% | 100% | Registro ADR |
| **Contract coverage** | Servizi in produzione con Architecture Contract valido | 100% (nuovi) | 100% | Catalogo servizi |
| **Waiver attivi** | Waiver aperti con scadenza futura | ≤8 | ≤5 | Registro waiver |
| **Waiver scaduti** | Waiver oltre la data di scadenza | **0** | **0** | Registro waiver |
| **Waiver non derogabili richiesti** | Richieste su guardrail non derogabili | **0** | **0** | Registro waiver |
| **Time to platform** | Da richiesta a primo deploy conforme | ≤5 gg | ≤3 gg | Catalogo + CI |
| **Costo evitato da design review** | Spese/costruzioni evitate grazie a review | ≥€1,5M | ≥€1,5M | FinOps + ARO |
| **Backlog review > SLA** | Richieste aperte oltre lo SLA | 0 | 0 | Dashboard ARO |

**Cadenza di governo:** dashboard aggiornata automaticamente; revisione mensile ARO/Head of Architecture; ARB bisettimanale; QBR trimestrale con CTO/CFO su KPI, waiver, costi e benefici; audit interno semestrale su un campione di decisioni e waiver; revisione annuale delle policy e dei tier.

---

## 9. Anti-pattern e rimedi

| Anti-pattern | Sintomo | Rimedio |
|---|---|---|
| **Architecture Board come collo di bottiglia** | Coda di settimane, decisioni in ritardo | Tiering automatico, SLA, delega ai domain architect, de-escalation |
| **Policy non versionate** | Guardrail scritti in slide o email | Tutto in `policies/` con test e PR; il portale mostra la versione |
| **Waiver eterni** | Deroghe senza scadenza o rinnovi taciti | Scadenza massima 90 giorni, blocco automatico, dashboard |
| **Review senza dati** | Discussioni di opinioni, nessun costo/SLO | Template obbligatorio con unit economics e SLO; senza dati si rinvia |
| **Governance solo su nuovi progetti** | Il legacy non viene mai rivisto | Il perimetro APM include A01–A30; review a campione su rinnovi e contratti |
| **Doppio binario security/FinOps** | Richieste duplicate e attriti | Un solo intake; i pareri sono parallelizzati dentro lo stesso SLA |
| **Eccesso di ADR** | Documenti per ogni variabile | ADR solo per decisioni strutturali; le altre nel decision record della review |

---

## 10. Collegamenti

- Architettura target e principi → [`03-target-architecture.md`](03-target-architecture.md)
- FinOps e AI Governance → [`04-finops-ai-governance.md`](04-finops-ai-governance.md)
- Roadmap e gate di finanziamento → [`05-roadmap-phases.md`](05-roadmap-phases.md)
- ADR di governance → [`adr/0008-lightweight-architecture-review.md`](../adr/0008-lightweight-architecture-review.md)
- Policy as code → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego)
- Template → [`templates/architecture-review-request.yaml`](../templates/architecture-review-request.yaml), [`templates/architecture-contract.md`](../templates/architecture-contract.md)
- Issue template → [`.github/ISSUE_TEMPLATE/architecture-review.yml`](../.github/ISSUE_TEMPLATE/architecture-review.yml)
