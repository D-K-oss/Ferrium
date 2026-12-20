# Template operativi — Ferrium Logistics

Template versionati per rendere **ripetibile** il governo dell'architettura: richieste, decisioni, contratti e intake AI. Tutti i file sono in formato Markdown o YAML, versionati nel repository e validati da [`scripts/validate_repo.py`](../scripts/validate_repo.py).

| Template | Quando si usa | Output atteso | Riferimento |
|---|---|---|---|
| [`adr-template.md`](adr-template.md) | Decisione strutturale o trasversale: standard API/eventi, provider, piattaforma dati, AI, costo > €50k/anno o impatto Tier 0 | ADR numerato in [`adr/`](../adr/) con stato, opzioni, trade-off, ritorno economico, guardrail e trigger di rivalutazione | [`docs/06` §7.1](../docs/06-architecture-review-governance.md#71-adr), [`adr/README.md`](../adr/README.md) |
| [`architecture-review-request.yaml`](architecture-review-request.yaml) | Nuovo servizio, modifica Tier 0/1, cambiamento cross-dominio, rinnovo/ritiro applicativo, richiesta di waiver | Richiesta classificata automaticamente per tier (0/1/2/3) e sottoposta agli SLA di review | [`docs/06` §4](../docs/06-architecture-review-governance.md#4-processo-di-architecture-review) |
| [`architecture-contract.md`](architecture-contract.md) | Dopo l'approvazione della review, prima del go-live in produzione | Contratto di servizio/API/data product: SLO, dati, sicurezza, FinOps, resilienza e condizioni di review | [`docs/06` §7.2](../docs/06-architecture-review-governance.md#72-architecture-contract) |
| [`ai-use-case-intake.yaml`](ai-use-case-intake.yaml) | Prima di sviluppare, acquistare o integrare qualunque use case AI | Registro AI, classificazione del rischio R1–R3, budget token, eval e controlli sull'AI Gateway | [`docs/04` §5](../docs/04-finops-ai-governance.md#5-ai-governance), [`policies/ai-guardrails.rego`](../policies/ai-guardrails.rego) |

## Regole d'uso

1. **Un solo intake.** La richiesta di review contiene già i dati FinOps, sicurezza, dati e resilienza: i pareri sono parallelizzati dentro lo stesso SLA, non duplicati su più canali.
2. **Compilazione completa.** Una richiesta con campi obbligatori mancanti non entra in review: la pipeline automatica la respinge con l'elenco dei guardrail violati.
3. **Policy as code.** I guardrail sono implementati in [`policies/`](../policies/) (Rego/OPA) e nella policy FinOps [`policies/finops/tagging-policy.yaml`](../policies/finops/tagging-policy.yaml). Il testo di questo README non sostituisce le policy.
4. **Issue template.** Le richieste possono essere aperte tramite i form GitHub in [`.github/ISSUE_TEMPLATE/`](../.github/ISSUE_TEMPLATE/): `architecture-review.yml` e `ai-use-case.yml`.
5. **Esiti.** Ogni decisione produce un'entry nel decision record (`AR-YYYY-NNN`), un ADR se strutturale, un Architecture Contract se si va in produzione e, se necessario, un waiver con scadenza massima 90 giorni registrato in [`governance/waiver-register.yaml`](../governance/waiver-register.yaml).
6. **Rivalidazione.** Le condizioni di review hanno owner e data; le richieste Tier 3 sono rivalidate a 12 mesi, oppure prima se cambia costo (>15%), classificazione del dato, provider, SLO o dopo un incidente SEV-1/2.

## Validazione ed esempi

```bash
# Validazione di struttura, YAML, link, CSV, ArchiMate, policy e registro waiver
python scripts/validate_repo.py

# Test delle policy (richiede OPA: https://www.openpolicyagent.org/docs/latest/cli/)
opa test policies -v
```

Esempio di richiesta compilata: [`templates/architecture-review-request.yaml`](architecture-review-request.yaml) (servizio `lastmile-pod-api`, capability C05/C06).
Esempio di intake AI compilato: [`templates/ai-use-case-intake.yaml`](ai-use-case-intake.yaml) (use case `UC-014-document-extraction`, migrazione del pilota A29 DocsAI).

## Collegamenti

- Processo e SLA di Architecture Review → [`docs/06-architecture-review-governance.md`](../docs/06-architecture-review-governance.md)
- Guardrail FinOps e AI → [`docs/04-finops-ai-governance.md`](../docs/04-finops-ai-governance.md)
- ADR adottati → [`adr/README.md`](../adr/README.md)
- Policy e test → [`policies/`](../policies/)
