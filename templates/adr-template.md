# ADR-NNNN — Titolo breve della decisione

| Campo | Valore |
|---|---|
| **Stato** | Proposed / Accepted / Superseded by ADR-XXXX / Deprecated |
| **Data** | YYYY-MM-DD |
| **Decisori** | Ruoli/funzioni che hanno approvato |
| **Capacità impattate** | C01–C20 |
| **Servizi / applicazioni** | A01–A30, S1–S8, piattaforme |
| **ADR collegati** | ADR-XXXX, ... |
| **Guardrail impattati** | `API-001`, `SEC-002`, `FIN-001`, `AI-004`, ... |

---

## 1. Contesto

Descrivere la situazione attuale, i vincoli (normativi, economici, operativi, temporali) e perché la decisione è necessaria **ora**. Includere numeri verificabili e la fonte (CSV APM, FinOps, SLO, audit).

## 2. Driver della decisione

1. ...
2. ...
3. ...

## 3. Opzioni valutate

| Opzione | Descrizione | Costo / TCO (stima) | Valutazione |
|---|---|---:|---|
| **A — ...** | ... | ... | ... |
| **B — ... (scelta)** | ... | ... | ... |
| **C — ...** | ... | ... | ... |

> Includere sempre l'opzione "non fare nulla" o "status quo" e almeno un'alternativa realistica. Dichiarare le assunzioni e la fonte delle stime.

## 4. Decisione

Descrivere la decisione in modo prescrittivo: cosa si fa, cosa non si fa, perimetro, standard, responsabilità, tempi. Se la decisione ha più parti, numerarle.

## 5. Conseguenze

### Positive

- ...

### Negative e trade-off

| Trade-off | Impatto | Mitigazione |
|---|---|---|
| ... | Alto / Medio / Basso | ... |

## 6. Ritorno economico

| Voce | Valore | Note / fonte |
|---|---:|---|
| Beneficio run-rate / TCO | ... | ... |
| One-off | ... | ... |
| Payback / NPV | ... | ... |
| Benefici non monetizzati | ... | ... |

> **Attenzione ai doppi conteggi:** indicare se il beneficio è già incluso nel business case APM (€19,82M di run-rate a regime) oppure è un upside non conteggiato nel NPV base.

## 7. Guardrail e implementazione

| Guardrail / controllo | Implementazione | Evidenza |
|---|---|---|
| `...` | ... | ... |

**Piano di adozione:** fasi, owner, date, dipendenze, exit criteria.

## 8. Trigger di rivalutazione

- ...

## 9. Collegamenti

- Business case / APM: ...
- Architettura target: ...
- FinOps / AI Governance: ...
- Policy: ...
- Indice ADR: [`adr/README.md`](README.md)

---

## Checklist di completezza

- [ ] Contesto con numeri e fonti
- [ ] Almeno 3 opzioni (incluso status quo) con costi/trade-off
- [ ] Decisione prescrittiva e perimetro
- [ ] Conseguenze positive e negative con mitigazioni
- [ ] Ritorno economico con assenza di doppi conteggi
- [ ] Guardrail, implementazione e trigger di rivalutazione
- [ ] Link a capacità, servizi, policy e ADR collegati
