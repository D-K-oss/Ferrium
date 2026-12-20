# ADR-0007 — FinOps: da centro di costo a showback e chargeback per capability e use case

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CFO (chair con CTO), CTO, Head of Platform Engineering, FinOps Lead, Head of Architecture, Procurement |
| **Capacità impattate** | C17, C18, C19, C20 e tutte le capability che consumano risorse cloud/AI |
| **Servizi / piattaforme** | FinOps Data Store, Azure Cost Management/FOCUS, Kubecost/OpenCost, AI Gateway Token Ledger, Azure Policy, service catalog |
| **ADR collegati** | [ADR-0003](0003-cloud-provider-eu-landing-zone.md), [ADR-0004](0004-ai-token-guardrails.md), [ADR-0005](0005-lakehouse-data-products.md) |

---

## 1. Contesto

Ferrium spende **€84,0M/anno** in tecnologia, di cui **€50,85M** nel perimetro applicativo APM e **€18,6M** in cloud/hosting. Oggi il costo è gestito come un **centro di costo unico**: i team di prodotto non vedono il costo delle proprie scelte, i costi cloud condivisi (gateway, eventi, osservabilità, sicurezza) non sono attribuiti, i token AI sono pagati direttamente dai piloti e non esistono unit economics per servizio o use case.

I dati di baseline sono frammentati: copertura dei tag ~55%, spesa non allocata ~18%, ambienti non-prod idle ~22%, copertura commitment ~20%, previsione con varianza ±16%. Con l'adozione di AI (spesa prevista €1,2M → €3,4M) e di un'architettura a piattaforma, il rischio è che il costo variabile cresca più del valore e che i benefici del programma (€19,82M/anno) non siano attribuiti né sostenuti.

## 2. Driver della decisione

1. **Trasparenza e responsabilità:** ogni euro di cloud, API, dati e token AI deve essere attribuito a capability, team, servizio e use case.
2. **Decisioni consapevoli:** i team devono vedere il costo e l'unit economics prima di scegliere capacità o modelli.
3. **Budget e controllo:** budget per servizio/use case, soglie di allerta, blocchi automatici e anomalie.
4. **Benefici verificabili:** il business case deve essere misurato mensilmente, non solo dichiarato a inizio programma.
5. **Conformità e contabilità:** allocazione chiara, nessun markup, tracciabilità per Finance, supporto al chargeback gestionale dal 2027.
6. **Sostenibilità operativa:** evitare un nuovo apparato burocratico; l'allocazione è automatizzata dalle piattaforme e dai tag.

## 3. Opzioni valutate

| Opzione | Descrizione | Costo operativo (stima) | Valutazione |
|---|---|---:|---|
| **A — Status quo** | Centro di costo unico, report annuale, nessuna attribuzione | ~€0 | Nessun incentivo all'efficienza; benefici non misurabili; spesa AI non controllata; rischio di sforamenti |
| **B — Showback puro** | Report per team/servizio senza addebito | ~€0,1M/anno | Migliora la consapevolezza ma non cambia i comportamenti né i budget; adatto solo come fase transitoria |
| **C — Showback → chargeback progressivo (scelta)** | Tagging obbligatorio, FOCUS, allocazione diretta e pool condivisi, Kubecost/OpenCost, token ledger, budget e anomalie; showback 2027, chargeback pilota Q3–Q4 2027, completo 2028 | **~€0,15M/anno** (0,5 FTE FinOps + tooling) | Cambia i comportamenti, rende i benefici verificabili, protegge il caso base; richiede regole chiare e gestione dei contenziosi |
| **D — Chargeback completo dal Day 1** | Addebito immediato di tutto ai cost center, senza fase di showback | ~€0,2M/anno | Rischio di conflitti, dati di allocazione immaturi, shadow IT e comportamenti elusivi; non realistico nel 2027 |

## 4. Decisione

Si adotta un modello **FinOps end-to-end** con implementazione progressiva:

