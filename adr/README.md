# Architecture Decision Records (ADR) — Ferrium

Questo registro raccoglie le decisioni architetturali strutturali del programma di modernizzazione di Ferrium Logistics S.p.A. Ogni ADR è immutabile nei fatti: quando una decisione cambia, viene sostituita da un nuovo ADR che linka il precedente (`superseded`).

**Formato:** [Micheal Nygard-style ADR](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) adattato con **ritorno economico**, **trade-off**, **guardrail** e **trigger di rivalutazione**.  
**Template:** [`templates/adr-template.md`](../templates/adr-template.md)  
**Processo di approvazione:** [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md) §7  
**Fase TOGAF:** E (Opportunities & Solutions), G (Implementation Governance), H (Architecture Change Management)

---

## Indice delle decisioni

| ID | Decisione | Stato | Data | Esito sintetico | Ritorno economico | File |
|---|---|---|---|---|---|---|
| **ADR-0001** | Buy vs Build per identità clienti, partner e workforce | Accettato | 2026-12-18 | **Buy**: Entra ID + Entra External ID | **−€2,2M TCO 5 anni** vs build; −9 mesi time-to-market | [`0001-buy-vs-build-customer-identity.md`](0001-buy-vs-build-customer-identity.md) |
| **ADR-0002** | API & Event Gateway standard | Accettato | 2026-12-18 | **Kong Gateway Enterprise + Azure Event Hubs (Kafka API) + managed EDI**; ritiro ESB | **−€2,2M/anno** sul perimetro integrazione (€1,6M gateway/ESB + €0,6M EDI); one-off €2,9M; lead time integrazione 6 gg → <1 g | [`0002-api-gateway-and-event-standard.md`](0002-api-gateway-and-event-standard.md) |
| **ADR-0003** | Cloud provider e landing zone EU | Accettato | 2026-12-18 | **Azure EU**: Italy North primaria, Sweden Central DR, landing zone IaC | **−€3,7M/anno** cloud/hosting (−20%); run cloud/hosting €18,6M → €14,9M | [`0003-cloud-provider-eu-landing-zone.md`](0003-cloud-provider-eu-landing-zone.md) |
| **ADR-0004** | Guardrail AI e token | Accettato | 2026-12-18 | **AI Gateway centrale + Token Ledger + governance R1–R3** | **€2,0M** di costi AI/token evitati in 3 anni vs non governato (non nel NPV base); DocsAI −72% (€13.680 → €3.827/anno) | [`0004-ai-token-guardrails.md`](0004-ai-token-guardrails.md) |
| **ADR-0005** | Lakehouse e data product | Accettato | 2026-12-18 | **Azure Databricks + Delta Lake + Unity Catalog**, medallion e data product di dominio | **−€3,1M/anno** su EDW+ETL; one-off €3,15M; payback ~12 mesi; time-to-data 24h → <15 min | [`0005-lakehouse-data-products.md`](0005-lakehouse-data-products.md) |
| **ADR-0006** | Strangler Fig e core composable | Accettato | 2026-12-18 | **8 servizi di dominio** (S1–S8), strangler proxy/ACL/CDC/outbox; A01 spento Q4 2028 | **−€4,6M/anno** su A01 (€9,8M → €5,2M); one-off €6,8M; payback ~18 mesi; rewrite ~€38M evitato | [`0006-strangler-composable-core.md`](0006-strangler-composable-core.md) |
| **ADR-0007** | FinOps showback → chargeback | Accettato | 2026-12-18 | **Tagging obbligatorio, FOCUS, allocazione diretta + pool, showback 2027 → chargeback 2028** | Abilita **€3,7M/anno** cloud e protegge **€2,0M** AI evitati; costo ~€0,15M/anno; tag coverage ≥98%, forecast ±5% | [`0007-finops-showback-chargeback.md`](0007-finops-showback-chargeback.md) |
| **ADR-0008** | Architecture Review leggera | Accettato | 2026-12-18 | **Tiering per rischio + guardrail OPA/Conftest in CI + ADR/contract + waiver a scadenza** | **≥70%** auto-approvazioni; lead time review −60%+; costo ~€0,15M/anno; ≥€1,5M/anno spesa evitata target (upside) | [`0008-lightweight-architecture-review.md`](0008-lightweight-architecture-review.md) |

---

## Come leggere il ritorno economico (senza doppi conteggi)

I ritorni dei singoli ADR **non sono sommabili**: descrivono la stessa trasformazione da angolazioni diverse e confluiscono nel business case APM. La tabella seguente esplicita la relazione con il caso base:

