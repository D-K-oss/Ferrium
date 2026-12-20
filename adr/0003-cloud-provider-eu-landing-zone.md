# ADR-0003 — Cloud provider e landing zone EU (Azure Italy North + Sweden Central)

| Campo | Valore |
|---|---|
| **Stato** | Accettato |
| **Data** | 2026-12-18 |
| **Decisori** | CTO, CIO, CFO (delegato), CISO, Head of Platform Engineering, Head of Architecture |
| **Capacità impattate** | C16, C17, C18, C19, C20 e tutte le capability erogate su piattaforma |
| **Servizi / piattaforme** | Landing zone, AKS, Event Hubs, Databricks, Entra ID, Key Vault, Azure Monitor/OTel, DR EU secondaria |
| **ADR collegati** | [ADR-0001](0001-buy-vs-build-customer-identity.md), [ADR-0002](0002-api-gateway-and-event-standard.md), [ADR-0005](0005-lakehouse-data-products.md), [ADR-0007](0007-finops-showback-chargeback.md) |

---

## 1. Contesto

Ferrium ha oggi un data center in colo a Milano, un sito di disaster recovery a Torino, un pilota Azure "ombra" avviato da un team senza disegno di landing zone e una spesa cloud/hosting di **€18,6M/anno** (inclusa nel run applicativo di €50,85M). Lo stack applicativo è in transizione verso AKS, Event Hubs, Databricks/Delta Lake e SAP S/4HANA Cloud; tutti i workload trattano dati di clienti e partner europei e ricadono nel perimetro NIS2/GDPR.

La scelta del provider e del modello di hosting determina costo, velocità di migrazione, residenza dei dati, resilienza e rischio di lock-in. Non è una decisione di "preferenza tecnologica": è un impegno pluriennale con impatto su €18,6M di run e sulla continuità operativa.

## 2. Driver della decisione

1. **Residenza UE e conformità:** dati e backup in regioni UE, supporto a NIS2, GDPR e requisiti dei clienti enterprise.
2. **Time-to-market della piattaforma:** AKS, eventi gestiti, lakehouse e identità già disponibili e integrate.
3. **Resilienza:** SLA Tier 0 ≥99,95%, RTO 1h/RPO 5min per i servizi critici, failover testabile in una seconda regione UE.
4. **Costo totale:** riduzione del run cloud/hosting e visibilità sui costi variabili.
5. **Portabilità e uscita:** nessun lock-in irreversibile; standard aperti e IaC per ricostruire altrove.
6. **Ecosistema e competenze:** disponibilità di professionisti e Managed Service Partner in Italia/UE, integrazione con SAP e Microsoft.

## 3. Opzioni valutate

| Opzione | Descrizione | Run cloud/hosting (€M/anno, stima a regime) | Valutazione |
|---|---|---:|---|
| **A — Mantenere colo + hosting attuale** | Rinnovo hardware/data center, DR Torino, nessuna scala elastica | ~18,6 + capex refresh (~€9M nel quinquennio) | Costo fisso alto, tempi di provisioning lunghi, rischio obsolescenza, difficoltà a supportare picchi e AI |
| **B — Azure EU landing zone (scelta)** | Azure Italy North primaria, Sweden Central DR, AKS/PaaS gestiti, IaC e policy as code | **14,9** (netto di €0,5M/anno di DR/landing zone) | Time-to-market alto, residenza UE, resilience e FinOps integrati; dipendenza dal provider mitigata da standard aperti e clausole di uscita |
| **C — Multi-cloud (Azure + AWS/GCP)** | Due provider per ridurre il lock-in, con servizi equivalenti | ~20,5 (incl. competenze duplicate e egress) | Complessità, costo e rischio operativo troppo elevati per le dimensioni di Ferrium; il multiplo si giustifica solo con requisiti regolatori/contrattuali stringenti |
| **D — Private cloud / managed hosting** | Cloud privato o hosting gestito da partner, stack VMware/Kubernetes | ~19,8 | Scottante sicurezza e basso lock-in, ma minore velocità di modernizzazione, servizi dati/AI limitati e costo scale-up elevato |