1. **Metering e standard:** raccolta dei costi da Azure Cost Management, export nel formato **FOCUS**, metering API/eventi da Kong e log di consumo token dall'AI Gateway; integrazione in un **FinOps Data Store** con attribuzione per `cost_center`, `capability_id`, `product_team`, `service`, `environment`, `owner`, `data_classification`, `budget_code` e `ai_use_case`.
2. **Tagging obbligatorio:** gli **8 tag** di [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml) sono obbligatori su ogni risorsa; Azure Policy blocca la creazione di risorse non conformi; i workload AKS ereditano i tag tramite label/namespace; l'AI Gateway rifiuta richieste senza `ai_use_case`, budget e JWT validi.
3. **Regole di allocazione:**
   - costi diretti (~64%): attribuzione diretta a cost center/capability/servizio/use case;
   - pool condivisi (~36%): API & Event Platform, osservabilità, data platform, rete/sicurezza, con driver oggettivi pubblicati ogni trimestre (chiamate API, eventi, volume telemetria, consumo data product, endpoint/data transfer) e **senza markup**;
   - costi corporate non attribuibili: budget centrale IT per testate/cost center.
4. **Fasi:**
   - **Showback trasparente (Q1–Q2 2027):** dashboard per team/servizio/capability/use case con costo, budget e unit economics; niente addebiti; i team correggono volontariamente.
   - **Chargeback pilota (Q3–Q4 2027):** addebito gestionale ai cost center per costi diretti e pool condivisi; token AI addebitati all'owner del use case.
   - **Chargeback completo (2028):** 100% della spesa tecnologica allocata; varianza e azioni di ottimizzazione nei QBR; nessun nuovo servizio/use case senza budget.
5. **Budget e anomalie:**
   - soft alert all'80% del budget mensile, hard cap al 100% con blocco automatico delle nuove richieste non critiche;
   - anomalia: spesa giornaliera >20% sopra la media 7 giorni e >€1.500/giorno; token >25% sopra la media 7 giorni e >€200/giorno; notifica a FinOps e owner entro 1 ora;
   - override solo per use case safety-critical o Tier 0, con approvazione congiunta Product Owner + FinOps Lead, scadenza massima 7 giorni e registrazione.
6. **Ottimizzazione:** commitment/savings plan su baseline stabile, right-sizing, spot per batch, storage lifecycle, spegnimento di ambienti non-prod, model routing/caching. Ogni leva ha un owner e una metrica.

## 5. Conseguenze

### Positive

- **Attribuzione quasi totale:** tag coverage ≥98% e spesa non allocata <1% entro il 2028.
- **Unit economics per tutti:** costo per spedizione (€0,82 → €0,46), costo per 1.000 chiamate API, costo per data product, costo per documento/ticket.
- **Benefici del programma misurabili mensilmente** e riconciliati con il business case: run-rate saving, cloud/hosting, spesa AI, costi evitati.
- **Protezione dei risparmi:** abilita la riduzione cloud di €3,7M/anno (ADR-0003) e rende sostenibili i €2,0M di costi AI evitati (ADR-0004).
- **Comportamenti virtuosi:** i team vedono il costo delle proprie scelte e possono agire con self-service; budgeting più realistico.
- **Prevedibilità:** varianza forecast da ±16% a ±5%; commitment coverage dal 20% al 70%.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Costo e sforzo amministrativo del chargeback | Medio | Automazione (FOCUS, Kubecost, tag policy), no markup, report standard, FinOps clinic mensile |
| Contenziosi sull'allocazione dei costi condivisi | Medio | Regole e driver pubblicati, revisione trimestrale, soglia di ricorso e arbitraggio FinOps/Architecture |
| Rischio che il chargeback spinga i team a comportamenti elusivi (shadow IT, sotto-utilizzo) | Medio | Showback prima del chargeback, budget flessibile per innovazione, approvazione rapida, nessuna penalità per sperimentazioni in sandbox |
| Qualità dei dati di allocazione dipende dai tag | Alto | Azure Policy, CI guardrail `FIN-001`, eredità tag su AKS, audit mensile, remedation automatica |
| Costo di tooling e personale FinOps | Basso | ~€0,15M/anno coperto da meno dello 0,1% della spesa; ampiamente giustificato dalle leve di risparmio |
| Possibile percezione di "burocrazia" sui budget AI | Basso/Medio | Self-service per R1 con budget pre-approvato, chiarezza su hard cap e override per safety-critical |

## 6. Ritorno economico

