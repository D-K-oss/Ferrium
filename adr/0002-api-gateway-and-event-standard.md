# ADR-0002 — API & Event Gateway standard: Kong + Azure Event Hubs + managed EDI

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO, CIO, CISO, Head of Platform Engineering, Head of Architecture, Procurement |
| **Capacità impattate** | C18 (abilitante), C01–C20 (esposizione API/eventi) |
| **Applicazioni / servizi** | A23 Legacy ESB, A24 Kong Gateway, A28 EDI Gateway, S1–S8, Event Backbone |
| **ADR collegati** | [ADR-0003](0003-cloud-provider-eu-landing-zone.md), [ADR-0006](0006-strangler-composable-core.md), [ADR-0005](0005-lakehouse-data-products.md) |

---

## 1. Contesto

L'integrazione di Ferrium è oggi un collo di bottiglia:

- **A23 Legacy ESB (IBM IIB)** è end-of-life, costa **€2,8M/anno** e concentra 36 flussi point-to-point con logica di trasformazione proprietaria difficile da testare.
- **A24 Kong API Gateway** esiste ma è sotto-utilizzato (€0,5M/anno), senza standard di autenticazione, versionamento o catalogo.
- **A28 EDI Gateway** gestisce EDI/AS2/EDIFACT con codice custom (€1,5M/anno), con onboarding partner lento.
- Il lead time medio per una nuova integrazione è di **6 giorni**; non esiste uno standard per gli eventi di dominio, né replay/DLQ.
- Il target composable richiede **API sincrone** per le richieste in tempo reale e **eventi asincroni** per visibilità, notifiche, CDC e lakehouse. Scegliere due standard separati senza un piano comune creerebbe un nuovo sprawl.

## 2. Driver della decisione

1. **Ritirare il più possibile l'ESB** senza un big-bang: riduzione di costo e rischio.
2. **Standard unici e pubblici:** OpenAPI 3.1, AsyncAPI 3.0, CloudEvents 1.0, OAuth 2.1, Kafka API.
3. **Disponibilità e sicurezza:** HA multi-zona, rate limiting, WAF, mTLS, audit, integrazione con Entra ID/External ID.
4. **Time-to-integration:** ridurre il lead time da 6 giorni a <1 giorno con self-service e catalogo.
5. **Commerciabilità:** managed EDI per i partner B2B, senza costruire un prodotto EDI interno.
6. **Costo e ritorno:** abbattere i costi di licenza/manutenzione di ESB e gateway legacy mantenendo il controllo dei costi variabili.

## 3. Opzioni valutate

| Opzione | Descrizione | Costo run annuo (stima) | Valutazione |
|---|---|---:|---|
| **A — Upgrade ESB** | Rinnovare IBM IIB/ACE e aggiungere un gateway REST | ~€4,2M | Lock-in, competenze in via di estinzione, licenze elevate; non risolve eventi e self-service |
| **B — Solo API gateway** | Kong per tutte le integrazioni sincrone, eventi via code application-specifiche | ~€2,5M | Semplice ma non standardizza eventi, CDC, replay e data pipeline; ripropone accoppiamento e batch |
| **C — Kong + Event Hubs + managed EDI (scelta)** | Kong Gateway Enterprise su AKS (edge/API + AI proxy), Azure Event Hubs con Kafka API e schema registry, managed EDI per AS2/EDIFACT, adapter standard | **€2,6M** (Kong €1,7M + managed EDI €0,9M; ESB a zero) | Standard aperti, ritiro ESB, event backbone gestito, time-to-value alto; richiede platform team e governance contratti |
| **D — Service mesh only** | Istio/Linkerd tra servizi, gateway minimale per esterno | ~€1,8M | Ottimo east-west, ma non risolve API management, identità clienti, quota, monetizzazione e EDI; costo operativo alto |

## 4. Decisione

Si adotta un **unico ingresso nord-sud** e un **event backbone gestito**:

1. **Kong Gateway Enterprise su AKS** (aggiornamento di A24):
   - ingress delle API sincrone, OAuth 2.1/OIDC con Entra ID/External ID, mTLS per partner, rate limiting, WAF, trasformazione minimale, versionamento e deprecation;
   - **Kong AI Gateway** come proxy centrale per le chiamate AI: allowlist modelli, routing, token budget, DLP, log redatto e kill switch (vedi [ADR-0004](0004-ai-token-guardrails.md));
   - Kong non contiene logica di business né orchestrazione: solo policy di ingresso.
2. **Azure Event Hubs con Kafka API** come backbone eventi:
   - eventi di dominio in **CloudEvents 1.0**, schema registry con compatibilità `BACKWARD_TRANSITIVE`, DLQ, replay e partizionamento per chiave di dominio;
   - CDC dal monolite via Debezium e **transactional outbox** per i nuovi servizi; nessun dual-write.
3. **Managed EDI/B2B** al posto di A28: AS2, EDIFACT, onboarding partner, mappatura e osservabilità; le API partner sono esposte da Kong con contratti OpenAPI.
4. **Standard obbligatorio:** ogni API/evento ha contratto in catalogo, owner, SLO, tier, deprecation policy e versionamento (guardrail `API-001`–`API-003`, `SEC-001`).

## 5. Conseguenze

### Positive