*Stime illustrative a regime, al lordo di imposte, coerenti con il profilo di spend 2029 (€14,9M cloud/hosting Target). I costi di SAP S/4HANA Cloud e SaaS applicativi non sono oggetto di questa decisione e restano nelle rispettive voci di run.*

## 4. Decisione

Si sceglie **Azure come cloud strategico EU**, con una **landing zone** progettata centralmente:

- **Regione primaria:** Azure Italy North (Milano); **secondaria/DR:** Azure Sweden Central (UE). Nessun dato di produzione in regioni extra-UE.
- **Zone di disponibilità:** AKS e servizi Tier 0/1 distribuiti su 3 availability zone nella regione primaria; backup e replica verso la regione secondaria.
- **Landing zone:** architettura hub-and-spoke, rete definita in IaC, private endpoint per i PaaS (Event Hubs, Key Vault, Storage, SQL, Databricks), egress controllato, WAF/DDoS, log centralizzati e Sentinel/SIEM.
- **Identità:** Entra ID per workforce e workload identity federata; Entra External ID per CIAM (ADR-0001).
- **Piattaforma:** AKS con GitOps (Flux/Argo), policy OPA/admission, Secrets Store CSI/Key Vault, cluster policies Databricks, ambienti separati (dev/staging/prod) con tag obbligatori `FIN-001`.
- **Policy e FinOps:** Azure Policy come code, FOCUS export verso FinOps Data Store, budget e alert, commitment/Savings Plan su baseline stabile (65–75% della spesa eleggibile entro il 2028).
- **Exit strategy:** carichi containerizzati su Kubernetes con manifest portabili, eventi via Kafka API, dati in Delta Lake/Parquet e dbt, identità via OIDC/SCIM, infrastruttura in Terraform/Bicep; test di portabilità annuale verso un ambiente non prod su provider alternativo.

### 4.1 Cosa resta fuori dalla decisione

- Eventuali SaaS specialistici (SAP S/4HANA Cloud, CRM, PeopleSuite, EDI gestito) restano regolati dai rispettivi contratti e valutati con i criteri di portabilità/exit.
- Il provider per l'inferenza AI è a sua volta in allowlist dietro AI Gateway; la decisione non vincola un singolo modello o fornitore di modelli (ADR-0004).

## 5. Conseguenze

### Positive

- **Riduzione del run cloud/hosting da €18,6M a €14,9M/anno** (−€3,7M/anno, −20%); il run applicativo complessivo scende a €31,03M (ADR e CSV APM coerenti).
- Tempo di provisioning da settimane a ore; scalabilità automatica in peak season e ambiente dati/AI integrato.
- Migliore postura di sicurezza e conformità: regioni UE, private endpoint, cifratura, identità federata, audit centralizzato.
- Resilienza dimostrabile: Tier 0 99,95% con RTO 1h/RPO 5min e test di failover due volte l'anno.

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| Concentrazione su un singolo provider (outage regionale, cambi di prezzo, condizioni) | Alto/Medio | Regione DR in un'area geografica separata (Sweden Central), architettura portabile, clausole di uscita, test annuale di portabilità, monitoraggio prezzi |
| Costi variabili e rischio di sprawl (AKS, Databricks, storage) | Medio | Landing zone con policy, tag obbligatori, budget, anomaly detection, commitment, revisione mensile FinOps (ADR-0007) |
| Competenze Azure/Kubernetes da sviluppare internamente | Medio | Platform team dedicato, formazione, pair con system integrator, documentazione e runbook |
| Latenza tra regione primaria e DR | Basso | Replica asincrona; nessun failover automatico non presidiato per Tier 0; test di failover e misura RPO/RTO |
| Dipendenza da SAP S/4HANA Cloud e ecosistema Microsoft | Medio | Standard aperti e API facade; piano di uscita dati; clausole contrattuali |

