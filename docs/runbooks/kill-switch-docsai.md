# Runbook — Kill switch DocsAI (`docs-ai`, UC-014-document-extraction)

**Servizio:** `docs-ai` (estrazione documenti di trasporto e bollettini)  
**Use case AI:** `UC-014-document-extraction` — intake [`templates/ai-use-case-intake.yaml`](../../templates/ai-use-case-intake.yaml)  
**Applicazione legacy migrata:** A29 DocsAI Pilot → consolidata su AI Gateway centrale nel Q1 2027 ([`docs/02-apm-model.md`](../02-apm-model.md))  
**Piattaforma:** Kong AI Gateway + Token Ledger FinOps ([`docs/03-target-architecture.md`](../03-target-architecture.md) §7, [`adr/0004-ai-token-guardrails.md`](../../adr/0004-ai-token-guardrails.md))  
**Classificazione:** R2 — uso interno con PII, revisione umana obbligatoria, DPIA `DPIA-2027-004`  
**Owner del runbook:** AI Product Owner `docs-ai` · **Owner tecnico:** Platform Engineering (AI Gateway) · **Approvazione:** AI Governance Committee  
**Test richiesto:** prima del go-live e poi ogni 6 mesi; esito registrato nella tabella §10.

> **Scenario illustrativo.** Nomi di risorse, path GitOps e identificativi di incidente sono fittizi e coerenti con il blueprint; in produzione vanno sostituiti con i valori reali del catalogo servizi.

---

## 1. Scopo e ambito

Questo runbook descrive come **isolare in meno di 1 minuto** l'uso case DocsAI quando viene rilevato un comportamento anomalo (qualità, sicurezza, costo, conformità) e come riportare il processo a un **fallback manuale noto** senza bloccare ordini, spedizioni o consegne.

Il kill switch agisce su tre livelli indipendenti:

| Livello | Cosa blocca | Dove agisce | Tempo obiettivo | Effetto per l'utente |
|---|---|---|---|---|
| **L1 — Use case** | Tutte le richieste di `UC-014-document-extraction` verso qualunque modello | AI Gateway (policy + feature flag `docs-ai`) | ≤ 30 s | L'estrazione automatica si spegne; il documento va in coda di inserimento manuale |
| **L2 — Modello / prompt** | Un modello specifico (es. `gpt-4.1-mini` v2026-05) o una versione di prompt (`docs-extract-v3`) | Routing AI Gateway + GitOps | ≤ 60 s | Le richieste vengono rifiutate o rimandate al fallback EU; revisione umana |
| **L3 — Provider** | Tutto il traffico verso Azure OpenAI EU (o verso un secondo provider) | AI Gateway, per tutti gli use case | ≤ 5 min | Tutti i use case AI vanno in modalità degradata; attivare il fallback definito nel contratto di ogni use case |

**Non è un kill switch:** disattivare solo la UI, cancellare i log, cambiare il prompt in produzione senza PR, chiamare direttamente il provider con una chiave applicativa. Ogni deroga a queste regole è vietata dai guardrail `AI-001`, `AI-003` e `AI-004` ([`docs/04-finops-ai-governance.md`](../04-finops-ai-governance.md) §6.2).

### 1.1 Guardrail e configurazione di riferimento

| Controllo | Valore per DocsAI | Fonte |
|---|---|---|
| Use case ID | `UC-014-document-extraction` (stato `approved`) | Intake AI, registro AI |
| Modello primario consigliato | `gpt-4.1-mini` (versione pinnata `2026-xx`), fallback = modello EU secondario in allowlist | Intake AI §`model` |
| Modello grande (solo anomalie) | Classe `large` dietro routing, consentito solo se l'eval resta ≥ baseline | ADR-0004 §4.1 |
| Budget token | `€45.000/anno`, budget code `OPEX-2027-AI-001` | Intake AI §`economics_and_finops` |
| Volumi attesi | 1,2M documenti/anno · costo target €0,0032/documento | ADR-0004, docs/03 §7 |
| Rate limit | 600 richieste/minuto · output massimo 800 token | Intake AI §`controls` |
| DLP | Scansione input e output, tokenizzazione PII, prompt-injection scan | Intake AI §`controls` |
| Human oversight | Revisione umana dei campi sotto/sopra soglia prima della conferma | Intake AI §`risk_and_compliance` |
| Retention log | 30 giorni, log redatti con `trace_id` e `ai_use_case` | Intake AI §`data` |
| Fallback | Inserimento manuale da parte del team Operations | Intake AI §`controls.fallback_process` |

---

