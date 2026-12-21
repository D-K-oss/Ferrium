# Ferrium — Strategic Modernization & AI Governance Blueprint

<img src="Logo.jpeg" width="400" height="400" alt="Logo Ferrium Logistics S.p.A." />

**Da monolite legacy a piattaforma composable API-first, con FinOps e AI Governance dal Day 1.**

> **Scenario fittizio.** Ferrium Logistics S.p.A. è un operatore logistico europeo con sede a Milano: €980M di ricavi, 2.400 dipendenti, 14 hub di distribuzione, 320 driver della flotta di ultimo miglio, 62 milioni di spedizioni/anno e un'infrastruttura IT ancora centrata sul monolite `FREIGHT-ONE`. Tutti i dati economici e operativi in questo repository sono stime illustrative costruite per un business case decisionale, non dati reali.

**Per chi è questo blueprint:** CTO, CFO, CIO, Head of Architecture, Platform Engineering, Data/AI, Security, Procurement.  
**Cosa contiene:** razionalizzazione del portafoglio applicativo, architettura target C4 + ArchiMate, modello FinOps/AI Governance, ADR, processo di Architecture Review leggero e un portale documentale pronto per Docker, Kubernetes e OpenShift.

---

## Executive summary — la decisione in 60 secondi

| Indicatore | Valore | Note |
|---|---:|---|
| Perimetro di spesa tecnologica 2026 | **€84,0M** | €50,85M run applicativo nel perimetro APM; €18,6M cloud/hosting |
| Applicazioni in portafoglio | **30** | 20 capacità aziendali mappate |
| Investimento one-off di trasformazione | **€26,58M** | 2027: €15,58M · 2028: €11,00M · Q1 2027: €5,80M |
| Risparmio run-rate a regime | **€19,82M/anno** | −39% sul run applicativo; include cloud, licenze, supporto |
| Payback cumulativo | **~30 mesi** (giugno 2029) | Quick win Q1: payback 3,8 mesi |
| ROI / NPV 3 anni (WACC 8%) | **40% / +€4,3M** | Benefici realizzati: €37,3M; netti €10,7M |
| ROI / NPV 5 anni (WACC 8%) | **189% / +€32,4M** | Benefici netti cumulati €50,3M |
| Costo run applicativo per spedizione | **€0,82 → €0,46** | 62M → 68M spedizioni/anno; −44% |
| Costi AI/token evitati con i guardrail | **€2,0M in 3 anni** | Upside rispetto alla traiettoria non governata, non conteggiato nel NPV base |

### Le quattro mosse

1. **Q1 2027 — Razionalizzazione APM.** 22 decisioni approvate su 30 applicazioni: **4 Retire, 7 Consolidate, 11 Modernize**; 8 applicazioni restano e vengono integrate via API. Il primo trimestre chiude 4 quick win (3 ritiri + 1 consolidamento AI) per **€1,62M di run-rate risparmiato** e avvia le fondamenta della piattaforma. Il modello di scoring è in [`docs/02-apm-model.md`](docs/02-apm-model.md), il dataset in [`docs/02-apm-rationalization.csv`](docs/02-apm-rationalization.csv).
2. **Target architecture — API-first e composable.** Il monolite `FREIGHT-ONE` non viene riscritto in big-bang: viene eroso con il pattern **Strangler Fig** in 3 wave. Al centro un **API & Event Platform** (Kong Gateway + Azure Event Hubs Kafka), 8 servizi di dominio, una **lakehouse** con data product e una **AI Platform** governata. Decommissioning del monolite: **Q4 2028**. Dettagli in [`docs/03-target-architecture.md`](docs/03-target-architecture.md).
3. **FinOps + AI Governance.** Ogni costo cloud e ogni token AI sono attribuiti a capability, team, servizio e caso d'uso. Guardrail automatici su tag, budget, token, DLP, residenza EU, resilienza e conformità (GDPR, EU AI Act, NIS2). Dettagli in [`docs/04-finops-ai-governance.md`](docs/04-finops-ai-governance.md).
4. **Governance leggera.** La Architecture Review non è un comitato che blocca i team: è un **guardrail automatico in CI** con escalation solo per rischio, costo o impatto. Tre tier con SLA di 2/5/10 giorni, waiver a scadenza, ADR obbligatori per le decisioni trasversali. Dettagli in [`docs/06-architecture-review-governance.md`](docs/06-architecture-review-governance.md).

---

## Business case in una tabella

| Voce | 2027 | 2028 | 2029 | 2027–2029 | 2027–2031 |
|---|---:|---:|---:|---:|---:|
| Benefici run-rate realizzati (€M) | 3,22 | 14,22 | 19,82 | 37,26 | 76,90 |
| Investimento one-off (€M) | (15,58) | (11,00) | — | (26,58) | (26,58) |
| **Flusso netto (€M)** | **(12,37)** | **3,22** | **19,82** | **10,68** | **50,32** |
| Flusso netto cumulato (€M) | (12,37) | (9,15) | 10,68 | 10,68 | 50,32 |
| NPV @ 8% — investimento a t=0 (€M) | — | — | — | **+4,32** | **+32,38** |