## 6. Ritorno economico

### 6.1 Bridge del risparmio cloud/hosting (illustrativo, €M/anno a regime)

| Leva | Effetto |
|---|---:|
| Uscita dal data center in colo (energia, presidio, housing) | −2,8 |
| Consolidamento/right-sizing IaaS e PaaS + commitment | −2,6 |
| Dismissione hardware/licenze data center | −1,3 |
| Nuovi servizi di piattaforma EU (AKS, PaaS, data, osservabilità) | +2,5 |
| DR in seconda regione e landing zone | +0,5 |
| **Variazione netta cloud/hosting** | **−3,7** |

- **Run cloud/hosting:** €18,6M → **€14,9M** (−20%), già al netto di €0,5M/anno di DR/landing zone; coerente con il run applicativo target di €31,03M.
- **One-off:** l'adozione della landing zone è inclusa nel budget di programma (€26,58M) e nelle tranche di piattaforma; non è conteggiata una seconda volta nel business case.
- **Benefici non monetizzati:** time-to-market, resilienza, compliance e abilitazione di data/AI; evitano potenziali penali NIS2/contrattuali e costi di opportunità.

## 7. Guardrail e implementazione

| Guardrail | Implementazione | Evidenza |
|---|---|---|
| `SEC-002` | Cifratura a riposo/in transito, Key Vault, private endpoint per i data store | Azure Policy, report CSPM |
| `SEC-003` | Dati confidential/restricted solo con CMK/DLP e private endpoint | Configurazione Azure, audit |
| `DATA-001` | Residenza UE e retention dichiarate per ogni dato | Catalogo dati, tag, Azure Policy |
| `RES-001` | Tier, SLO, RTO/RPO, test DR per Tier 0/1 | Dashboard SLO, report di failover |
| `RES-002` | Fallback di degrado per Tier 0 | Game day e runbook |
| `FIN-001` / `FIN-002` | Tag obbligatori e budget code su ogni risorsa/workload | Azure Policy + FinOps report |
| `LEG-001` | Nessun nuovo modulo su A01; migrazione verso target | Change management + CI |

**Piano di adozione:**

- **Q1 2027:** landing zone core, networking, policy, AKS GitOps, ambienti dev/staging/prod; migrazione dei piloti ombra; baseline FinOps.
- **Q2–Q4 2027:** carichi Wave 1 su AKS/PaaS; private endpoint; DR di base; commitment su baseline stabile; spegnimento dei primi sistemi in colo.
- **2028:** completamento migrazione (ERP, WMS, fleet, data platform), test DR completo, ulteriore ottimizzazione e uscita dal data center primario.
- **2029+:** ottimizzazione continua, rinnovo commitment, verifica annuale di portabilità e revisione del contratto.

## 8. Trigger di rivalutazione

- Aumento dei prezzi/condizioni contrattuali >15% o cambio sfavorevole di sconti/commitment.
- Outage regionale con impatto su servizi Tier 0/1 o superamento dei RTO/RPO dichiarati.
- Nuovi requisiti normativi/contrattuali che impongano sovranità o residenza diversa.
- Costo unitario (€/spedizione, €/transazione) sopra il target per due trimestri.
- Fallimento del test annuale di portabilità o dipendenze non replicabili dai servizi gestiti.
- Cambio strategico su SAP/ERP o su regioni UE.

## 9. Collegamenti

- Architettura target, sicurezza e resilienza → [`docs/03-target-architecture.md`](../docs/03-target-architecture.md)
- FinOps (allocazione costi, budget, tagging) → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- Roadmap e gate → [`docs/05-roadmap-phases.md`](../docs/05-roadmap-phases.md)
- ADRFinOps → [ADR-0007](0007-finops-showback-chargeback.md)
- Indice ADR → [`adr/README.md`](README.md)