## 2. Trigger: quando attivare il kill switch

| Trigger | Soglia / segnale | Livello iniziale | Chi decide |
|---|---|---|---|
| **Uso vietato o decisione autonoma su credito, HR, sicurezza o obblighi legali** | Qualsiasi evidenza | **L1 immediato** + incidente SEV-1 | Chiunque lo rilevi; conferma AI Product Owner |
| **Fuga di dati personali o esfiltrazione** | Alert DLP, PII in output non mascherata, prompt injection riuscita | **L1 immediato** + SEV-1 | On-call Platform / CISO |
| **Compromissione di gateway, provider o credenziale** | Anomalia accessi, chiave esposta, comportamento anomalo del provider | **L3 immediato** + SEV-1 | On-call Platform / CISO |
| **Qualità sotto soglia** | Accuracy < 98% sui campi critici, F1 < 0,97 su golden set o eval settimanale | **L2** e revisione umana al 100% | AI Product Owner |
| **Drift dati** | PSI/K-S oltre soglia su distribuzione documenti | **L2** o L1 se il drift è grave | AI Product Owner + Data Governance |
| **Costo anomalo** | Costo token > 200% del budget mensile o > 25% sopra media 7 giorni (min €200/giorno) | **L2** (throttle e blocco non critico) | FinOps Lead + AI Product Owner |
| **Indisponibilità provider o error rate** | Error rate > 5% su 5 minuti o timeout ripetuti | **L2/L3** a seconda del perimetro | On-call Platform |
| **Violazione di guardrail bloccante** | `AI-001…AI-005` violati in produzione | **L1** | Platform Engineering |

> **Regola d'oro:** in caso di dubbio su un potenziale rischio per persone, dati o obblighi legali, si attiva prima il kill switch e si indaga dopo. Il costo di un'estrazione manuale è trascurabile rispetto a una fuga di dati o a una decisione non conforme.

---

## 3. Ruoli e contatti (matrice RACI operativa)

| Ruolo | Responsabilità nel runbook | Chi contattare |
|---|---|---|
| **AI Product Owner `docs-ai`** | Decide L1/L2, comunica agli utenti, approva il rientro | `team-ai@ferrium.example` (owner applicativo) |
| **Platform Engineering on-call** | Esegue il kill switch su gateway/feature flag, verifica efficacia, gestisce il rientro tecnico | Canale on-call `#platform-oncall` + ticket P1 |
| **FinOps Lead** | Valuta impatto di costo, budget token e anomaly alert; conferma l'assenza di chiamate residue | Dashboard FinOps / Token Ledger |
| **CISO / Security** | Guida indagini su SEV-1, DLP, prompt injection, accessi; attiva la risposta a incidenti | `ciso@ferrium.example` |
| **DPO / Legal** | Valuta obblighi GDPR, EU AI Act, NIS2 (early warning 24h, notifica 72h, relazione entro 1 mese) | `dpo@ferrium.example` |
| **Operations** | Attiva il fallback manuale, smista la coda documenti, informa il customer service | Team lead Operations per turno |
| **AI Governance Committee** | Approva il rientro dopo SEV-1/SEV-2 e le azioni correttive; aggiorna il registro AI | Segreteria AI Governance |

**Catena di escalation:** on-call Platform (0–15 min) → AI Product Owner + CISO (15–30 min) → Head of AI + DPO/Legal (30–60 min) → AI Governance Committee + CTO per SEV-1 (entro 4 ore). Un SEV-1 attiva sempre la war room; un SEV-2 una call dedicata entro 1 ora.

---

## 4. Procedura — attivazione

### 4.1 Rilevare e dichiarare l'incidente (≤ 5 minuti)

1. Aprire un incidente con severità **SEV-1 / SEV-2 / SEV-3** secondo [`docs/04-finops-ai-governance.md`](../04-finops-ai-governance.md) §5.5 e condividerlo nel canale `#incident-ai`.
2. Registrare: ora di rilevamento, segnale/alert, `trace_id` o `request_id` di esempio, modello e versione coinvolti, eventuale coinvolgimento di PII.
3. Nominare un **Incident Commander** (per SEV-1: CISO o delegato Platform; per SEV-2: AI Product Owner).
4. **Non** modificare prompt, routing o configurazioni fuori dal canale di emergenza e **non** cancellare log, tracce o evidenze (la retention è 30 giorni; esportare le evidenze prima di qualunque rotazione).

### 4.2 Attivare il kill switch L1 — blocco dell'use case (≤ 30 secondi)