| Voce | As-is | Target 2028 | Effetto |
|---|---:|---:|---:|
| Tag coverage | ~55% | ≥98% | Abilita allocazione |
| Spesa non allocata | ~18% | <1% | Quasi totale attribuzione |
| Idle non-prod | ~22% | <5% | −€0,4–0,6M/anno di spreco evitato |
| Commitment coverage | ~20% | 70% | Riduzione 10–18% sul compute coperto |
| Varianza forecast | ±16% | ±5% | Budget più affidabili |
| Vendita cloud/hosting (riferimento) | €18,6M | €14,9M | −€3,7M/anno (abilitato anche da consolidamento/right-sizing) |
| Costi AI evitati (3 anni) | — | €2,0M cumulati | Protetti da token ledger, budget e model routing |
| Costo operativo FinOps | — | ~€0,15M/anno | 0,5 FTE + tooling |

- **Giustificazione economica:** anche considerando solo una parte dei benefici (es. 1% di spesa cloud evitata = €0,186M/anno), il costo operativo di ~€0,15M/anno è coperto; il modello abilita inoltre i benefici di più ampia scala (€3,7M cloud, €2,0M AI) e rende il business case verificabile.
- **Nessun doppio conteggio:** i risparmi cloud e AI sono già inclusi (cloud) o non inclusi (AI, upside) nel business case APM; il valore di ADR-0007 è l'abilitazione e la protezione di quei benefici, non un ulteriore risparmio sommabile.
- **Sensibilità:** se la copertura dei tag non raggiunge gli obiettivi, il chargeback slitta di un trimestre e si mantiene lo showback; il budget di programma non cambia.

## 7. Guardrail e implementazione

| Guardrail | Regola | Enforcement | Evidenza |
|---|---|---|---|
| `FIN-001` | 8 tag obbligatori; `capability_id` in C01–C20 | Azure Policy, CI (`architecture-guardrails.rego`), Kubecost | Report copertura tag, audit |
| `FIN-002` | `budget_code` valido e non scaduto per ogni workload/use case in produzione | Pipeline deploy, AI Gateway | Budget ledger, log deploy |
| `AI-004` | Budget token, quota e kill switch per ogni use case AI | AI Gateway | Token ledger, report mensile |
| `AI-003` | DLP e residenza UE prima dell'invio al provider | AI Gateway | Report DLP, DPA |
| `DATA-001` | Classificazione e retention per i dataset | Catalogo dati | Audit catalog |

**Politica di tagging (estratto):** fonte completa in [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml). I tag obbligatori sono `cost_center`, `capability_id`, `product_team`, `service`, `environment`, `owner`, `data_classification`, `budget_code`; per l'AI si aggiungono `ai_use_case`, `model_id`, `model_version`.

**Piano di adozione:**

- **Q1 2027:** Azure Policy e tagging policy; export FOCUS; dashboard showback #1; baseline unit economics; AI Gateway token ledger.
- **Q2 2027:** showback su tutti i servizi Wave 1; anomaly detection; prima review FinOps mensile; budget per use case AI.
- **Q3–Q4 2027:** chargeback pilota su costi diretti + pool condivisi; commitment; chargeback token AI; ottimizzazioni right-sizing e non-prod.
- **2028:** chargeback completo, forecast rolling e QBR con varianze e azioni; audit.

## 8. Trigger di rivalutazione

- Copertura tag <95% o spesa non allocata >3% per due mesi consecutivi.
- Varianza forecast >10% per due trimestri o >15% in un trimestre.
- Contenziosi di chargeback >5% dei costi addebitati o >3 ricorsi ricorrenti al mese.
- Aumento del costo operativo FinOps >€0,25M/anno o tooling non più giustificato.
- Cambio del perimetro societario (M&A, nuove business unit) o nuovo modello di servizi condivisi.
- Introduzione di nuova normativa o standard contabile che richieda criteri di allocazione diversi.

## 9. Collegamenti

- FinOps e AI Governance (modello operativo completo) → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- Policy di tagging → [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml)
- Guardrail `FIN-001`/`FIN-002` → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego)
- ADR cloud e AI → [ADR-0003](0003-cloud-provider-eu-landing-zone.md), [ADR-0004](0004-ai-token-guardrails.md)
- Indice ADR → [`adr/README.md`](README.md)