| ADR | Ritorno dichiarato | Relazione con il business case APM |
|---|---|---|
| ADR-0001 | −€2,2M TCO 5 anni vs build | Beneficio proprio della scelta identità (TCO); non aggiunto al run-rate di €19,82M; il costo buy è nel run di piattaforma/servizi |
| ADR-0002 | €2,2M/anno (€1,6M gateway/ESB + €0,6M EDI) | **Incluso** nel run-rate APM: A23 (−€2,8M) + A24 (+€1,2M) + A28 (−€0,6M) |
| ADR-0003 | −€3,7M/anno cloud/hosting | **Incluso** nel run-rate APM e nel run target di €31,03M; one-off di landing zone nel programma |
| ADR-0004 | €2,0M costi AI evitati in 3 anni; DocsAI −72% | **Non incluso** nel run APM né nel NPV base: è upside; la spesa AI (€1,2M/€2,2M/€3,4M) è aggiuntiva |
| ADR-0005 | €3,1M/anno su EDW+ETL | **Incluso** nel run-rate APM: A21 (−€1,5M) + A22 (−€1,6M); A30 (−€0,35M) è contabilizzato nell'azione di consolidamento forecast |
| ADR-0006 | €4,6M/anno su A01 | **Incluso** nel run-rate APM (A01 da €9,8M a €5,2M); è la voce principale del programma |
| ADR-0007 | Abilita €3,7M/anno cloud e protegge €2,0M AI; costo ~€0,15M/anno | **Non aggiunge** un risparmio separato: abilita e protegge benefici già contati (cloud) o upside (AI) |
| ADR-0008 | ≥70% auto-approvazioni; ≥€1,5M/anno spesa evitata target; costo ~€0,15M/anno | Beneficio di velocità/controllo e spesa evitata **non inclusa** nel caso base (upside) |
| **Totale business case APM (run-rate a regime)** | **€19,82M/anno** (da €50,85M a €31,03M) | Riconciliato in [`docs/02-apm-rationalization.csv`](../docs/02-apm-rationalization.csv) e [`docs/02-apm-model.md`](../docs/02-apm-model.md) |

> **Regola:** un ADR che descrive un beneficio già incluso nel CSV APM non può essere sommato di nuovo al business case. I benefici "upside" (AI, governance, time-to-market, resilienza) sono indicati come tali e non concorrono al NPV base di +€32,38M a 5 anni.

---

## Stato e ciclo di vita

| Stato | Significato |
|---|---|
| **Proposed** | Bozza in discussione; non vincolante |
| **Accepted** | Approvato dall'ARB o dall'AI Governance Committee; vincolante per i nuovi cambiamenti |
| **Superseded by ADR-XXXX** | Sostituito da una nuova decisione; resta consultabile per storico |
| **Deprecated** | Non più applicabile, senza sostituto (es. ritiro di una tecnologia) |
| **Rejected** | Opzione valutata e scartata (può essere registrata come appendice di un ADR) |

**Obbligo di ADR:** la decisione introduce/cambia uno standard, seleziona o elimina un fornitore/piattaforma con costo >€50k/anno o lock-in pluriennale, cambia un principio o guardrail, ha impatto multi-dominio o su un Tier 0, deroga a un ADR esistente. Dettagli in [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md).

---

## Come proporre un nuovo ADR

1. **Aprire una bozza** copiando [`templates/adr-template.md`](../templates/adr-template.md) in `adr/NNNN-titolo-breve.md` (numerazione progressiva a 4 cifre).
2. **Compilare tutte le sezioni:** contesto, driver, opzioni (inclusa quella di non fare nulla), decisione, conseguenze positive/negative, trade-off, ritorno economico, guardrail, trigger di rivalutazione.
3. **Collegare i dati:** capacità C01–C20, applicazioni A01–A30, servizi S1–S8, guardrail impattati, ADR correlati.
4. **PR + label `adr`:** la CI valida formato e link; la proposta entra in review (Tier 3 ARB di norma; Tier 2 se non strutturale).
5. **Decisione e merge:** l'ARB approva, respinge o chiede modifiche; l'esito e la data vengono registrati; l'indice in questo file viene aggiornato.
6. **Comunicazione:** il nuovo ADR viene annunciato nel canale Architecture e nel QBR; i team aggiornano i contratti/servizi impattati.

---

## Trigger trasversali di rivalutazione

Oltre ai trigger specifici di ogni ADR, l'intero registro viene rivisto:

- **Annualmente** in occasione della revisione di policy e roadmap;
- in caso di **cambi normativi** rilevanti (EU AI Act, GDPR, NIS2, regole settoriali);
- in caso di **variazioni di costo** >15% o cambio di perimetro societario (M&A, nuove business unit);
- dopo **incidenti SEV-1** o audit che mettano in discussione un controllo;
- al completamento di ogni **gate di programma** (Gate 1–4) se emergono evidenze diverse dalle ipotesi.

---

## Collegamenti

- Governance e processo di review → [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md)
- Business case e APM → [`docs/02-apm-model.md`](../docs/02-apm-model.md), [`docs/02-apm-rationalization.csv`](../docs/02-apm-rationalization.csv)
- Architettura target → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md)
- FinOps e AI Governance → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- Roadmap → [`docs/05-roadmap-phases.md`](../docs/05-roadmap-phases.md)
- Template ADR → [`templates/adr-template.md`](../templates/adr-template.md)