Il kill switch ha due componenti che devono restare coerenti: **policy AI Gateway** (blocco lato server, autoritativo) e **feature flag** (nasconde la funzione lato applicazione e attiva il fallback manuale). Si agisce tramite PR di emergenza sul repository GitOps `ferrium-ai-platform`; l'approvazione è un codice `break-glass` tracciato (per SEV-1 non serve attendere il doppio approvatore, ma la PR va comunque aperta e collegata all'incidente).

**Opzione A — PR di emergenza GitOps (percorso ordinario, tracciato):**

```yaml
# ferrium-ai-platform/gateway/use-cases/docs-ai.yaml (estratto)
apiVersion: ai.ferrium.example/v1
kind: ApprovedUseCase
metadata:
  name: uc-014-docsai
  labels:
    ai.ferrium.example/use-case-id: UC-014-document-extraction
    ai.ferrium.example/service: docs-ai
spec:
  riskTier: R2
  model:
    primary: gpt-4.1-mini
    version: "2026-xx"
    fallback: eu-secondary-allowlisted
  killSwitch:
    enabled: true                 # <-- da false a true in emergenza
    scope: use-case               # use-case | model | provider
    fallback: manual-entry
    activation:
      incident: INC-2027-XXXX
      activatedBy: "on-call@ferrium.example"
      activatedAt: "2027-04-12T09:15:00+02:00"
      reason: "SEV-2: qualità sotto soglia su golden set settimanale"
```

```yaml
# ferrium-ai-platform/apps/docs-ai/feature-flags.yaml (estratto)
flags:
  ai-document-extraction:
    enabled: false                # <-- spegne la UI di estrazione e apre il fallback
    fallback: manual-entry
    banner: "Estrazione automatica temporaneamente sospesa: inserimento manuale disponibile."
```

**Opzione B — Break-glass Operatore (solo SEV-1, se la pipeline GitOps non è disponibile):**

```bash
# 1. Blocco immediato lato gateway: il kill switch policy ha precedenza sul routing
#    (comando di riferimento; il contesto/namespace reale è nel catalogo servizi)
kubectl --context ferrium-prod-eu -n ai-gateway annotate aiuse case/uc-014-docsai \
  ai.ferrium.example/kill-switch="use-case" \
  ai.ferrium.example/kill-switch-incident="INC-2027-XXXX" \
  ai.ferrium.example/kill-switch-by="on-call@ferrium.example" --overwrite

# 2. Apertura del fallback manuale lato applicazione
kubectl --context ferrium-prod-eu -n docs-ai set env deployment/docs-ai \
  AI_EXTRACTION_ENABLED=false FALLBACK_MODE=manual
```

> Dopo un'azione break-glass, **riconciliare entro 60 minuti** aprendo la PR GitOps equivalente (o disallineando lo stato cluster dal GitOps si rischia il riavvio della funzione al reconciler successivo). Il campo `killSwitch.enabled: true` nel GitOps è la fonte di verità e deve vincere sul reconciler.

**Verifica tecnica immediata (≤ 2 minuti):**

```bash
# Deve rispondere 403 problem+json con guardrail_id AI-004 (kill switch attivo)
curl -sS -o /dev/null -w "%{http_code}\n" -X POST https://ai.ferrium.example/v1/chat/completions \
  -H "Authorization: Bearer $SMOKE_TOKEN" -H "Content-Type: application/json" \
  -d '{"model":"gpt-4.1-mini","use_case_id":"UC-014-document-extraction","messages":[{"role":"user","content":"ping"}]}'

# Lo smoke test sintetico deve fallire chiuso (nessun 200)
```

```text
Atteso: HTTP 403 con body {"type":"...","guardrail_id":"AI-004","detail":"use case kill switch enabled"}
Verifica Token Ledger: 0 nuovi record di costo per UC-014 dopo l'attivazione (finestra di 5 minuti)
Verifica UI: il pulsante "Estrai automaticamente" è disabilitato e compare il messaggio di fallback
```

### 4.3 Attivare L2 — blocco modello o prompt

Usare L2 quando l'anomalia è circoscritta a un modello o a una versione di prompt (es. regressione dopo il rilascio di `docs-extract-v4`):

1. Disabilitare la versione nella allowlist effettiva (gateway config) o forzare il routing sul modello secondario EU già approvato.
2. Se la regressione è del prompt, fare rollback alla versione precedente (`docs-extract-v3`) tramite PR e rieseguire l'eval golden set prima di riaprire.
3. Se il fallback è ammesso solo per use case con eval ≥ baseline (ADR-0004 §4.1), in caso contrario passare a **L1**.
4. Registrare l'azione nel decision record dell'incidente e allegare l'eval report.

