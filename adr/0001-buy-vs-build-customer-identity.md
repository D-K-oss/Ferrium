# ADR-0001 — Buy vs Build per identità clienti, partner e workforce

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO, CIO, CISO, Head of Architecture, CFO (delegato) |
| **Capacità impattate** | C01, C10, C11, C16, C18 |
| **Applicazioni / servizi** | Portali cliente/partner, API Gateway, S1 Customer & Partner, A01 (transizione), tutti i servizi S1–S8 |
| **ADR collegati** | [ADR-0002](0002-api-gateway-and-event-standard.md), [ADR-0003](0003-cloud-provider-eu-landing-zone.md), [ADR-0008](0008-lightweight-architecture-review.md) |

---

## 1. Contesto

Ferrium gestisce oggi identità frammentate: account locali in `FREIGHT-ONE`, credenziali separate per `TrackWeb`, `PartnerWeb`, `OrderDesk` e `DocsAI`, nessuna federazione per i clienti B2B e i partner vettori, MFA e passkey non uniformi per i 2.400 dipendenti. Con l'architettura target, ogni canale (Customer & Partner Portal, Driver App, Operations Console, API B2B) deve autenticare utenti e workload con standard comuni (OIDC/OAuth 2.1), e la governance deve soddisfare NIS2, GDPR e i requisiti di audit.

Il dilemma è classico: **costruire** un identity provider interno (Keycloak/ForgeRock su AKS con team dedicato) oppure **comprare** un servizio SaaS gestito. L'identità non è un differenziale competitivo per Ferrium; lo sono i dati logistici e i flussi di orchestrazione.

## 2. Driver della decisione

1. **Time-to-market:** abilitare portali, API B2B e SSO entro la Wave 1 (2027), non nel 2028.
2. **Rischio sicurezza e conformità:** MFA/passkey, conditional access, PIM, certificazioni, residenza UE, audit log.
3. **Costo totale di proprietà (5 anni):** licenze, integrazione, operation 24/7, pen test, disaster recovery.
4. **Standard e portabilità:** OIDC, SAML, SCIM, OAuth 2.1; nessun lock-in sui dati utente.
5. **Esperienza utente:** onboarding self-service dei partner, delega B2B, recupero credenziali, riduzione dei ticket.

## 3. Opzioni valutate

| Opzione | Descrizione | TCO 5 anni (stima) | Valutazione |
|---|---|---:|---|
| **A — Build** | Identity provider open source (Keycloak/ForgeRock) su AKS, team dedicato, HA/DR, aggiornamenti sicurezza e certificazioni | **€4,9M** (€1,4M one-off + €0,7M/anno) | Rischio operativo e di sicurezza alto; 18 mesi per lo scope completo; competenze non strategiche; dipendenza da 2–3 FTE difficili da reperire |
| **B — Buy (scelta)** | Microsoft Entra ID per workforce + Entra External ID per clienti/partner, integrazione via OIDC/SCIM e workload identity federata | **€2,7M** (€0,6M one-off + €0,42M/anno) | Time-to-market 6 mesi; controlli e certificazioni del provider; costi variabili per utenti esterni da presidiare; dipendenza dal vendor mitigata da standard e clausole di uscita |
| **C — Managed service** | Identity gestita da system integrator con piattaforma dedicata | **€3,6M** | Costo intermedio, ma responsabilità security/ops meno chiara e lock-in contrattuale elevato |
| **D — Ibrido** | Customer identity build + workforce buy | **€3,9M** | Duplica competenze e integrazioni; non risolve il time-to-market |

*Stime illustrative su 5 anni, in euro correnti, comprensive di integrazione, formazione e operation; non includono il costo dei servizi applicativi che consumano l'identità.*

## 4. Decisione

**Si compra** l'identità su piattaforma SaaS: **Microsoft Entra ID** per la workforce (SSO, MFA/passkey, PIM, conditional access, workload identity federata per i carichi su AKS) e **Microsoft Entra External ID** per clienti e partner (CIAM, delega B2B, self-service onboarding, SCIM verso i partner).

Ferrium **costruisce solo il livello differenziale**: mappatura attributi e consensi, orchestrazione dell'onboarding partner/cliente, integrazione con S1 Customer & Partner, developer experience e audit applicativo. Nessuna logica di autenticazione proprietaria.

**Perimetro e dati:** tutti i dati di identità risiedono in regioni UE; i token sono emessi con vita breve, audience e scope minimi; le credenziali dei workload sono federate (nessun secret statico nei manifest). I tenant sono separati tra workforce e CIAM.

## 5. Conseguenze

### Positive