**Ipotesi di realizzo:** un'app completa genera il risparmio dal trimestre successivo alla data di completamento; il 2027 sconta quindi 9/6/3 mesi per le wave Q1/Q2/Q3; il run-rate a regime è raggiunto a Q4 2028. Il modello è conservativo: non include ricavi incrementali da pricing, riduzione delle consegne fallite, working capital né i €2,0M di costi AI/token evitati.

**Impatto sul delivery:** niente fermo del core; i rilasci avvengono per dominio con feature flag e parallel run. Obiettivi: lead time di integrazione da 6 giorni a <1 giorno, disponibilità dei servizi Tier 0 ≥99,95%, time-to-data operativo da 24h a <15 min, forecast MAPE dal 18% all'11%. I team di prodotto restano autonomi sul "come"; la governance fissa solo i guardrail e i contratti tra domini.

---

## Struttura del repository

```text
.
├── README.md                              # Executive summary, ROI, avvio rapido
├── Logo.jpeg                              # Logo Ferrium (README e portale)
├── LICENSE · Makefile                     # Licenza MIT e comandi rapidi (validate, build-site, docker-*)
├── docs/
│   ├── 01-business-capability-map.md      # 20 capacità, value stream, mapping applicazioni
│   ├── 02-apm-model.md                    # Modello di valutazione, decisioni Q1, business case
│   ├── 02-apm-rationalization.csv         # Dataset APM: costi, valore, rischio, azione
│   ├── 03-target-architecture.md          # Architettura target C4 + ArchiMate e transizione
│   ├── 04-finops-ai-governance.md         # Allocazione costi/token, guardrail security/resilienza/compliance
│   ├── 05-roadmap-phases.md               # Roadmap 2027–2028, budget, dipendenze, rischi
│   ├── 06-architecture-review-governance.md # Review a 3 tier, guardrail automatici, waivers
│   ├── 07-togaf10-adm-mapping.md          # Mapping TOGAF 10 ADM → deliverable
│   └── runbooks/                          # Runbook operativi (kill switch DocsAI) e indice
├── diagrams/
│   ├── c4-context.mmd                     # C4 Context (Mermaid)
│   ├── c4-containers.mmd                  # C4 Container (Mermaid)
│   ├── archimate-model.archimate          # Modello ArchiMate 3.2 (Archi, open source)
│   ├── archimate-model.png                # Export PNG del modello
│   ├── archimate-model.svg                # Export vettoriale (fallback portabile)
│   ├── apm-decision-flow.mmd              # Scoring e decision routing APM
│   ├── migration-sequence.mmd             # Strangler Fig end-to-end
│   ├── finops-ai-guardrails.mmd           # Flusso richiesta AI con guardrail
│   └── review-workflow.mmd                # Architecture Review automatica + escalation
├── adr/                                   # 8 Architecture Decision Records + indice
├── governance/
│   └── waiver-register.yaml               # Registro waiver: scadenza massima 90 giorni, nessun rinnovo
├── templates/                             # ADR, review request, AI intake, architecture contract
├── policies/                              # Guardrail as code (Rego/OPA) e tagging FinOps
├── deploy/
│   ├── kubernetes/                        # Kustomize per Kubernetes
│   └── openshift/                         # Route, BuildConfig/ImageStream, manifest hardened
├── site/                                  # Tema, logo derivati e asset del portale statico
├── nginx/                                 # Configurazione Nginx hardened (porta 8080, header, CSP)
├── scripts/                               # Build portale, validazione, export diagrammi, smoke test
├── Dockerfile · compose.yaml              # Hosting container pronto all'uso
└── .github/                               # CI, template PR e issue template per review e AI intake
```

### Mappa rapida dei deliverable

| Richiesta | Dove |
|---|---|
| Business Capability Map (15–20 capacità) | [`docs/01-business-capability-map.md`](docs/01-business-capability-map.md) |
| APM con costo, valore, rischio e azione Q1 | [`docs/02-apm-rationalization.csv`](docs/02-apm-rationalization.csv) + [`docs/02-apm-model.md`](docs/02-apm-model.md) |
| Architettura target API-first/composable (C4 + ArchiMate) | [`docs/03-target-architecture.md`](docs/03-target-architecture.md), [`diagrams/`](diagrams/) |
| FinOps e AI Governance | [`docs/04-finops-ai-governance.md`](docs/04-finops-ai-governance.md) |
| Roadmap e fasi | [`docs/05-roadmap-phases.md`](docs/05-roadmap-phases.md) |
| ADR (≥5, con trade-off e ritorno economico) | [`adr/README.md`](adr/README.md) — 8 decisioni |
| Architecture Review con guardrail automatici | [`docs/06-architecture-review-governance.md`](docs/06-architecture-review-governance.md), [`policies/`](policies/) |
| Allineamento TOGAF 10 | [`docs/07-togaf10-adm-mapping.md`](docs/07-togaf10-adm-mapping.md) |
| Hosting Docker / Kubernetes / OpenShift | [`Dockerfile`](Dockerfile), [`compose.yaml`](compose.yaml), [`deploy/`](deploy/) |