### 4.4 Attivare L3 — blocco provider

Usare L3 se il provider è compromesso o indisponibile per tutti gli use case:

1. Platform Engineering abilita `scope: provider` sul provider coinvolto e attiva il routing solo verso il provider EU secondario in allowlist, se disponibile e approvato per ciascun use case.
2. Gli use case senza fallback approvato vengono spenti con L1 (degradazione a processo manuale).
3. Comunicare a tutti gli AI Product Owner l'elenco degli use case impattati entro 15 minuti.
4. Non inviare dati a provider non in allowlist, anche in emergenza (`AI-002`, `AI-003`).

### 4.5 Continuità operativa e fallback manuale (Operations)

1. Il team Operations attiva il processo di inserimento manuale: i documenti caricati nel portale clienti restano in una coda visibile con stato `DA ELABORARE — MANUALE`.
2. Il customer service informa i clienti impattati con il messaggio approvato in §5, senza promettere tempi non confermati.
3. I documenti già estratti ma non confermati da un umano **non** vengono pubblicati automaticamente; restano in revisione.
4. Lo smistamento della coda e la sua chiusura sono tracciati su ticket Operations dedicato; a rientro avvenuto, i documenti in coda possono essere rielaborati da DocsAI solo dopo approvazione dell'AI Product Owner.

---

## 5. Comunicazione

| Destinatario | Canale | Quando | Messaggio minimo |
|---|---|---|---|
| Incident Commander / on-call | `#incident-ai` + ticket P1 | Immediato | Severità, livello kill switch, impatto, referente |
| Operations e customer service | `#operations` + email | Entro 15 minuti (SEV-1) / 1 ora (SEV-2) | Cosa è sospeso, fallback manuale attivo, dove accodare i documenti |
| AI Governance Committee | Email + registro AI | Entro 4 ore (SEV-1) / 1 giorno (SEV-2) | Sintesi, decisioni prese, azioni correttive |
| DPO / Legal | Email + ticket | Immediato se c'è PII o uso vietato | Dati coinvolti, volume, misure di contenimento |
| CISO / risk | Piattaforma incidenti | Immediato se SEV-1 | Evidenze, `trace_id`, sistemi coinvolti |
| Clienti | Comunicazione ufficiale (solo se impattati o se richiesto da Legal) | Secondo indicazioni Legal/DPO | Cosa cambia, cosa resta disponibile, nessun dettaglio tecnico interno |
| Autorità (NIS2/GDPR) | A cura di CISO + Legal | Early warning 24h, notifica 72h, relazione 1 mese se applicabile | Secondo obblighi applicabili, da confermare con Legal |

**Regola di comunicazione:** nessuna comunicazione esterna contiene PII, nomi di fornitori, dettagli di vulnerabilità o stime di costo; le stime economiche interne vanno solo nel canale FinOps/ARB.

---

## 6. Evidenze e tracciamento

Durante l'incidente vanno raccolti e allegati al ticket:

