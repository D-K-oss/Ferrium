# Architecture Contract — [Nome servizio]

> **Quando si usa:** obbligatorio per ogni servizio, API, data product o use case AI che va in produzione (vedi [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md)). Il contratto è parte del catalogo dei servizi e viene verificato in CI e nella review.
> **Owner del documento:** Service Owner. **Ultima revisione:** YYYY-MM-DD. **Prossima revisione:** YYYY-MM-DD (max 12 mesi o cambio sostanziale).

---

## 1. Identità e ownership

| Campo | Valore |
|---|---|
| Nome servizio | `lastmile-svc` |
| Dominio / bounded context | Last Mile |
| Capability | `C05` |
| Tier di servizio | 1 |
| Service Owner | `team-lastmile@ferrium.example` |
| Product Owner | Nome / team |
| Tech Lead | Nome |
| Cost center / budget code | `CC-4200-LastMile` / `OPEX-2027-Q2-LM` |
| Ambiente/i | dev, staging, prod |
| Data di approvazione review | YYYY-MM-DD |
| Decision record / ADR | `AR-YYYY-NNN`, ADR-XXXX |

## 2. Responsabilità e confini

- **Cosa fa il servizio:** ...
- **Cosa non fa (non-goals):** ...
- **Dati posseduti (unico writer):** ...
- **Dati consumati da altri domini (sola lettura via API/eventi):** ...
- **Moduli/fornitori esterni:** ...

## 3. API ed eventi

| Tipo | Nome / rotta | Contratto | Versione | Autenticazione | Consumatori | SLO |
|---|---|---|---|---|---|---|
| REST | `POST /v1/deliveries` | `openapi/lastmile-v1.yaml` | v1 | OAuth 2.1 (`deliveries:write`) | Operations Console, Driver App | p95 ≤ 400 ms |
| Evento | `delivery.completed.v1` | `asyncapi/lastmile-events-v1.yaml` | v1 | mTLS / Kafka SASL | S7, S8, Lakehouse | ≤ 30 s end-to-end |
| Consumo | `order.confirmed.v1` | schema registry | v1 | Kafka | — | — |

**Standard applicati:** OpenAPI 3.1, AsyncAPI 3.0, CloudEvents 1.0, RFC 9457 (`application/problem+json`), idempotency key, OAuth 2.1/OIDC, W3C Trace Context.

**Deprecation:** finestra minima 6 mesi; header `Deprecation` e `Sunset`; comunicazione nel developer portal e piano di migrazione per i consumatori.

**Divieti:** nessuna chiamata diretta ai database di altri domini; nessuna logica di business nel gateway; nessuna API key statica.

## 4. Dati e privacy

| Campo | Valore |
|---|---|
| Classificazione | confidential |
| Residenza | UE — `eu-italynorth`; DR `eu-swedencentral` |
| Cifratura | at rest (CMK se Tier 0) / in transit TLS 1.3 |
| Dati personali | Sì/No; categorie: ... |
| Base giuridica / DPIA | ... |
| Retention | 365 giorni; backup 35 giorni; log 30 giorni (AI: redatti) |
| Data product | `shipment_events_360` — owner `data-lastmile@ferrium.example`; freschezza ≤15 min; quality check ... |
| DLP / mascheramento | ... |
| Accesso ai dati | via API/eventi; Unity Catalog per analytics; nessun accesso diretto ai DB |

## 5. SLO, resilienza e operazioni

| Indicatore | Target | Misura / fonte |
|---|---|---|
| Disponibilità | 99,9% (Tier 1) | SLO dashboard, OpenTelemetry |
| Latenza | p95 ≤ 400 ms (API), ≤ 30 s (evento) | Metriche gateway/servizio |
| Throughput | 500 req/s sostenuti, 1.500 burst | Load test trimestrale |
| RTO / RPO | 240 min / 15 min | DR test annuale + game day |
| Error budget | 50% → freeze feature e focus reliability | Dashboard SLO |

**Degrado controllato:** se il servizio o una dipendenza critica non rispondono, fallback a piano di dispatch precedente e coda di rielaborazione; la consegna prosegue con processo manuale noto.

**Timeout / retry / circuit breaker:** timeout 2.000 ms; 2 retry con jitter e budget; circuit breaker su dipendenze critiche; idempotenza su tutte le scritture.

**Runbook e allerta:** link al runbook; allerta su error rate, latency, saturation, DLQ, lag CDC.

**Osservabilità:** metriche, log strutturati, tracce OTel con `traceparent`, dashboard SLO, log redatti (nessun dato sensibile).

## 6. Sicurezza e conformità

| Controllo | Stato / evidenza |
|---|---|
| Autenticazione e autorizzazione (OAuth 2.1/OIDC/mTLS, scope minimi) | ... |
| Segreti (Key Vault / External Secrets / workload identity) | ... |
| Cifratura e residenza UE | ... |
| SAST / DAST / SCA / secret scanning / SBOM | ... |
| Pen test / red team (se AI) | ... |
| Guardrail AI (se applicabile): `AI-001`–`AI-005` | ... |
| Conformità: GDPR / NIS2 / EU AI Act | ... |
| Waiver attivi (ID, guardrail, scadenza) | ... |

## 7. FinOps e unit economics

| Voce | Valore |
|---|---|
| Costo run annuo stimato / consuntivo | € ... |
| One-off | € ... |
| Budget code / owner del budget | `OPEX-2027-Q2-LM` / ... |
| Modello di allocazione | costi diretti + quota pool condivisi (API/eventi, osservabilità, sicurezza, data platform) |
| Unit economics | costo per 1.000 consegne / per 1.000 chiamate API / per data product |
| Tag FinOps | `cost_center`, `capability_id`, `product_team`, `service`, `environment`, `owner`, `data_classification`, `budget_code` |
| Soglie e alert | soft 80%, hard cap 100%, anomalia >20% sopra media 7g |

## 8. Dipendenze e integrazioni

| Dipendenza | Tipo | Owner | SLO / RTO | Note |
|---|---|---|---|---|
| Kong Gateway | piattaforma | Platform Engineering | 99,95% | punto di ingresso |
| Event Hubs | piattaforma | Platform Engineering | 99,9% | eventi/CDC |
| S4 Dispatch | dominio | team-dispatch | 99,95% | API sincrona |
| Entra External ID | identità | CIO/CISO | 99,99% | OIDC |
| ... | ... | ... | ... | ... |

## 9. Condizioni, debito e waiver

| ID | Tipo (condizione / waiver / debito) | Descrizione | Owner | Scadenza | Verifica |
|---|---|---|---|---|---|
| W-2027-014 | waiver | ... | ... | 2027-09-30 | dashboard waiver |
| C-2027-021 | condizione | ... | ... | 2027-06-30 | CI / review successiva |

## 10. Decisioni e storia

| Data | Decisione / modifica | Autore | Riferimento |
|---|---|---|---|
| 2027-01-15 | Approvazione iniziale con condizioni | ARB / reviewer | `AR-2027-014` |
| ... | ... | ... | ... |

**Firma Service Owner:** ____________________  **Data:** __________  
**Approvazione Architecture Review:** ____________________  **Data:** __________