---

## Avvio rapido — portale documentale

Il repository è anche un portale statico navigabile (README, documenti, ADR, ricerca full-text, diagrammi Mermaid renderizzati lato client con libreria inclusa nell'immagine).

### Docker (consigliato)

```bash
docker build -t ferrium-blueprint:local .
docker run --rm -p 8080:8080 ferrium-blueprint:local
# Apri http://localhost:8080
```

Oppure con Compose:

```bash
docker compose up --build -d
# healthcheck: http://localhost:8080/healthz
```

L'immagine runtime è basata su `nginx-unprivileged`, gira senza privilegi di root, con filesystem root in sola lettura, `/tmp` su `emptyDir`/`tmpfs`, security header e CSP. Porta interna: **8080**.

### Kubernetes

```bash
# 1. Sostituisci l'immagine nel deployment (es. registry interno)
kubectl apply -k deploy/kubernetes
kubectl -n ferrium-blueprint port-forward svc/ferrium-blueprint 8080:80
```

I manifest includono Namespace, Deployment hardened (non-root, read-only rootfs, seccomp RuntimeDefault, drop ALL), Service, Ingress, HPA, PodDisruptionBudget, NetworkPolicy e kustomization.

### OpenShift

```bash
# Opzione A — build direttamente nel cluster (BuildConfig Docker + ImageStream)
oc apply -k deploy/openshift
oc start-build ferrium-blueprint --follow -n ferrium-blueprint

# Opzione B — immagine da registry esterno
oc apply -k deploy/openshift
oc set image deployment/ferrium-blueprint blueprint=registry.example.eu/ferrium-blueprint:1.0.0 -n ferrium-blueprint
```

Il pod non fissa un UID: usa `runAsNonRoot`, `readOnlyRootFilesystem`, `/tmp` scrivibile e porta 8080, quindi è compatibile con la restricted-v2 SCC di OpenShift. La Route espone TLS edge con redirect HTTP→HTTPS.

### Sviluppo locale senza container

```bash
python -m pip install markdown
python scripts/build_site.py --output dist
python -m http.server 8080 --directory dist
```

### Validazione

```bash
python scripts/validate_repo.py               # struttura, link, APM, YAML, ArchiMate, hosting, governance
python scripts/validate_repo.py --require-opa # in CI: richiede OPA ed esegue i test Rego
opa test policies -v                          # test delle policy (53 test)
python scripts/build_site.py --output dist --strict
bash scripts/smoke_container.sh http://127.0.0.1:18080  # smoke test di un container già avviato
# in alternativa: make validate, make build-site, make docker-build, make compose-up
```

La CI GitHub Actions (`.github/workflows/ci.yml`) esegue test OPA, verifica di rigenerazione di modello ArchiMate/SVG e di coerenza pixel del PNG esportato, build del portale in modalità strict, validazione del repository, render Kustomize per Kubernetes e OpenShift, build dell'immagine hardened e smoke test HTTP con verifica degli header di sicurezza. Il file [`LICENSE`](LICENSE) è MIT.

---

## Principi guida (sintesi)

1. **Buy per il commodity, build per il differenziale.** Identità, CRM, HCM, procurement e observability sono SaaS; il core logistico e i dati/AI che generano vantaggio competitivo sono composable e sotto il nostro controllo.
2. **API-first, event-driven dove serve.** Ogni capacità esposta tramite API versionate e contratti macchina-leggibili; niente integrazioni punto-punto o accesso diretto ai database tra domini.
3. **Strangler, non big-bang.** Il monolite resta in produzione mentre viene eroso per dominio; ogni wave ha un exit criterion misurabile.
4. **FinOps by design.** Nessuna risorsa o chiamata AI nasce senza owner, budget, tag e unit economics.
5. **Guardrail, non gate.** Automazione in CI per il 70%+ dei cambiamenti; revisione umana solo dove rischio, costo o impatto lo richiedono.
6. **EU-first e zero-trust.** Dati e modelli in regioni UE, cifratura end-to-end, minimo privilegio, DLP e human-in-the-loop per decisioni ad alto impatto.
7. **Ogni decisione ha un ADR e un ritorno economico.** Le scelte architetturali sono tracciabili e rivalidabili con trigger espliciti.

---

## Assunzioni e limiti

- Dati, costi, vendor e KPI sono **illustrativi** e coerenti tra loro; le stime vanno ricalibrate con i dati reali di Ferrium (o dell'azienda target) prima di un investimento.
- WACC 8%, euro correnti, nessuna inflazione; i benefici sono al lordo di imposte. Il caso base considera solo risparmi di run-rate hard, non benefici di ricavo o costi evitati da AI.
- I nomi di prodotto citati (Azure, Kong, Databricks, SAP, Salesforce, Microsoft Entra) sono riferimenti architetturali; le decisioni sono reversibili nei limiti descritti negli ADR.
- Nessuna consulenza legale: classificazioni EU AI Act, GDPR e NIS2 vanno validate con DPO, legale e autorità competenti.