- **Log e tracce:** `trace_id`/`request_id` prima e dopo l'attivazione, log redatti del gateway (non contenuto PII in chiaro), evidenza dei 403 su `AI-004` e numero richieste verso il provider (deve essere 0 dopo l'attivazione).
- **Token Ledger:** estratto del costo per use case prima/dopo, budget residuo, eventuale eccesso.
- **Eval:** report quality della golden set, versione prompt/modello, diff della configurazione.
- **Change record:** link alla PR GitOps/break-glass, timestamp di attivazione, persona che ha attivato, eventuale riconciliazione.
- **Decisione:** registro AI aggiornato (stato `suspended` → `retired` se il caso d'uso viene chiuso), ADR se cambia uno standard.
- **Comunicazioni:** messaggi inviati a Operations, clienti, DPO e Committee.

I log del gateway restano 30 giorni; le evidenze vanno conservate nel fascicolo dell'incidente per tutta la durata delle verifiche (minimo 12 mesi per un SEV-1, secondo indicazioni Legal).

---

## 7. Rientro (rollback) e criteri di riapertura

Il rientro è un **cambiamento a sé**, non un semplice `enabled: false`. È consentito solo se tutti i criteri seguenti sono soddisfatti:

- [ ] La causa radice è identificata e documentata (oppure esiste mitigazione approvata da AI Governance Committee per SEV-1).
- [ ] Le azioni correttive sono state applicate e verificate (fix del prompt/modello/dati/policy).
- [ ] L'eval suite è verde: accuracy ≥ 98% sui campi critici e F1 ≥ 0,97 sul golden set; nessuna regressione su prompt injection/DLP.
- [ ] Test di riattivazione riuscito su un massimo del 5% del traffico per almeno 30 minuti (canary), con Human-in-the-loop al 100% in quella finestra.
- [ ] DLP e budget token verificati; Token Ledger riprende a registrare correttamente.
- [ ] Approvazione del Committee per SEV-1/SEV-2; per SEV-3 approvazione dell'AI Product Owner.
- [ ] Comunicazione a Operations e customer service; coda manuale riassorbibile o rielaborazione pianificata.

**Procedura di rientro:**

1. Aprire PR GitOps con `killSwitch.enabled: false`, `activation` compilata con `restoredAt` e `restorationApprovedBy`.
2. Abilitare il feature flag solo per il gruppo canary (5% traffico) e monitorare per 30 minuti: error rate, qualità, costo, DLP.
3. Se i segnali restano nella norma, portare il traffico al 100% e chiudere il ticket con un riepilogo.
4. Se ricompare lo stesso segnale, riattivare **immediatamente L1** e non tentare un secondo rientro senza nuova analisi.

**Post-incident review:** entro 5 giorni per SEV-1, 10 giorni per SEV-2. La review produce azioni correttive con owner e scadenza, aggiornamento della checklist/runbook e, se necessario, una proposta di modifica alle policy `policies/ai-guardrails.rego` con PR approvata da Security/AI Governance.

---

## 8. Cosa NON fare

- Non chiamare il provider direttamente con chiavi applicative o creare una corsia preferenziale per aggirare il gateway.
- Non cancellare log, tracce o evidenze; non modificare il registro degli use case per nascondere l'incidente.
- Non cambiare modello, prompt o routing in produzione senza PR e senza eval.
- Non usare un provider non in allowlist, nemmeno per test o per "emergenza".
- Non lasciare la coda manuale senza owner: ogni documento in attesa ha un ticket e un referente Operations.
- Non riaprire il traffico al 100% senza periodo canary e senza evidenza dell'eval.

---

## 9. Test periodico del kill switch

**Frequenza:** prima del go-live, poi ogni 6 mesi, più un test straordinario dopo ogni modifica al gateway o al modello. Il test va eseguito in staging con dataset sintetico e, per la verifica di latenza, con misurazione del tempo di blocco.

**Checklist di test:**

1. Simulare l'attivazione L1 con un ticket di test (`INC-TEST-YYYY-NNN`): misurare il tempo tra merge e primo 403 (target ≤ 30 s).
2. Verificare il fallback manuale lato applicazione e il messaggio utente.
3. Verificare `0` chiamate al provider dopo il blocco e `0` record di costo nel Token Ledger dopo l'attivazione.
4. Ripetere per L2 (blocco di una versione modello) e L3 (blocco provider con routing sul fallback EU).
5. Verificare la procedura di rientro con canary 5% e controllo eval.
6. Allegare evidenze e registrare l'esito nella tabella seguente; un test fallito è un incidente SEV-2.

### 9.1 Registro dei test

| Data | Livello testato | Ambiente | Tempo di blocco | Esito | Azioni / ticket | Eseguito da |
|---|---|---|---|---|---|---|
| 2027-03-20 | L1 + fallback | Staging | 22 s | ✅ Superato | — | Platform + Ops |
| 2027-09-15 | L1/L2/L3 | Staging | — | Da eseguire | — | AI Product Owner |
| 2028-03-15 | L1 + canary rientro | Staging | — | Da eseguire | — | AI Product Owner |

---

## 10. Collegamenti

- AI Governance, incidenti e guardrail → [`docs/04-finops-ai-governance.md`](../04-finops-ai-governance.md) §5–6
- AI Gateway e modello di riferimento → [`docs/03-target-architecture.md`](../03-target-architecture.md) §7
- ADR guardrail AI e token → [`adr/0004-ai-token-guardrails.md`](../../adr/0004-ai-token-guardrails.md)
- Intake del caso d'uso → [`templates/ai-use-case-intake.yaml`](../../templates/ai-use-case-intake.yaml)
- Policy AI as code → [`policies/ai-guardrails.rego`](../../policies/ai-guardrails.rego)
- Architecture Review e waiver → [`docs/06-architecture-review-governance.md`](../06-architecture-review-governance.md) §6
- Roadmap (migrazione A29 nel Q1 2027) → [`docs/05-roadmap-phases.md`](../05-roadmap-phases.md)
- Indice runbook → [`docs/runbooks/README.md`](README.md)