- **−€2,2M di TCO a 5 anni** rispetto all'opzione build (−45%).
- **−9 mesi di time-to-market** per portali e API B2B: la Wave 1 parte con l'identità già pronta invece di attendere un build.
- Controlli di sicurezza e certificazioni del provider coprono MFA, passkey, conditional access, PIM e audit riducendo il rischio NIS2/GDPR.
- Il team Platform Engineering si concentra su integrazione, automazione e developer experience anziché su patch di sicurezza di un IdP.
- Standard aperti (OIDC/SAML/SCIM) rendono possibile una futura sostituzione con costo di uscita controllato.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Dipendenza dal vendor (prezzo, cambio condizioni, outage) | Medio | Clausola di uscita e notifica 12 mesi; export dati e configurazioni; test di portabilità annuale; monitoraggio SLA del provider |
| Costo variabile per utenti esterni (MAU) | Medio | Gestione del ciclo di vita degli account, rimozione account inattivi, budget FinOps e alert all'80% |
| Limiti di personalizzazione delle UI e dei flussi CIAM | Basso | Onboarding e delega B2B realizzati nel portale Ferrium; l'IdP espone solo identità, consensi e autenticazione |
| Concentrazione sulla piattaforma Microsoft | Medio | Standard OIDC/SCIM, integrazioni testate con IdP alternativo in sandbox, piano di continuità documentato |
| Latency del flusso di autenticazione | Basso | Token cache lato gateway/servizio, sessioni brevi ma rinnovabili, regioni UE |

## 6. Ritorno economico

| Voce (€M, 5 anni) | Build | Buy | Delta Buy vs Build |
|---|---:|---:|---:|
| One-off (integrazione, migrazione, set-up) | 1,40 | 0,60 | −0,80 |
| Run annuo (licenze, operation, supporto) | 0,70 | 0,42 | −0,28/anno |
| **TCO 5 anni** | **4,90** | **2,70** | **−2,20 (−45%)** |

- **Beneficio aggiuntivo non conteggiato nel TCO:** time-to-market anticipato di 9 mesi su portali/API B2B; riduzione dei ticket help desk per reset password e accessi (stima 25–35% sui ticket identity); minore rischio di incidente da credenziali locali.
- **Costo evitato di personale:** 2 FTE di identity engineering non necessari (indicativamente €0,25M/anno fully loaded, non incluso nel TCO per prudenza).
- **Payback del one-off Buy:** immediato rispetto al build (risparmio one-off €0,8M), con run annuo inferiore di €0,28M.

## 7. Guardrail e implementazione

| Guardrail / controllo | Implementazione | Verifica |
|---|---|---|
| `SEC-001` | OAuth 2.1/OIDC o mTLS su tutte le API esposte; nessuna API key statica | Contract test in CI, configurazione Kong, audit trimestrale |
| `SEC-002` | Nessun segreto nel codice; workload identity federata; Key Vault per i pochi secret residui | Secret scanning, revisione manifest, Azure Policy |
| `SEC-003` | Dati di identità in regioni UE; cifratura; log di audit | DPIA, configurazione tenant, report di compliance |
| `AI-001` | I use case AI usano identità e consensi tracciati; nessun trattamento incompatibile | AI registry, DPO review |
| `FIN-001` / `FIN-002` | Tag `cost_center`, `service`, `budget_code` sui workload; budget per tenant/MAU | FinOps dashboard, alert 80% |

**Piano di adozione (Q1–Q3 2027):**

1. Tenant workforce + CIAM, conditional access, MFA/passkey, PIM per amministratori (Q1).
2. Federazione di AKS e delle pipeline (workload identity), migrazione SSO per la workforce (Q1).
3. Integrazione portale clienti/partner e S1, onboarding partner con SCIM (Q2).
4. Migrazione account legacy, dismissione account locali di `TrackWeb`/`PartnerWeb`/`OrderDesk` (Q2–Q3).
5. Pen test, test di continuità, revisione accessi e certificazione della configurazione (Q3).

## 8. Trigger di rivalutazione

- Aumento dei costi per utenti esterni (MAU) >20% rispetto al forecast per due trimestri consecutivi.
- Outage o incidente di sicurezza del provider con impatto su servizi Tier 0.
- Cambio sostanziale di condizioni contrattuali o requisiti di residenza/giurisdizione.
- Esigenza funzionale non coperta (es. nuovo protocollo B2B o identità decentralizzata) che non possa essere risolta con standard o integrazioni.
- Fallimento del test annuale di portabilità/exit plan.

## 9. Collegamenti

- Capacità C01, C10, C11, C16 → [`docs/01-business-capability-map.md`](../docs/01-business-capability-map.md)
- Architettura target, identità e zero-trust → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md)
- FinOps e AI Governance → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- Guardrail → [`policies/architecture-guardrails.rego`](../policies/architecture-guardrails.rego)
- Indice ADR → [`adr/README.md`](README.md)