- **Ritiro dell'ESB** e consolidamento di gateway ed EDI: run-rate integrato da **€4,8M** (A23 €2,8M + A24 €0,5M + A28 €1,5M) a **€2,6M** (Kong €1,7M + EDI €0,9M), con un risparmio netto di **€2,2M/anno** (€1,6M su gateway/ESB + €0,6M su managed EDI).
- **Lead time integrazione** da 6 giorni a <1 giorno grazie a catalogo, template e onboarding self-service.
- Un solo modello di autenticazione e osservabilità per API ed eventi; minor superficie di attacco.
- Eventi standardizzati pronti per lakehouse, notifiche, tracking e AI (data product e CDC).
- Il managed EDI trasferisce a un fornitore specializzato la complessità AS2/EDIFACT, mantenendo il controllo su API e dati.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Due stili di integrazione (sync API + async eventi) aumentano la complessità per i team | Medio | Linee guida e template (OpenAPI/AsyncAPI), platform team come prodotto interno, esempi e training; regola "sync solo quando serve" |
| Event Hubs con Kafka API non espone tutte le funzionalità di un cluster Kafka completo (es. alcune feature di stream processing) | Basso/Medio | Usare Event Hubs per backbone e Databricks/Spark Structured Streaming per le trasformazioni; nessuna dipendenza da API Kafka non supportate |
| Costo licenze Kong Enterprise e managed EDI variabile per volumi/partner | Medio | Budget e alert FinOps, revisione annuale, clausole exit, benchmark di mercato; monitoraggio costo per 1.000 chiamate |
| Dipendenza da un fornitore per EDI | Medio | Export dei mapping e degli accordi partner, clausole di portabilità, piano fallback |
| Curva di apprendimento per team legacy | Medio | Centro di eccellenza Platform, pair programming, formazione, osservabilità condivisa |

## 6. Ritorno economico

| Voce (€M/anno) | As-is | Target | Delta |
|---|---:|---:|---:|
| A23 Legacy ESB | 2,80 | 0,00 | −2,80 |
| A24 Kong Gateway | 0,50 | 1,70 | +1,20 |
| A28 EDI Gateway | 1,50 | 0,90 | −0,60 |
| **Totale perimetro integrazione** | **4,80** | **2,60** | **−2,20** |

- **Beneficio run-rate netto:** **€2,2M/anno**, di cui **€1,6M/anno** dal consolidamento gateway/ESB (A23−A24) e **€0,6M/anno** dal managed EDI (A28). Il caso base APM include l'intero €2,2M nel risparmio di €19,82M.
- **One-off:** A23 €1,5M + A24 €0,7M + A28 €0,7M = **€2,9M**; payback semplice ~16 mesi sul perimetro integrazione.
- **Benefici non monetizzati nel caso base:** riduzione del lead time integrazione (−83%), minore errore di integrazione, time-to-revenue per nuovi clienti/partner, base per data product e AI.

## 7. Guardrail e implementazione

| Guardrail | Implementazione | Evidenza |
|---|---|---|
| `API-001` | Contratti OpenAPI/AsyncAPI versionati nel catalogo; lint in CI | Catalogo, pipeline Spectral |
| `API-002` | Nessun accesso diretto a DB tra domini; integrazione solo API/eventi | Review + scansione dipendenze |
| `API-003` | Owner, tier, SLO e deprecation policy per ogni API | Scheda servizio, dashboard |
| `SEC-001` | OAuth 2.1/OIDC o mTLS su API esposte; nessuna API key statica | Configurazione Kong, test di sicurezza |
| `SEC-002` | Segreti in Key Vault; mTLS con certificati ruotati | Secret scanning, audit |
| `RES-001` | Tier 0/1 con SLO, RTO/RPO e DR testati | Dashboard SLO, DR game day |
| `AI-004` | Kong AI Gateway applica budget, quota e kill switch | Token ledger, test di blocco |
| `FIN-001` | Tag obbligatori su Kong, Event Hubs e risorse correlate | Azure Policy, FinOps report |

**Piano di adozione (2027):**

- **Q1:** upgrade Kong Enterprise su AKS con OIDC, WAF, rate limiting e catalogo; Event Hubs + schema registry in produzione; 3 API pilota; strangler proxy verso A01; on-boarding del managed EDI.
- **Q2:** migrazione dei primi 8 flussi ESB critici; standard CloudEvents e outbox; dismissione delle code point-to-point.
- **Q3–Q4:** migrazione restante dell'ESB, spegnimento A23, migrazione partner EDI, chiusura A28 legacy, oltre 70% del traffico ordini/billing su API/eventi native.

**Regola di migrazione:** ogni flusso viene migrato con parallel run e riconciliazione; nessun big-bang; nessun nuovo flusso point-to-point è approvato dopo Q1 2027 (guardrail `API-002`).

## 8. Trigger di rivalutazione

- Costo annuo di Kong/Event Hubs/EDI >120% del budget per due trimestri consecutivi.
- Latenza p95 delle API Tier 0 >400 ms o error rate >0,5% attribuibile al gateway per 2 settimane.
- Limitazioni tecniche di Event Hubs Kafka API che richiedano funzionalità non disponibili (es. transazioni Kafka lato broker, stream processing nativo).
- Cambio di pricing/condizioni di Kong o del fornitore EDI >20%.
- Nuovi requisiti regolatori su residenza/event store o necessità di eventi cross-region.
- Fallimento del piano di uscita dal managed EDI (export mapping e portabilità).

## 9. Collegamenti

- Architettura target, catalogo servizi e standard API/eventi → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md)
- APM A23, A24, A28 → [`docs/02-apm-rationalization.csv`](../docs/02-apm-rationalization.csv)
- Guardrail → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego)
- Diagramma di transizione → [`diagrams/migration-sequence.mmd`](../diagrams/migration-sequence.mmd)
- Indice ADR → [`adr/README.md`](README.md)
