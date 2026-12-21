#!/usr/bin/env python3
"""Validazione end-to-end del repository Ferrium Blueprint.

Controlla, senza accesso alla rete:
  1. struttura        — presenza dei deliverable obbligatori
  2. link             — link interni nei documenti Markdown
  3. apm              — dataset APM (30 app), formula priorità, decisioni, totali, quick win
  4. capacita         — Business Capability Map (20 capacità C01–C20, 4 domini) e copertura
  5. numeri           — coerenza dei numeri chiave tra README, documenti, ADR e template
  6. yaml             — parsing YAML e regole di template, compose, CI, tagging policy
  7. opa              — test Rego/OPA delle policy (saltato con avviso se OPA non è disponibile)
  8. archimate        — modello ArchiMate nativo, SVG, PNG, diagrammi C4 Mermaid
  9. hosting          — Dockerfile, Nginx, manifest Kubernetes/OpenShift, smoke test
 10. governance      — ADR, guardrail in docs/06, registro waiver (scadenza max 90 giorni)

Uso:
    python scripts/validate_repo.py                 # validazione completa
    python scripts/validate_repo.py --require-opa   # in CI: OPA obbligatorio
    python scripts/validate_repo.py --skip-opa --no-kustomize

Opzioni:
    --opa PATH        binario OPA esplicito (altrimenti OPA_BIN, PATH, %TEMP%/opa.exe)
    --require-opa     fallisce se OPA non è disponibile
    --skip-opa        non esegue i test OPA
    --no-kustomize    non esegue `kubectl kustomize` anche se kubectl è installato
    --debug           rilancia le eccezioni inattese (per il debug)

Exit code 0 se tutti i controlli passano, 1 se almeno un controllo fallisce.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    print("ERRORE: PyYAML è richiesto (pip install 'PyYAML>=6.0,<7').", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# Costanti del blueprint
# --------------------------------------------------------------------------
DOMAINS = ["Core Logistics", "Commercial & Customer", "Corporate Services", "Data & Technology"]
ACTIONS = ["Retire", "Consolidate", "Modernize", "Retain"]
CAPABILITY_IDS = [f"C{i:02d}" for i in range(1, 21)]
APP_IDS = [f"A{i:02d}" for i in range(1, 31)]

CSV_HEADER = [
    "app_id", "application", "capability_ids", "domain", "owner", "current_hosting", "tech_stack",
    "lifecycle_status", "annual_run_cost_eur_k", "business_value_1_5", "strategic_fit_1_5",
    "technical_risk_1_5", "data_sensitivity_1_5", "integration_count", "last_major_update_months",
    "action", "q1_decision", "q1_execution_scope", "q1_spend_eur_k", "target_state",
    "completion_quarter", "one_off_cost_eur_k", "target_run_cost_eur_k", "annual_run_savings_eur_k",
    "priority_score", "rationale",
]

EXPECTED_ACTIONS = {
    "Retire": dict(n=4, cur=3100, tgt=0, sav=3100, one=940, q1=510),
    "Consolidate": dict(n=7, cur=6800, tgt=1030, sav=5770, one=3340, q1=1240),
    "Modernize": dict(n=11, cur=32200, tgt=21250, sav=10950, one=22300, q1=4050),
    "Retain": dict(n=8, cur=8750, tgt=8750, sav=0, one=0, q1=0),
}
EXPECTED_DOMAINS = {
    "Core Logistics": dict(n=9, cur=21400, tgt=12850, sav=8550),
    "Commercial & Customer": dict(n=6, cur=8100, tgt=4550, sav=3550),
    "Corporate Services": dict(n=5, cur=8450, tgt=7100, sav=1350),
    "Data & Technology": dict(n=10, cur=12900, tgt=6530, sav=6370),
}
EXPECTED_TOTALS = dict(n=30, cur=50850, tgt=31030, sav=19820, one=26580, q1=5800)
EXPECTED_ONE_OFF_BY_YEAR = {2027: 15580, 2028: 11000}
QUICK_WINS = ["A09", "A15", "A26", "A29"]

ADR_FILES = [
    "0001-buy-vs-build-customer-identity.md",
    "0002-api-gateway-and-event-standard.md",
    "0003-cloud-provider-eu-landing-zone.md",
    "0004-ai-token-guardrails.md",
    "0005-lakehouse-data-products.md",
    "0006-strangler-composable-core.md",
    "0007-finops-showback-chargeback.md",
    "0008-lightweight-architecture-review.md",
]
ADR_HEADINGS = [
    "## 1. Contesto",
    "## 2. Driver della decisione",
    "## 3. Opzioni valutate",
    "## 4. Decisione",
    "## 5. Conseguenze",
    "## 6. Ritorno economico",
    "## 7. Guardrail e implementazione",
    "## 8. Trigger di rivalutazione",
    "## 9. Collegamenti",
]

REQUIRED_FILES = [
    "README.md", "Logo.jpeg", "LICENSE", "Makefile", "Dockerfile", "compose.yaml",
    ".dockerignore", ".gitignore",
    "docs/01-business-capability-map.md",
    "docs/02-apm-model.md",
    "docs/02-apm-rationalization.csv",
    "docs/03-target-architecture.md",
    "docs/04-finops-ai-governance.md",
    "docs/05-roadmap-phases.md",
    "docs/06-architecture-review-governance.md",
    "docs/07-togaf10-adm-mapping.md",
    "docs/runbooks/README.md",
    "docs/runbooks/kill-switch-docsai.md",
    "diagrams/c4-context.mmd",
    "diagrams/c4-containers.mmd",
    "diagrams/archimate-model.archimate",
    "diagrams/archimate-model.svg",
    "diagrams/archimate-model.png",
    "diagrams/apm-decision-flow.mmd",
    "diagrams/migration-sequence.mmd",
    "diagrams/finops-ai-guardrails.mmd",
    "diagrams/review-workflow.mmd",
    "adr/README.md",
    *[f"adr/{name}" for name in ADR_FILES],
    "templates/README.md",
    "templates/adr-template.md",
    "templates/architecture-review-request.yaml",
    "templates/architecture-contract.md",
    "templates/ai-use-case-intake.yaml",
    "policies/architecture-guardrails.rego",
    "policies/architecture_guardrails_test.rego",
    "policies/ai-guardrails.rego",
    "policies/ai_guardrails_test.rego",
    "policies/finops/tagging-policy.yaml",
    "governance/waiver-register.yaml",
    "scripts/build_site.py",
    "scripts/export_archimate_png.py",
    "scripts/generate_archimate.py",
    "scripts/validate_repo.py",
    "scripts/smoke_container.sh",
    "scripts/fonts/DejaVuSans.ttf",
    "scripts/fonts/DejaVuSans-Bold.ttf",
    "scripts/fonts/LICENSE-DejaVu.txt",
    "nginx/default.conf",
    "site/assets/styles.css",
    "site/assets/app.js",
    "site/assets/logo-mark.png",
    "site/assets/favicon.png",
    "site/assets/vendor/mermaid.min.js",
    "site/assets/vendor/mermaid.LICENSE.txt",
    "deploy/kubernetes/kustomization.yaml",
    "deploy/kubernetes/namespace.yaml",
    "deploy/kubernetes/serviceaccount.yaml",
    "deploy/kubernetes/deployment.yaml",
    "deploy/kubernetes/service.yaml",
    "deploy/kubernetes/ingress.yaml",
    "deploy/kubernetes/hpa.yaml",
    "deploy/kubernetes/pdb.yaml",
    "deploy/kubernetes/networkpolicy-default-deny.yaml",
    "deploy/kubernetes/networkpolicy-allow.yaml",
    "deploy/openshift/kustomization.yaml",
    "deploy/openshift/namespace.yaml",
    "deploy/openshift/serviceaccount.yaml",
    "deploy/openshift/imagestream.yaml",
    "deploy/openshift/buildconfig.yaml",
    "deploy/openshift/deployment.yaml",
    "deploy/openshift/service.yaml",
    "deploy/openshift/route.yaml",
    "deploy/openshift/pdb.yaml",
    "deploy/openshift/networkpolicy-default-deny.yaml",
    "deploy/openshift/networkpolicy-allow.yaml",
    ".github/workflows/ci.yml",
    ".github/pull_request_template.md",
    ".github/ISSUE_TEMPLATE/architecture-review.yml",
    ".github/ISSUE_TEMPLATE/ai-use-case.yml",
    ".github/ISSUE_TEMPLATE/config.yml",
]

KEY_FIGURES = {
    "README.md": [
        "19,82", "26,58", "50,85", "84,0", "14,22", "1,62", "32,38", "4,32", "37,26", "76,90",
        "50,32", "10,68", "3,22", "15,58", "11,00", "5,80", "3,8", "2,0M", "0,46", "0,82",
        "39%", "18,6",
    ],
    "docs/02-apm-model.md": [
        "19,82", "31,03", "26,58", "50,85", "84,0", "14,22", "1,62", "40,2%", "189,3%", "32,38",
        "4,32", "37,26", "76,90", "50,32", "10,68", "3,22", "15,58", "11,00", "5,80", "3,8",
        "2,0M", "67,6", "0,46", "0,82", "18,6", "20,6", "27,1", "28,8", "15,3", "510", "1.620",
    ],
    "docs/03-target-architecture.md": ["19,82", "14,22", "1,62", "2,0M", "39%"],
    "docs/04-finops-ai-governance.md": [
        "19,82", "31,03", "50,85", "84,0", "14,22", "3,22", "2,0M", "67,6", "0,46", "0,82",
        "18,6", "14,9",
    ],
    "docs/05-roadmap-phases.md": [
        "19,82", "26,58", "14,22", "1,62", "37,26", "10,68", "3,22", "15,58", "11,00", "5,80", "0,82",
    ],
    "docs/07-togaf10-adm-mapping.md": [
        "19,82", "26,58", "14,22", "3,22", "15,58", "11,00", "5,80", "39%",
    ],
    "adr/0002-api-gateway-and-event-standard.md": ["19,82"],
    "adr/0003-cloud-provider-eu-landing-zone.md": ["31,03", "26,58", "50,85", "18,6", "14,9"],
    "adr/0004-ai-token-guardrails.md": ["31,03", "32,38", "2,0M"],
    "adr/0005-lakehouse-data-products.md": ["31,03", "26,58", "3,8"],
    "adr/0006-strangler-composable-core.md": ["19,82", "31,03", "26,58", "14,22", "1,62"],
    "adr/0007-finops-showback-chargeback.md": [
        "19,82", "50,85", "84,0", "2,0M", "0,46", "0,82", "18,6", "14,9",
    ],
    "adr/0008-lightweight-architecture-review.md": ["19,82"],
}

REQUIRED_TERMS = {
    "docs/02-apm-model.md": ["Retire", "Consolidate", "Modernize", "Retain", "quick win"],
    "docs/03-target-architecture.md": [
        "OpenAPI 3.1", "AsyncAPI 3.0", "Strangler", "Kong Gateway Enterprise", "Azure Event Hubs",
        "Databricks", "Delta Lake", "Unity Catalog", "Entra", "Azure OpenAI", "FREIGHT-ONE",
        "Q4 2028", "Kafka API", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8",
    ],
    "docs/04-finops-ai-governance.md": [
        "Token Ledger", "AI Gateway", "kill switch", "FOCUS", "GDPR", "EU AI Act", "NIS2", "64%",
        "showback", "chargeback", "DPIA", "FRIA", "UC-014", "AI-001", "AI-002", "AI-003",
        "AI-004", "AI-005", "DATA-001", "FIN-001", "FIN-002", "RES-001", "RES-002", "SEC-001",
        "SEC-002", "ai-use-case-intake.yaml", ".github/ISSUE_TEMPLATE/ai-use-case.yml",
    ],
    "docs/05-roadmap-phases.md": [
        "Phase 1", "Phase 2", "Phase 3", "Gate 0", "Gate 1", "Gate 2", "Gate 3", "Gate 4",
        "Wave 1", "Wave 2",
    ],
    "docs/06-architecture-review-governance.md": [
        "Tier 0", "Tier 1", "Tier 2", "Tier 3", "2 giorni", "5 giorni", "10 giorni", "90 giorni",
        "renewalAllowed: false", "waiver-register.yaml", ".github/ISSUE_TEMPLATE/",
        "templates/architecture-review-request.yaml", "templates/architecture-contract.md",
        "templates/adr-template.md",
    ],
    "docs/07-togaf10-adm-mapping.md": [
        "TOGAF", "Preliminary", "Architecture Vision", "Business Architecture", "Information Systems",
        "Technology Architecture", "Opportunities", "Migration Planning", "Implementation Governance",
        "Architecture Change Management", "Requirements Management", "ADM",
    ],
    "README.md": [
        "Docker", "Kubernetes", "OpenShift", "docker compose", "validate_repo.py", "build_site.py",
        "MIT", "LICENSE", "runbooks", "governance", "policies", "templates", "Makefile",
        "smoke_container.sh",
    ],
    "templates/adr-template.md": ADR_HEADINGS,
    "templates/architecture-contract.md": [
        "SLO", "FinOps", "API", "AI", "owner", "Guardrail", "RTO", "RPO", "DPIA",
    ],
    "docs/runbooks/README.md": ["kill-switch-docsai.md", "Tier 0", "Black Week", "A01"],
    "docs/runbooks/kill-switch-docsai.md": [
        "docs-ai", "UC-014-document-extraction", "L1", "L2", "L3", "AI-004", "Rientro", "Evidenze",
        "Test periodico del kill switch",
    ],
}

TAG_KEYS = [
    "cost_center", "capability_id", "product_team", "service", "environment", "owner",
    "data_classification", "budget_code",
]

# --------------------------------------------------------------------------
# Helper
# --------------------------------------------------------------------------
def read_text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def load_yaml(rel: str):
    return yaml.safe_load(read_text(rel))


def parse_capabilities() -> list[tuple[str, str, str]]:
    """Righe della tabella capacità in docs/01: (id, dominio, nome)."""
    text = read_text("docs/01-business-capability-map.md")
    pattern = re.compile(
        r"^\|\s*\*{0,2}(C\d\d)\*{0,2}\s*\|\s*(Core Logistics|Commercial & Customer|Corporate Services|Data & Technology)"
        r"\s*\|\s*\*{0,2}([^|]+?)\*{0,2}\s*\|",
        re.M,
    )
    return [(m.group(1), m.group(2), m.group(3).strip()) for m in pattern.finditer(text)]


def find_opa(explicit: str | None) -> str | None:
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("OPA_BIN")
    if env:
        candidates.append(env)
    which = shutil.which("opa")
    if which:
        candidates.append(which)
    temp = Path(tempfile.gettempdir())
    candidates += [str(temp / "opa.exe"), str(temp / "opa"), str(ROOT / "opa.exe")]
    for cand in candidates:
        path = Path(cand)
        if path.is_file():
            return str(path)
    return None


def local_name(tag: str) -> str:
    return tag.split("}")[-1] if "}" in tag else tag


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------
class Report:
    def __init__(self) -> None:
        self.section = "generale"
        self.stats: "OrderedDict[str, dict[str, int]]" = OrderedDict()
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def start(self, name: str) -> None:
        self.section = name
        self.stats.setdefault(name, {"checks": 0, "errors": 0})

    def ok(self, cond: object, msg: str) -> bool:
        st = self.stats.setdefault(self.section, {"checks": 0, "errors": 0})
        st["checks"] += 1
        if not cond:
            st["errors"] += 1
            self.errors.append(f"[{self.section}] {msg}")
            return False
        return True

    def warn(self, msg: str) -> None:
        self.warnings.append(f"[{self.section}] {msg}")


def run_section(report: Report, name: str, func, *args, debug: bool = False):
    report.start(name)
    try:
        return func(report, *args)
    except Exception as exc:  # noqa: BLE001 - una sezione non deve bloccare le altre
        if debug:
            raise
        report.ok(False, f"eccezione inattesa: {type(exc).__name__}: {exc}")
        return None


# --------------------------------------------------------------------------
# 1. Struttura
# --------------------------------------------------------------------------
def check_structure(report: Report) -> None:
    missing = []
    empty = []
    for rel in REQUIRED_FILES:
        path = ROOT / rel
        if not path.is_file():
            missing.append(rel)
        elif path.stat().st_size == 0:
            empty.append(rel)
    report.ok(not missing, "file obbligatori mancanti: " + ", ".join(missing))
    report.ok(not empty, "file obbligatori vuoti: " + ", ".join(empty))
    extra_adr = sorted(p.name for p in (ROOT / "adr").glob("0*.md") if p.name not in ADR_FILES)
    report.ok(not extra_adr, "ADR non previsti dall'indice: " + ", ".join(extra_adr))


# --------------------------------------------------------------------------
# 2. Link interni Markdown
# --------------------------------------------------------------------------
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PARTS = {"dist", ".git", "node_modules", "__pycache__"}


def check_links(report: Report) -> None:
    broken: list[str] = []
    checked = 0
    for path in sorted(ROOT.rglob("*.md")):
        if any(part in SKIP_PARTS for part in path.parts):
            continue
        text = path.read_text(encoding="utf-8")
        rel_doc = path.relative_to(ROOT).as_posix()
        for m in LINK_RE.finditer(text):
            target = m.group(1).strip()
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            if target.startswith(("http://", "https://", "mailto:", "tel:", "#")):
                continue
            clean = urllib.parse.unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not clean:
                continue
            checked += 1
            resolved = (path.parent / clean).resolve()
            try:
                resolved.relative_to(ROOT)
            except ValueError:
                broken.append(f"{rel_doc} -> {target} (fuori dal repository)")
                continue
            if not resolved.exists():
                broken.append(f"{rel_doc} -> {target}")
    report.ok(not broken, "link interni non risolti:\n    - " + "\n    - ".join(broken))
    report.ok(checked >= 150, f"attesi almeno 150 link interni verificati, trovati {checked}")


# --------------------------------------------------------------------------
# 3. APM — dataset, formula priorità, regole di decisione, totali, quick win
# --------------------------------------------------------------------------
def _aggregate(metrics: list[dict], key: str) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(
        lambda: {"n": 0, "cur": 0, "tgt": 0, "sav": 0, "one": 0, "q1": 0}
    )
    for m in metrics:
        bucket = out[m[key]]
        bucket["n"] += 1
        bucket["cur"] += m["cur"]
        bucket["tgt"] += m["tgt"]
        bucket["sav"] += m["sav"]
        bucket["one"] += m["one"]
        bucket["q1"] += m["q1"]
    return dict(out)


def check_apm(report: Report) -> list[dict]:
    path = ROOT / "docs/02-apm-rationalization.csv"
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        rows = list(reader)

    report.ok(header == CSV_HEADER, f"intestazione CSV inattesa: {header}")
    report.ok(len(rows) == 30, f"attese 30 righe applicazione, trovate {len(rows)}")

    ids = [(r.get("app_id") or "").strip() for r in rows]
    report.ok(ids == APP_IDS, f"app_id devono essere A01..A30 in ordine; differenze: "
                              f"mancanti={sorted(set(APP_IDS) - set(ids))}, extra={sorted(set(ids) - set(APP_IDS))}, duplicati={[k for k, v in Counter(ids).items() if v > 1]}")
    names = [(r.get("application") or "").strip() for r in rows]
    report.ok(all(names) and len(set(names)) == len(names) == 30, "nomi applicazione mancanti o duplicati")

    metrics: list[dict] = []
    for row in rows:
        app = (row.get("app_id") or "?").strip()
        errs: list[str] = []
        if None in row or any(v is None for v in row.values()):
            errs.append("riga con numero di colonne diverso dall'intestazione")
        empty = [k for k in CSV_HEADER if not (row.get(k) or "").strip()]
        if empty:
            errs.append("campi vuoti: " + ", ".join(empty))

        def to_int(key: str, lo: int | None = None) -> int | None:
            raw = (row.get(key) or "").strip()
            try:
                val = int(raw)
            except ValueError:
                errs.append(f"{key} non intero ('{raw}')")
                return None
            if lo is not None and val < lo:
                errs.append(f"{key}={val} < {lo}")
            return val

        action = (row.get("action") or "").strip()
        domain = (row.get("domain") or "").strip()
        if action not in ACTIONS:
            errs.append(f"action non valida ('{action}')")
        if domain not in DOMAINS:
            errs.append(f"domain non valido ('{domain}')")

        cap_raw = (row.get("capability_ids") or "").strip()
        caps = cap_raw.split(";") if cap_raw else []
        if not re.fullmatch(r"C\d\d(;C\d\d)*", cap_raw):
            errs.append(f"capability_ids non valido ('{cap_raw}')")
        if any(c not in CAPABILITY_IDS for c in caps):
            errs.append(f"capability_ids con ID sconosciuti ('{cap_raw}')")
        if len(caps) != len(set(caps)):
            errs.append(f"capability_ids duplicati ('{cap_raw}')")

        cur = to_int("annual_run_cost_eur_k", 0)
        one = to_int("one_off_cost_eur_k", 0)
        tgt = to_int("target_run_cost_eur_k", 0)
        sav = to_int("annual_run_savings_eur_k")
        q1 = to_int("q1_spend_eur_k", 0)
        bv = to_int("business_value_1_5")
        sf = to_int("strategic_fit_1_5")
        tr = to_int("technical_risk_1_5")
        ds = to_int("data_sensitivity_1_5")
        integ = to_int("integration_count", 0)
        age = to_int("last_major_update_months", 0)
        for key, val in (("business_value_1_5", bv), ("strategic_fit_1_5", sf),
                         ("technical_risk_1_5", tr), ("data_sensitivity_1_5", ds)):
            if val is not None and not 1 <= val <= 5:
                errs.append(f"{key}={val} fuori scala 1–5")
        try:
            prio = float((row.get("priority_score") or "").strip())
        except ValueError:
            prio = None
            errs.append("priority_score non numerico")

        if None not in (cur, tgt, sav) and tgt != cur - sav:
            errs.append(f"target_run_cost ({tgt}) != run as-is ({cur}) - risparmio ({sav})")

        if None not in (cur, bv, sf, tr) and prio is not None:
            cp = min(5.0, cur / 2000.0)
            calc = 20 * (0.40 * bv + 0.20 * sf + 0.25 * tr + 0.15 * cp)
            if abs(calc - prio) > 0.05:
                errs.append(f"priority_score={prio} incoerente con formula ({calc:.2f})")

        quarter = (row.get("completion_quarter") or "").strip()
        decision = (row.get("q1_decision") or "").strip()
        if action == "Retain":
            if quarter != "Retain":
                errs.append(f"Retain con completion_quarter '{quarter}' (atteso 'Retain')")
            if one != 0:
                errs.append(f"Retain con one_off={one} (atteso 0)")
            if q1 != 0:
                errs.append(f"Retain con q1_spend={q1} (atteso 0)")
            if sav != 0:
                errs.append(f"Retain con savings={sav} (atteso 0)")
            if not decision.startswith("Retain"):
                errs.append(f"q1_decision Retain inattesa: '{decision}'")
        elif action in ACTIONS:
            if not re.fullmatch(r"Q[1-4] 20(?:27|28)", quarter):
                errs.append(f"completion_quarter non valido per {action}: '{quarter}'")
            if not decision.startswith(f"Approva {action}"):
                errs.append(f"q1_decision incoerente con action {action}: '{decision}'")
            if not one or one <= 0:
                errs.append(f"{action} senza one-off positivo")
            if not q1 or q1 <= 0:
                errs.append(f"{action} senza spesa Q1 positiva")
        if action == "Retire":
            if tgt != 0:
                errs.append(f"Retire con target_run_cost={tgt} (atteso 0)")
            if None not in (cur, sav) and sav != cur:
                errs.append(f"Retire con savings={sav} != run as-is ({cur})")
        if None not in (bv, sf, tr):
            retire_rule = bv <= 2 and sf <= 2
            if action == "Retire" and not retire_rule:
                errs.append("Retire richiede BV<=2 e SF<=2")
            if action == "Retain" and (retire_rule or tr >= 4):
                errs.append("Retain incompatibile con regole Retire/Modernize (TR>=4 o BV/SF<=2)")
            if action == "Consolidate" and not (sf <= 3 and bv >= 3):
                errs.append("Consolidate richiede SF<=3 e BV>=3")
            if action == "Modernize" and (retire_rule or not (bv >= 4 or tr >= 4) or tr < 3):
                errs.append("Modernize incoerente con BV/TR (atteso BV>=4 o TR>=4, TR>=3)")

        if errs:
            report.ok(False, f"{app}: " + "; ".join(errs))
        else:
            report.ok(True, "")
            metrics.append({
                "app_id": app, "domain": domain, "action": action, "quarter": quarter,
                "capability_ids": caps, "cur": cur, "tgt": tgt, "sav": sav, "one": one, "q1": q1,
                "priority": prio,
            })

    if len(metrics) != 30:
        report.ok(False, f"totali non verificabili: solo {len(metrics)}/30 righe valide")
        return metrics

    totals_raw = _aggregate(metrics, "domain")
    totals = {"Totale": {
        "n": sum(m["n"] for m in totals_raw.values()),
        "cur": sum(m["cur"] for m in totals_raw.values()),
        "tgt": sum(m["tgt"] for m in totals_raw.values()),
        "sav": sum(m["sav"] for m in totals_raw.values()),
        "one": sum(m["one"] for m in totals_raw.values()),
        "q1": sum(m["q1"] for m in totals_raw.values()),
    }}
    for key, expected in EXPECTED_TOTALS.items():
        report.ok(totals["Totale"][key] == expected,
                  f"totale {key}={totals['Totale'][key]}, atteso {expected}")

    actions = _aggregate(metrics, "action")
    for action, exp in EXPECTED_ACTIONS.items():
        got = actions.get(action, {"n": 0, "cur": 0, "tgt": 0, "sav": 0, "one": 0, "q1": 0})
        for key, expected in exp.items():
            report.ok(got[key] == expected,
                      f"azione {action} {key}={got[key]}, atteso {expected}")
        report.ok(got["cur"] - got["tgt"] == got["sav"], f"azione {action}: run as-is - target != risparmio")
        report.ok(got["n"] == sum(1 for m in metrics if m["action"] == action),
                  f"azione {action}: conteggio applicazioni incoerente")
    report.ok(set(actions) == set(ACTIONS), f"azioni presenti inattese: {sorted(set(actions))}")

    domains = _aggregate(metrics, "domain")
    for domain, exp in EXPECTED_DOMAINS.items():
        got = domains.get(domain, {"n": 0, "cur": 0, "tgt": 0, "sav": 0, "one": 0, "q1": 0})
        for key, expected in exp.items():
            report.ok(got[key] == expected, f"dominio {domain} {key}={got[key]}, atteso {expected}")
        report.ok(got["cur"] - got["tgt"] == got["sav"], f"dominio {domain}: run as-is - target != risparmio")
    report.ok(set(domains) == set(DOMAINS), f"domini presenti inattesi: {sorted(set(domains))}")

    one_by_year: dict[int, int] = defaultdict(int)
    for m in metrics:
        if m["action"] != "Retain":
            mm = re.fullmatch(r"Q[1-4] (20\d\d)", m["quarter"])
            if mm:
                one_by_year[int(mm.group(1))] += m["one"]
    for year, expected in EXPECTED_ONE_OFF_BY_YEAR.items():
        report.ok(one_by_year.get(year, 0) == expected,
                  f"one-off {year}={one_by_year.get(year, 0)}, atteso {expected}")
    report.ok(sum(one_by_year.values()) == EXPECTED_TOTALS["one"],
              "la somma degli one-off per anno non coincide con il totale")

    q1_rows = [m for m in metrics if m["quarter"] == "Q1 2027"]
    report.ok([m["app_id"] for m in q1_rows] == QUICK_WINS,
              f"quick win Q1 inattesi: {[m['app_id'] for m in q1_rows]} (attesi {QUICK_WINS})")
    q1_sav = sum(m["sav"] for m in q1_rows)
    q1_one = sum(m["one"] for m in q1_rows)
    report.ok(len(q1_rows) == 4, f"quick win Q1: {len(q1_rows)} (attesi 4)")
    report.ok(q1_sav == 1620, f"quick win run-rate={q1_sav}, atteso 1620")
    report.ok(q1_one == 510, f"quick win one-off={q1_one}, atteso 510")
    if q1_sav > 0:
        payback = round(q1_one / q1_sav * 12, 1)
        report.ok(payback == 3.8, f"payback quick win={payback} mesi, atteso 3,8")
    for m in q1_rows:
        report.ok(m["q1"] == m["one"], f"quick win {m['app_id']}: spesa Q1 {m['q1']} != one-off {m['one']}")
        report.ok(m["q1"] > 0, f"quick win {m['app_id']} senza spesa Q1 dedicata")
    return metrics


# --------------------------------------------------------------------------
# 4. Capacità — 20 capacità, 4 domini, copertura da parte del CSV
# --------------------------------------------------------------------------
def check_capabilities(report: Report, metrics: list[dict]) -> dict[str, tuple[str, str]]:
    caps = parse_capabilities()
    ids = [c[0] for c in caps]
    report.ok(ids == CAPABILITY_IDS, f"capacità in docs/01: {ids} (attese C01–C20 in ordine)")
    report.ok(len(set(ids)) == 20, f"capacità duplicate o mancanti: {len(set(ids))}/20 uniche")
    present_domains = {c[1] for c in caps}
    report.ok(present_domains == set(DOMAINS), f"domini nella mappa: {sorted(present_domains)}")
    report.ok(len(caps) == 20, f"righe capacità nella mappa: {len(caps)} (attese 20)")
    report.ok(all(name for _, _, name in caps), "capacità senza nome nella mappa")

    mapping = {cid: (domain, name) for cid, domain, name in caps}
    if not metrics:
        report.ok(False, "copertura capacità non verificabile: CSV APM non valido")
        return mapping
    covered = {c for m in metrics for c in m["capability_ids"]}
    missing = [cid for cid in CAPABILITY_IDS if cid not in covered]
    report.ok(not missing, "capacità non mappate ad alcuna applicazione nel CSV: " + ", ".join(missing))
    unknown = sorted(covered - set(CAPABILITY_IDS))
    report.ok(not unknown, "capacità nel CSV assenti dalla mappa: " + ", ".join(unknown))
    return mapping


# --------------------------------------------------------------------------
# 5. Numeri chiave e termini obbligatori nei documenti
# --------------------------------------------------------------------------
def check_numbers(report: Report, metrics: list[dict]) -> None:
    for rel, tokens in KEY_FIGURES.items():
        text = read_text(rel)
        missing = [t for t in tokens if t not in text]
        report.ok(not missing, f"{rel}: numeri chiave mancanti: {', '.join(missing)}")
    for rel, tokens in REQUIRED_TERMS.items():
        text = read_text(rel)
        missing = [t for t in tokens if t not in text]
        report.ok(not missing, f"{rel}: termini obbligatori mancanti: {', '.join(missing)}")

    doc02 = read_text("docs/02-apm-model.md")
    missing_apps = [a for a in APP_IDS if a not in doc02]
    report.ok(not missing_apps, "docs/02 non cita le applicazioni: " + ", ".join(missing_apps))
    report.ok("2.400" in read_text("README.md") or "2.400" in read_text("docs/01-business-capability-map.md"),
              "dimensione aziendale 2.400 dipendenti non documentata")
    already = read_text("docs/01-business-capability-map.md").lower()
    report.ok("value stream" in already, "docs/01 non descrive i value stream")
    if metrics:
        apps_doc = {m["app_id"] for m in metrics if m["app_id"] in doc02}
        report.ok(len(apps_doc) == 30, f"docs/02 cita solo {len(apps_doc)}/30 applicazioni del CSV")


# --------------------------------------------------------------------------
# 6. YAML — parsing, compose, workflow CI, issue template, policy FinOps, template
# --------------------------------------------------------------------------
def _workflow_steps(job: dict) -> str:
    parts = []
    for step in job.get("steps", []) or []:
        parts.append(str(step.get("name", "")))
        parts.append(str(step.get("run", "")))
        parts.append(str(step.get("uses", "")))
        if isinstance(step.get("with"), dict):
            parts.extend(f"{k}={v}" for k, v in step["with"].items())
    return "\n".join(parts)


def _template_shape_ok(report: Report, rel: str, data: dict) -> None:
    body = data.get("body")
    report.ok(bool(data.get("name")) and bool(data.get("description")), f"{rel}: name/description mancanti")
    report.ok(isinstance(body, list) and len(body) >= 5, f"{rel}: body mancante o troppo corto")
    types = {item.get("type") for item in body if isinstance(item, dict)}
    report.ok({"input", "textarea", "checkboxes"} <= types, f"{rel}: tipi di campo attesi mancanti: {sorted(types)}")
    ids = [item.get("id") for item in body if isinstance(item, dict) and item.get("id")]
    report.ok(len(ids) == len(set(ids)), f"{rel}: id dei campi duplicati")
    conf = next((item for item in body if isinstance(item, dict) and item.get("id") == "confirmations"), None)
    options = ((conf or {}).get("attributes") or {}).get("options") or []
    report.ok(bool(options) and all(isinstance(o, dict) and o.get("required") is True for o in options),
              f"{rel}: le conferme obbligatorie devono avere required: true")
    report.ok(all((item.get("attributes") or {}).get("label")
                  for item in body if isinstance(item, dict) and item.get("type") != "markdown"),
              f"{rel}: campo senza label")


def check_yaml(report: Report) -> None:
    yaml_files = [
        p for p in sorted(ROOT.rglob("*"))
        if p.suffix in (".yaml", ".yml") and p.is_file()
        and not any(part in SKIP_PARTS for part in p.parts) and "vendor" not in p.parts
    ]
    report.ok(len(yaml_files) >= 20, f"attesi almeno 20 file YAML, trovati {len(yaml_files)}")
    parsed: dict[str, dict] = {}
    for p in yaml_files:
        rel = p.relative_to(ROOT).as_posix()
        try:
            data = yaml.safe_load(p.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            report.ok(False, f"{rel}: YAML non valido: {str(exc).splitlines()[0]}")
            continue
        if not isinstance(data, dict) or not data:
            report.ok(False, f"{rel}: documento YAML vuoto o non mappato")
            continue
        report.ok(True, "")
        parsed[rel] = data

    # --- compose.yaml
    compose = parsed.get("compose.yaml", {})
    portal = ((compose.get("services") or {}).get("portal") or {})
    report.ok(bool(portal.get("build")), "compose.yaml: servizio portal senza build")
    report.ok(portal.get("read_only") is True, "compose.yaml: portal.read_only deve essere true")
    report.ok("ALL" in (portal.get("cap_drop") or []), "compose.yaml: cap_drop deve includere ALL")
    report.ok("no-new-privileges:true" in (portal.get("security_opt") or []),
              "compose.yaml: security_opt no-new-privileges:true mancante")
    report.ok(any(str(x).startswith("/tmp") for x in (portal.get("tmpfs") or [])),
              "compose.yaml: tmpfs /tmp mancante")
    report.ok(any("8080:8080" in str(p) for p in (portal.get("ports") or [])),
              "compose.yaml: pubblicazione porta 8080:8080 mancante")
    report.ok(isinstance(portal.get("healthcheck"), dict), "compose.yaml: healthcheck mancante")

    # --- workflow CI
    ci_rel = ".github/workflows/ci.yml"
    ci = parsed.get(ci_rel, {})
    jobs = ci.get("jobs") or {}
    report.ok({"validate", "manifests", "container"} <= set(jobs),
              f"ci.yml: job attesi validate/manifests/container, trovati {sorted(jobs)}")
    report.ok((ci.get("permissions") or {}).get("contents") == "read", "ci.yml: permissions.contents: read mancante")
    report.ok("concurrency" in ci, "ci.yml: concurrency mancante")
    validate_text = _workflow_steps(jobs.get("validate") or {})
    for token in [
        "open-policy-agent/setup-opa", "opa test policies", "validate_repo.py --require-opa",
        "build_site.py --output dist --strict", "generate_archimate.py", "export_archimate_png.py --check",
        "Pillow==12.3.0", "git diff --exit-code", "actions/upload-artifact", "markdown==3.10.1",
    ]:
        report.ok(token in validate_text, f"ci.yml job validate: passaggio mancante '{token}'")
    manifests_text = _workflow_steps(jobs.get("manifests") or {})
    for token in ["kubectl kustomize deploy/kubernetes", "kubectl kustomize deploy/openshift", "azure/setup-kubectl"]:
        report.ok(token in manifests_text, f"ci.yml job manifests: passaggio mancante '{token}'")
    container_text = _workflow_steps(jobs.get("container") or {})
    for token in ["docker/build-push-action", "scripts/smoke_container.sh", "--read-only", "--cap-drop ALL",
                  "no-new-privileges:true", "/healthz"]:
        report.ok(token in container_text, f"ci.yml job container: passaggio mancante '{token}'")
    report.ok("needs: validate" in yaml.safe_dump(jobs.get("container") or {}) or
              (jobs.get("container") or {}).get("needs") == "validate",
              "ci.yml: job container deve dipendere da validate")

    # --- issue template e PR template
    for rel in [".github/ISSUE_TEMPLATE/architecture-review.yml", ".github/ISSUE_TEMPLATE/ai-use-case.yml"]:
        data = parsed.get(rel)
        if data:
            _template_shape_ok(report, rel, data)
    config = parsed.get(".github/ISSUE_TEMPLATE/config.yml", {})
    report.ok(config.get("blank_issues_enabled") is False, "config.yml: blank_issues_enabled deve essere false")
    links = config.get("contact_links") or []
    report.ok(isinstance(links, list) and len(links) >= 2, "config.yml: contact_links insufficienti")
    report.ok(all(str(l.get("url", "")).startswith("https://github.com/D-K-oss/Ferrium") for l in links if isinstance(l, dict)),
              "config.yml: contact_links devono puntare al repository")
    pr_text = read_text(".github/pull_request_template.md")
    for token in ["- [ ]", "validate_repo.py", "opa test", "waiver-register.yaml", "Nessun segreto"]:
        report.ok(token in pr_text, f"pull_request_template.md: elemento mancante '{token}'")

    # --- policy FinOps e tagging
    tag = parsed.get("policies/finops/tagging-policy.yaml", {})
    report.ok(tag.get("kind") == "FinOpsTaggingPolicy", "tagging-policy: kind inatteso")
    standard = tag.get("standard") or {}
    report.ok(standard.get("costSpecification") == "FOCUS", "tagging-policy: standard.costSpecification deve essere FOCUS")
    required = tag.get("requiredTags") or []
    keys = [t.get("key") for t in required]
    report.ok(keys == TAG_KEYS, f"tagging-policy: requiredTags={keys} (attesi {TAG_KEYS})")
    report.ok(all(t.get("enforcement") == "block-create" for t in required),
              "tagging-policy: tutti i tag obbligatori devono essere block-create")
    cap_tag = next((t for t in required if t.get("key") == "capability_id"), {})
    cap_enum = ((cap_tag.get("validation") or {}).get("enum")) or []
    report.ok(cap_enum == CAPABILITY_IDS, "tagging-policy: enum capability_id deve essere C01–C20")
    ai_tags = ((tag.get("aiRequiredTags") or {}).get("tags")) or []
    report.ok([t.get("key") for t in ai_tags] == ["ai_use_case", "model_id", "model_version"],
              f"tagging-policy: aiRequiredTags inattesi: {[t.get('key') for t in ai_tags]}")
    allocation = tag.get("allocation") or {}
    report.ok(allocation.get("directSharePercent") == 64 and allocation.get("sharedPoolsSharePercent") == 36,
              "tagging-policy: quota diretto 64% / pool condivisi 36% non rispettata")
    report.ok(allocation.get("noMarkup") is True, "tagging-policy: allocation.noMarkup deve essere true")
    methods = allocation.get("methods") or []
    shared_total = sum(m.get("sharePercent", 0) for m in methods if m.get("costType") == "shared")
    report.ok(shared_total == 36, f"tagging-policy: somma pool condivisi={shared_total} (attesa 36)")
    for m in methods:
        if m.get("costType") == "shared":
            weights = sum(d.get("weightPercent", 0) for d in (m.get("drivers") or []))
            report.ok(weights == 100, f"tagging-policy: driver del pool {m.get('pool')} sommano {weights}% (atteso 100)")
    report.ok((allocation.get("corporateUnallocated") or {}).get("sharePercent") == 0,
              "tagging-policy: corporateUnallocated.sharePercent deve essere 0")
    budgets = tag.get("budgetsAndAlerts") or {}
    report.ok((budgets.get("monthly") or {}).get("softAlertPercent") == 80 and
              (budgets.get("monthly") or {}).get("hardCapPercent") == 100,
              "tagging-policy: soglie budget mensili 80%/100% non configurate")
    anomaly = budgets.get("anomalyDetection") or {}
    report.ok((anomaly.get("cloudSpend") or {}).get("thresholdAbove7DayAveragePercent") == 20 and
              (anomaly.get("aiTokens") or {}).get("thresholdAbove7DayAveragePercent") == 25,
              "tagging-policy: soglie anomaly detection cloud/AI inattese")
    fv = budgets.get("forecastVariance") or {}
    report.ok(fv.get("monthlyTargetPercent") == 5 and fv.get("escalationThresholdPercent") == 10
              and fv.get("escalationConsecutiveMonths") == 2,
              "tagging-policy: soglie forecastVariance inattese")
    tw = tag.get("waivers") or {}
    report.ok(tw.get("maxDurationDays") == 90 and tw.get("renewalAllowed") is False,
              "tagging-policy: waivers deve avere maxDurationDays 90 e renewalAllowed false")
    unit = tag.get("unitEconomics") or {}
    metric_names = [m.get("name") for m in (unit.get("metrics") or [])]
    report.ok("costo_run_applicativo_per_spedizione" in metric_names and "costo_ai_per_documento" in metric_names,
              f"tagging-policy: unit economics mancanti: {metric_names}")
    assumptions = unit.get("assumptions") or {}
    report.ok((assumptions.get("shipments2026M"), assumptions.get("shipments2027M"), assumptions.get("shipments2028M"))
              == (62, 65, 68), f"tagging-policy: assunzioni spedizioni inattese: {assumptions}")
    perf = next((m for m in unit.get("metrics", []) if m.get("name") == "costo_run_applicativo_per_spedizione"), {})
    report.ok(abs((perf.get("target2027Eur") or 0) - 0.56) < 1e-9, "tagging-policy: target 2027 €/spedizione deve essere 0.56 (run-rate exit)")
    report.ok(abs((perf.get("target2028Eur") or 0) - 0.46) < 1e-9, "tagging-policy: target 2028 €/spedizione deve essere 0.46 (run-rate exit)")
    doc04_text = read_text("docs/04-finops-ai-governance.md")
    doc05_text = read_text("docs/05-roadmap-phases.md")
    for label, text in (("docs/04", doc04_text), ("docs/05", doc05_text)):
        report.ok("€0,56" in text and "€0,46" in text,
                  f"{label}: target unit economics €0,56 (fine 2027) / €0,46 (fine 2028) non allineati alla tagging policy")
        report.ok("run-rate" in text and "€0,46" in text,
                  f"{label}: base run-rate exit dei target unit economics non esplicitata")

    # --- template operativi
    req = parsed.get("templates/architecture-review-request.yaml", {})
    report.ok(req.get("kind") == "ArchitectureReviewRequest", "architecture-review-request: kind inatteso")
    for key in ["workload", "api", "security", "data", "resilience", "ai", "finops", "legacy", "adr", "review"]:
        report.ok(isinstance(req.get(key), dict), f"architecture-review-request: sezione '{key}' mancante")
    tags = ((req.get("workload") or {}).get("tags")) or {}
    report.ok([k for k in TAG_KEYS if not str(tags.get(k, "")).strip()] == [],
              "architecture-review-request: tag FinOps di esempio mancanti")
    report.ok(tags.get("capability_id") in CAPABILITY_IDS, "architecture-review-request: capability_id esempio non valido")
    report.ok((req.get("api") or {}).get("direct_db_access") is False,
              "architecture-review-request: direct_db_access deve essere false")
    report.ok(str((req.get("security") or {}).get("region", "")).startswith("eu"),
              "architecture-review-request: region deve iniziare con 'eu'")
    report.ok((req.get("workload") or {}).get("environment") == "prod" and
              bool((req.get("finops") or {}).get("budget_approved_by")),
              "architecture-review-request: esempio di produzione senza budget approvato")
    report.ok(not (req.get("ai") or {}).get("used"), "architecture-review-request: esempio base senza AI atteso")

    intake = parsed.get("templates/ai-use-case-intake.yaml", {})
    report.ok(intake.get("kind") == "AIUseCaseIntake", "ai-use-case-intake: kind inatteso")
    meta = intake.get("metadata") or {}
    report.ok(meta.get("use_case_id") == "UC-014-document-extraction", "ai-use-case-intake: use case atteso UC-014-document-extraction")
    report.ok((intake.get("ownership") or {}).get("service") == "docs-ai", "ai-use-case-intake: service atteso 'docs-ai'")
    report.ok((intake.get("ownership") or {}).get("capability_id") in CAPABILITY_IDS,
              "ai-use-case-intake: capability_id non valido")
    rc = intake.get("risk_and_compliance") or {}
    report.ok(rc.get("ferrium_risk_tier") in ("R1", "R2", "R3"), "ai-use-case-intake: risk tier non ammesso (R1–R3)")
    report.ok(rc.get("eu_data_residency") is True and rc.get("training_on_ferrium_data") is False,
              "ai-use-case-intake: garanzie residenza UE / no training non rispettate")
    report.ok(bool(rc.get("dpia_ref")) and rc.get("human_oversight") is True,
              "ai-use-case-intake: DPIA o human oversight mancanti")
    controls = intake.get("controls") or {}
    report.ok(controls.get("kill_switch") is True, "ai-use-case-intake: kill switch non configurato")
    runbook = str(controls.get("kill_switch_runbook", ""))
    report.ok(runbook == "docs/runbooks/kill-switch-docsai.md" and (ROOT / runbook).is_file(),
              f"ai-use-case-intake: runbook kill switch non trovato ('{runbook}')")
    report.ok(controls.get("dlp_scan_input_output") is True and controls.get("allow_tool_calls") is False,
              "ai-use-case-intake: controlli DLP / tool call non coerenti")
    econ = intake.get("economics_and_finops") or {}
    report.ok((econ.get("token_budget_eur") or 0) > 0 and (econ.get("expected_annual_documents") or 0) > 0,
              "ai-use-case-intake: budget token o volume documenti mancante")
    unit_cost = econ.get("expected_cost_per_unit_eur") or 0
    baseline = econ.get("baseline_cost_per_unit_eur") or 0
    report.ok(0 < unit_cost < baseline, f"ai-use-case-intake: unit cost {unit_cost} non inferiore alla baseline {baseline}")
    report.ok((intake.get("review") or {}).get("requested_tier") in (0, 1, 2, 3),
              "ai-use-case-intake: requested_tier non valido")
    model = intake.get("model") or {}
    report.ok(model.get("provider_allowlisted") is True and bool(model.get("model_version")),
              "ai-use-case-intake: modello non in allowlist o non versionato")


# --------------------------------------------------------------------------
# 7. OPA — test delle policy Rego
# --------------------------------------------------------------------------
def check_opa(report: Report, opa_path: str | None, require_opa: bool, skip_opa: bool) -> None:
    if skip_opa:
        report.warn("test OPA saltati su richiesta (--skip-opa)")
        return
    if not opa_path:
        message = "OPA non trovato (installare OPA, impostare OPA_BIN o usare --opa PATH)"
        if require_opa:
            report.ok(False, message + "; --require-opa attivo")
        else:
            report.warn(message + ": test Rego saltati")
        return
    test_files = sorted((ROOT / "policies").glob("*_test.rego"))
    report.ok(len(test_files) >= 2, f"file di test Rego attesi in policies/, trovati {len(test_files)}")
    proc = subprocess.run([opa_path, "test", "policies"], cwd=str(ROOT), capture_output=True,
                          text=True, timeout=180, encoding="utf-8", errors="replace")
    output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    report.ok(proc.returncode == 0, f"`opa test policies` fallito (exit {proc.returncode}): {output[:1200]}")
    match = re.search(r"PASS:\s*(\d+)/(\d+)", output)
    report.ok(bool(match), f"output OPA senza riepilogo PASS: {output[:300]}")
    if match:
        passed, total = int(match.group(1)), int(match.group(2))
        report.ok(passed == total and total >= 30,
                  f"OPA: {passed}/{total} test superati (attesi tutti verdi e almeno 30)")
    tests_text = "\n".join(p.read_text(encoding="utf-8") for p in test_files)
    covered = sorted(set(re.findall(r"\b(?:API|SEC|DATA|RES|FIN|AI|REV|LEG)-\d{3}\b", tests_text)))
    report.ok(len(covered) >= 10, f"copertura guardrail nei test Rego troppo bassa: {covered}")
    if match:
        report.stats[report.section]["note"] = (
            f"OPA {passed}/{total} test superati; guardrail testati: {len(covered)}"
        )


# --------------------------------------------------------------------------
# 8. ArchiMate, SVG/PNG, diagrammi Mermaid C4
# --------------------------------------------------------------------------
NS = "http://www.archimatetool.com/archimate"
XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"

C4_DECL_RE = re.compile(
    r"^\s*(Person|Person_Ext|System|System_Ext|SystemDb|SystemDb_Ext|Container|Container_Ext|ContainerDb|"
    r"ContainerDb_Ext|Container_Queue|Container_Boundary|System_Boundary|Enterprise_Boundary|Deployment_Node|"
    r"Node|Component|ComponentDb)\(\s*([A-Za-z0-9_]+)\s*,",
    re.M,
)
C4_REL_RE = re.compile(r"^\s*Rel(?:_[A-Za-z]+)?\(\s*([A-Za-z0-9_]+)\s*,\s*([A-Za-z0-9_]+)\s*,", re.M)


def check_mermaid(report: Report) -> None:
    expected_first = {
        "diagrams/c4-context.mmd": "C4Context",
        "diagrams/c4-containers.mmd": "C4Container",
    }
    required_ids = {
        "diagrams/c4-context.mmd": {
            "customer", "driver", "partner", "ops", "finance", "platform", "legacy", "route", "wms",
            "erp", "crm", "telemetry", "customer_idp", "workforce_idp", "regulators", "obs", "edi",
            "ai_providers",
        },
        "diagrams/c4-containers.mmd": {
            "customer", "driver", "partner", "ops", "finance", "gateway", "identity", "portal",
            "driverapp", "console", "customer_svc", "order_svc", "pricing_svc", "dispatch_svc",
            "fleet_svc", "lastmile_svc", "visibility_svc", "billing_svc", "events", "integration",
            "lakehouse", "ai_gateway", "finops", "obs", "legacy",
        },
    }
    for rel, first in expected_first.items():
        text = read_text(rel)
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        report.ok(first_line == first, f"{rel}: prima riga '{first_line}' (attesa '{first}')")
        decls = [m.group(2) for m in C4_DECL_RE.finditer(text)]
        dup = [k for k, v in Counter(decls).items() if v > 1]
        report.ok(not dup, f"{rel}: identificativi C4 duplicati: {dup}")
        missing = required_ids[rel] - set(decls)
        report.ok(not missing, f"{rel}: elementi C4 mancanti: {sorted(missing)}")
        rels = [(m.group(1), m.group(2)) for m in C4_REL_RE.finditer(text)]
        bad = [f"{a}->{b}" for a, b in rels if a not in decls or b not in decls]
        report.ok(not bad, f"{rel}: relazioni con estremi non dichiarati: {bad[:8]}")
        declared_rels = len(re.findall(r"^\s*Rel(?:_[A-Za-z]+)?\(", text, re.M))
        report.ok(declared_rels == len(rels) and declared_rels >= 15,
                  f"{rel}: relazioni dichiarate {declared_rels}, parse {len(rels)} (attese >= 15)")
        report.ok(text.count("{") == text.count("}"), f"{rel}: parentesi graffe non bilanciate")
    report.ok(len(required_ids["diagrams/c4-containers.mmd"]) >= 20, "controllo C4 container incompleto")

    allowed_first = ("C4Context", "C4Container", "flowchart", "graph", "sequenceDiagram", "classDiagram",
                     "stateDiagram", "erDiagram", "journey", "gantt", "pie", "mindmap", "timeline", "%%")
    for name in ["apm-decision-flow.mmd", "migration-sequence.mmd", "finops-ai-guardrails.mmd", "review-workflow.mmd"]:
        rel = f"diagrams/{name}"
        text = read_text(rel)
        lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("%%")]
        report.ok(bool(lines) and lines[0].startswith(allowed_first), f"{rel}: intestazione Mermaid non riconosciuta")
        report.ok(len(lines) >= 15, f"{rel}: diagramma troppo corto ({len(lines)} righe utili)")
        report.ok("flowchart" in text or "sequenceDiagram" in text, f"{rel}: tipo di diagramma atteso flowchart/sequenceDiagram")


def check_archimate(report: Report, capability_map: dict[str, tuple[str, str]]) -> None:
    path = ROOT / "diagrams/archimate-model.archimate"
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        report.ok(False, f"modello ArchiMate non parsabile: {exc}")
        return
    report.ok(root.tag == f"{{{NS}}}model", f"root XML inatteso: {root.tag}")
    report.ok("ferrium" in (root.get("name") or "").lower() and bool(root.get("id")) and bool(root.get("version")),
              "modello ArchiMate: attributi name/id/version mancanti")

    folders = {f.get("name"): f for f in root.findall(f"{{{NS}}}folder")}
    expected_folders = {
        "Motivation": "motivation", "Strategy": "strategy", "Business": "business",
        "Application": "application", "Technology": "technology",
        "Implementation & Migration": "implementation", "Relations": "relations", "Views": "diagrams",
    }
    for name, ftype in expected_folders.items():
        folder = folders.get(name)
        report.ok(folder is not None and folder.get("type") == ftype, f"layer ArchiMate mancante o errato: {name}")
        if folder is not None:
            report.ok(len(folder.findall(f"{{{NS}}}element")) >= 1, f"layer ArchiMate vuoto: {name}")

    ids: list[str] = []
    for el in root.iter():
        if local_name(el.tag) in ("element", "child") and el.get("id"):
            ids.append(el.get("id"))
    duplicates = sorted(k for k, v in Counter(ids).items() if v > 1)
    report.ok(not duplicates, f"ID ArchiMate duplicati: {duplicates[:10]}")

    plain: dict[str, tuple[ET.Element, str]] = {}
    rels: dict[str, tuple[ET.Element, str]] = {}
    diagrams: dict[str, tuple[ET.Element, str]] = {}
    for el in root.iter(f"{{{NS}}}element"):
        eid = el.get("id")
        short = (el.get(XSI) or "").split(":")[-1]
        if not eid:
            report.ok(False, "elemento ArchiMate senza id")
            continue
        if short.endswith("Relationship"):
            rels[eid] = (el, short)
        elif short.endswith("DiagramModel"):
            diagrams[eid] = (el, short)
        else:
            plain[eid] = (el, short)
    report.ok(len(plain) >= 80, f"elementi ArchiMate: {len(plain)} (attesi >= 80)")
    report.ok(len(rels) >= 70, f"relazioni ArchiMate: {len(rels)} (attese >= 70)")
    report.ok(len(diagrams) == 2, f"viste ArchiMate: {len(diagrams)} (attese 2)")
    report.ok(all(el.get("name") for el, _ in plain.values()), "elementi ArchiMate senza nome")
    report.ok(all(el.get(XSI) and el.get("name") for el, _ in rels.values()), "relazioni ArchiMate senza tipo o nome")

    bad_rels = []
    for eid, (el, _) in rels.items():
        source, target = el.get("source"), el.get("target")
        if source not in plain or target not in plain:
            bad_rels.append(f"{eid}: {source}->{target}")
    report.ok(not bad_rels, f"relazioni ArchiMate con estremi inesistenti: {bad_rels[:8]}")
    rel_types = Counter(short for _, short in rels.values())
    expected_rel_types = ["RealizationRelationship", "ServingRelationship", "AssignmentRelationship",
                          "AccessRelationship", "CompositionRelationship", "TriggeringRelationship",
                          "AssociationRelationship"]
    for rtype in expected_rel_types:
        report.ok(rel_types.get(rtype, 0) >= 1, f"tipo di relazione ArchiMate assente: {rtype}")
    report.ok(set(rel_types) <= set(expected_rel_types),
              f"tipi di relazione ArchiMate non previsti: {sorted(set(rel_types) - set(expected_rel_types))}")

    type_counts = Counter(short for _, short in plain.values())
    min_counts = {
        "Capability": 20, "ApplicationComponent": 8, "ApplicationService": 8, "Node": 1,
        "SystemSoftware": 1, "WorkPackage": 3, "Gap": 4, "Outcome": 1, "Goal": 1, "Principle": 1,
        "Driver": 1, "ValueStream": 1, "BusinessActor": 1, "BusinessProcess": 1, "DataObject": 1,
    }
    for etype, minimum in min_counts.items():
        report.ok(type_counts.get(etype, 0) >= minimum,
                  f"elementi ArchiMate '{etype}': {type_counts.get(etype, 0)} (attesi >= {minimum})")
    report.ok(type_counts.get("Capability", 0) == 20, f"capacità ArchiMate: {type_counts.get('Capability', 0)} (attese 20)")
    if capability_map:
        expected_caps = {f"{cid} {name}" for cid, (_, name) in capability_map.items()}
        model_caps = {el.get("name") for el, short in plain.values() if short == "Capability"}
        diff = sorted(model_caps ^ expected_caps)
        report.ok(not diff, f"capacità ArchiMate non allineate a docs/01: {diff[:6]}")
    else:
        report.ok(False, "allineamento capacità ArchiMate non verificabile: mappa capacità assente")

    view_names = {el.get("name") for el, _ in diagrams.values()}
    report.ok(view_names == {"Ferrium Target Architecture 2028", "Transition Roadmap"},
              f"nomi viste ArchiMate inattesi: {sorted(str(v) for v in view_names)}")
    for _, (view, _) in diagrams.items():
        vname = view.get("name")
        objects: dict[str, ET.Element] = {}
        conns: dict[str, ET.Element] = {}
        for ch in view.findall(f"{{{NS}}}child"):
            cid = ch.get("id")
            ctype = (ch.get(XSI) or "").split(":")[-1]
            if ctype == "DiagramObject":
                objects[cid] = ch
            elif ctype == "Connection":
                conns[cid] = ch
            else:
                report.ok(False, f"vista '{vname}': child di tipo inatteso '{ctype}'")
        report.ok(len(objects) >= 9, f"vista '{vname}': {len(objects)} oggetti (attesi >= 9)")
        report.ok(len(conns) >= 4, f"vista '{vname}': {len(conns)} connessioni (attesi >= 4)")
        bad_objects = [c.get("archimateElement") for c in objects.values() if c.get("archimateElement") not in plain]
        report.ok(not bad_objects, f"vista '{vname}': oggetti verso elementi inesistenti: {bad_objects[:5]}")
        bad_bounds = []
        for cid, c in objects.items():
            bounds = c.find(f"{{{NS}}}bounds")
            try:
                x, y = int(bounds.get("x")), int(bounds.get("y"))
                w, h = int(bounds.get("width")), int(bounds.get("height"))
                if not (w > 0 and h > 0 and 0 <= x <= 4000 and 0 <= y <= 4000):
                    bad_bounds.append(cid)
            except (AttributeError, TypeError, ValueError):
                bad_bounds.append(cid)
        report.ok(not bad_bounds, f"vista '{vname}': bounds mancanti o non validi: {bad_bounds[:5]}")
        bad_conns = []
        for cid, c in conns.items():
            if (c.get("source") not in objects or c.get("target") not in objects
                    or c.get("archimateRelationship") not in rels):
                bad_conns.append(cid)
        report.ok(not bad_conns, f"vista '{vname}': connessioni non valide: {bad_conns[:5]}")

    svg_path = ROOT / "diagrams/archimate-model.svg"
    try:
        svg = ET.parse(svg_path).getroot()
        svg_text = "".join(svg.itertext())
        view_box = (svg.get("viewBox") or "").split()
        report.ok(local_name(svg.tag) == "svg" and len(view_box) == 4, "SVG ArchiMate: root o viewBox non valido")
        report.ok(all(tok in svg_text for tok in ["Ferrium", "FREIGHT-ONE", "Target Architecture"]),
                  "SVG ArchiMate: contenuti attesi mancanti")
        report.ok(svg_path.stat().st_size > 20000, f"SVG ArchiMate troppo piccolo: {svg_path.stat().st_size} byte")
    except ET.ParseError as exc:
        report.ok(False, f"SVG ArchiMate non parsabile: {exc}")

    png_path = ROOT / "diagrams/archimate-model.png"
    png = png_path.read_bytes()
    report.ok(png[:8] == b"\x89PNG\r\n\x1a\n", "PNG ArchiMate: firma PNG non valida")
    dims = None
    if len(png) >= 24 and png[12:16] == b"IHDR":
        dims = struct.unpack(">II", png[16:24])
    report.ok(dims == (3360, 2520), f"PNG ArchiMate: dimensioni {dims} (attese 3360x2520)")
    report.ok(len(png) > 100000, f"PNG ArchiMate troppo piccolo: {len(png)} byte")
    try:
        from PIL import Image  # type: ignore
        with Image.open(png_path) as im:
            im.verify()
        report.ok(True, "")
    except ImportError:
        pass
    except Exception as exc:  # noqa: BLE001
        report.ok(False, f"PNG ArchiMate non valido secondo Pillow: {exc}")


# --------------------------------------------------------------------------
# 9. Hosting — Dockerfile, Nginx, asset del portale, manifest K8s/OpenShift
# --------------------------------------------------------------------------
K8S_FILES = [
    "kustomization.yaml", "namespace.yaml", "serviceaccount.yaml", "deployment.yaml", "service.yaml",
    "ingress.yaml", "hpa.yaml", "pdb.yaml", "networkpolicy-default-deny.yaml", "networkpolicy-allow.yaml",
]
OCP_FILES = [
    "kustomization.yaml", "namespace.yaml", "serviceaccount.yaml", "imagestream.yaml", "buildconfig.yaml",
    "deployment.yaml", "service.yaml", "route.yaml", "pdb.yaml", "networkpolicy-default-deny.yaml",
    "networkpolicy-allow.yaml",
]


def _load_manifest_dir(report: Report, rel_dir: str, expected_files: list[str]) -> dict[str, dict]:
    folder = ROOT / rel_dir
    actual = sorted(p.name for p in folder.glob("*.yaml"))
    missing = [f for f in expected_files if f not in actual]
    extra = [f for f in actual if f not in expected_files]
    report.ok(not missing and not extra, f"{rel_dir}: manifest mancanti={missing}, inattesi={extra}")
    docs: dict[str, dict] = {}
    for name in actual:
        try:
            data = yaml.safe_load((folder / name).read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            report.ok(False, f"{rel_dir}/{name}: YAML non valido: {exc}")
            continue
        if not isinstance(data, dict) or not data.get("kind"):
            report.ok(False, f"{rel_dir}/{name}: manifest privo di apiVersion/kind")
            continue
        report.ok(bool((data.get("metadata") or {}).get("name")) or name == "kustomization.yaml",
                  f"{rel_dir}/{name}: metadata.name mancante")
        docs[name] = data
    kust = docs.get("kustomization.yaml") or {}
    resources = kust.get("resources") or []
    expected_resources = [f for f in expected_files if f != "kustomization.yaml"]
    report.ok(sorted(resources) == sorted(expected_resources),
              f"{rel_dir}/kustomization.yaml: resources={resources} (attesi {expected_resources})")
    report.ok(str(kust.get("apiVersion", "")).startswith("kustomize.config.k8s.io/"), f"{rel_dir}: apiVersion kustomize inatteso")
    report.ok(kust.get("namespace") == "ferrium-blueprint", f"{rel_dir}/kustomization.yaml: namespace deve essere ferrium-blueprint")
    for name, data in docs.items():
        if name == "kustomization.yaml":
            continue
        meta = data.get("metadata") or {}
        if data.get("kind") != "Namespace":
            report.ok(meta.get("namespace") == "ferrium-blueprint", f"{rel_dir}/{name}: metadata.namespace inatteso")
    return docs


def _probe_ok(probe: object) -> bool:
    if not isinstance(probe, dict):
        return False
    http_get = probe.get("httpGet") or {}
    return http_get.get("path") == "/healthz" and http_get.get("port") == "http"


def _find_working_bash() -> str | None:
    """Restituisce un bash realmente eseguibile (su Windows il alias WSL può essere uno stub rotto)."""
    candidates: list[str] = []
    for name in ("bash",):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for extra in (
        r"C:\Program Files\Git\bin\bash.exe",
        r"C:\Program Files\Git\usr\bin\bash.exe",
        r"C:\Program Files (x86)\Git\bin\bash.exe",
        "/bin/bash", "/usr/bin/bash",
    ):
        if Path(extra).is_file():
            candidates.append(extra)
    seen: set[str] = set()
    for cand in candidates:
        if cand.lower() in seen:
            continue
        seen.add(cand.lower())
        try:
            proc = subprocess.run([cand, "-c", "printf __bash_ok__"], capture_output=True, text=True,
                                  timeout=15, encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            continue
        if proc.returncode == 0 and "__bash_ok__" in (proc.stdout or ""):
            return cand
    return None


def _check_workload_security(report: Report, label: str, container: dict, pod_security: dict,
                             pod_spec: dict, require_uid: bool) -> None:
    csec = container.get("securityContext") or {}
    report.ok(pod_security.get("runAsNonRoot") is True, f"{label}: securityContext.runAsNonRoot: true mancante")
    report.ok((pod_security.get("seccompProfile") or {}).get("type") == "RuntimeDefault",
              f"{label}: seccompProfile RuntimeDefault mancante")
    if require_uid:
        report.ok(pod_security.get("runAsUser") == 101 and pod_security.get("runAsGroup") == 101
                  and pod_security.get("fsGroup") == 101, f"{label}: runAsUser/runAsGroup/fsGroup 101 mancanti")
    else:
        for key in ("runAsUser", "runAsGroup", "fsGroup", "supplementalGroups"):
            report.ok(key not in pod_security, f"{label}: UID/GID fisso '{key}' non compatibile con OpenShift restricted-v2")
    report.ok(csec.get("runAsNonRoot") is True, f"{label}: container securityContext.runAsNonRoot: true mancante")
    report.ok(csec.get("allowPrivilegeEscalation") is False, f"{label}: allowPrivilegeEscalation deve essere false")
    report.ok(csec.get("readOnlyRootFilesystem") is True, f"{label}: readOnlyRootFilesystem deve essere true")
    report.ok("ALL" in ((csec.get("capabilities") or {}).get("drop") or []), f"{label}: capabilities.drop deve contenere ALL")
    if not require_uid:
        report.ok("runAsUser" not in csec, f"{label}: runAsUser fisso nel container non compatibile con OpenShift")
    for probe in ("startupProbe", "readinessProbe", "livenessProbe"):
        report.ok(_probe_ok(container.get(probe)), f"{label}: {probe} non configurata su /healthz:http")
    resources = container.get("resources") or {}
    report.ok(bool((resources.get("requests") or {}).get("cpu")) and bool((resources.get("requests") or {}).get("memory"))
              and bool((resources.get("limits") or {}).get("cpu")) and bool((resources.get("limits") or {}).get("memory")),
              f"{label}: resources requests/limits incompleti")
    mounts = container.get("volumeMounts") or []
    report.ok(any(m.get("mountPath") == "/tmp" and m.get("name") == "tmp" for m in mounts),
              f"{label}: volumeMount /tmp mancante")
    volumes = pod_spec.get("volumes") or []
    tmp_vol = next((v for v in volumes if v.get("name") == "tmp"), {})
    report.ok((tmp_vol.get("emptyDir") or {}).get("medium") == "Memory", f"{label}: volume tmp emptyDir Memory mancante")
    report.ok(pod_spec.get("serviceAccountName") == "ferrium-blueprint"
              and pod_spec.get("automountServiceAccountToken") is False,
              f"{label}: serviceAccountName/automountServiceAccountToken non coerenti")
    env = container.get("env") or []
    report.ok(all(not re.search(r"(?i)(secret|password|token|private.?key)", str(e.get("name", ""))) for e in env),
              f"{label}: variabili d'ambiente sospette (segreti) nel manifest")


def check_hosting(report: Report, run_kustomize: bool = True) -> None:
    dockerfile = read_text("Dockerfile")
    for token in [
        "AS builder", "AS runtime", "nginx-unprivileged", "USER 101", "EXPOSE 8080", "HEALTHCHECK",
        "COPY --chown=101:101 nginx/default.conf /etc/nginx/conf.d/default.conf",
        "COPY --from=builder --chown=101:101 /out/dist /usr/share/nginx/html",
        "build_site.py --output /out/dist --strict", "org.opencontainers.image.source=\"https://github.com/D-K-oss/Ferrium\"",
        "markdown==3.10.1",
    ]:
        report.ok(token in dockerfile, f"Dockerfile: manca '{token}'")
    report.ok(not re.search(r"^\s*USER\s+(root|0)\s*$", dockerfile, re.M), "Dockerfile: runtime non deve girare come root")

    ignore = [ln.strip() for ln in read_text(".dockerignore").splitlines()]
    for token in [".git", "dist", "__pycache__"]:
        report.ok(token in ignore, f".dockerignore: deve escludere '{token}'")
    report.ok(".github" not in ignore and ".github/" not in ignore,
              ".dockerignore: .github non deve essere escluso (template e workflow sono contenuto del portale)")

    nginx = read_text("nginx/default.conf")
    for token in [
        "listen 8080", "server_tokens off", "Content-Security-Policy", "default-src 'self'",
        "script-src 'self'", "frame-ancestors 'none'", "object-src 'none'", "X-Content-Type-Options",
        "X-Frame-Options \"DENY\"", "Referrer-Policy", "Permissions-Policy", "Strict-Transport-Security",
        "gzip on", "location = /healthz", "return 200", "location /assets/", "expires", "deny all",
        "try_files $uri $uri/ =404",
    ]:
        report.ok(token in nginx, f"nginx/default.conf: manca '{token}'")
    report.ok(not re.search(r"^\s*listen\s+80\b", nginx, re.M), "nginx/default.conf: non deve ascoltare sulla porta 80")

    css = read_text("site/assets/styles.css")
    js = read_text("site/assets/app.js")
    report.ok("--brand" in css and ".hero" in css, "site/assets/styles.css: tema del portale incompleto")
    report.ok("renderMermaid" in js and "mermaid.initialize" in js, "site/assets/app.js: inizializzazione Mermaid mancante")
    for label, text in (("styles.css", css), ("app.js", js)):
        report.ok("http://" not in text and "https://" not in text,
                  f"site/assets/{label}: il portale non deve caricare risorse esterne")
    mermaid_path = ROOT / "site/assets/vendor/mermaid.min.js"
    mermaid_bytes = mermaid_path.read_bytes()
    report.ok(len(mermaid_bytes) > 1_000_000, f"mermaid.min.js locale troppo piccolo ({len(mermaid_bytes)} byte)")
    report.ok(b"mermaid" in mermaid_bytes[:20000].lower(), "mermaid.min.js: intestazione libreria non riconosciuta")
    report.ok("MIT License" in read_text("site/assets/vendor/mermaid.LICENSE.txt"),
              "site/assets/vendor/mermaid.LICENSE.txt: licenza MIT mancante")

    # --- Logo e branding (asset locali, nessuna dipendenza esterna)
    readme_text = read_text("README.md")
    report.ok('src="Logo.jpeg"' in readme_text, "README.md: logo locale Logo.jpeg non referenziato")
    report.ok("user-attachments" not in readme_text and "gemini_generated" not in readme_text.lower(),
              "README.md: il logo non deve dipendere da URL esterni/user-attachments")
    logo_bytes = (ROOT / "Logo.jpeg").read_bytes()
    report.ok(logo_bytes[:3] == b"\xff\xd8\xff" and len(logo_bytes) > 50_000,
              "Logo.jpeg: JPEG non valido o troppo piccolo")
    for rel, expected_dim in (("site/assets/logo-mark.png", (192, 192)), ("site/assets/favicon.png", (64, 64))):
        raw = (ROOT / rel).read_bytes()
        dims = None
        if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 24 and raw[12:16] == b"IHDR":
            dims = struct.unpack(">II", raw[16:24])
        report.ok(dims == expected_dim, f"{rel}: PNG assente o dimensioni {dims} (attese {expected_dim[0]}x{expected_dim[1]})")
        report.ok(len(raw) > 1_000, f"{rel}: file troppo piccolo ({len(raw)} byte)")
    build_text = read_text("scripts/build_site.py")
    for token in ["assets/logo-mark.png", "assets/favicon.png", 'class="hero-logo"', "Logo.jpeg", "HOME_LOGO_RE"]:
        report.ok(token in build_text, f"build_site.py: integrazione logo mancante ('{token}')")
    report.ok(".hero-logo" in css and ".brand-mark" in css, "site/assets/styles.css: stili logo mancanti")
    export_text = read_text("scripts/export_archimate_png.py")
    for token in [
        '_BUNDLED_FONT_DIR = Path(__file__).resolve().parent / "fonts"', "DejaVuSans.ttf",
        "ImageFont.Layout.BASIC", "--check", "def check_png",
    ]:
        report.ok(token in export_text, f"export_archimate_png.py: font/check PNG mancante ('{token}')")
    for rel in ("scripts/fonts/DejaVuSans.ttf", "scripts/fonts/DejaVuSans-Bold.ttf"):
        raw = (ROOT / rel).read_bytes()
        report.ok(raw[:4] in (b"\x00\x01\x00\x00", b"true", b"OTTO") and len(raw) > 500_000,
                  f"{rel}: font TTF non valido")

    # --- Kubernetes
    k8s = _load_manifest_dir(report, "deploy/kubernetes", K8S_FILES)
    ns_labels = ((k8s.get("namespace.yaml") or {}).get("metadata") or {}).get("labels") or {}
    report.ok(ns_labels.get("pod-security.kubernetes.io/enforce") == "restricted",
              "k8s namespace: Pod Security Admission 'restricted' mancante")
    sa = k8s.get("serviceaccount.yaml") or {}
    report.ok(sa.get("automountServiceAccountToken") is False, "k8s serviceaccount: automountServiceAccountToken deve essere false")
    dep = k8s.get("deployment.yaml") or {}
    spec = dep.get("spec") or {}
    pod = ((spec.get("template") or {}).get("spec")) or {}
    container = next((c for c in (pod.get("containers") or []) if c.get("name") == "portal"), {})
    report.ok(spec.get("replicas", 0) >= 2, "k8s deployment: repliche minime 2 richieste")
    report.ok(str(container.get("image", "")).startswith("ghcr.io/d-k-oss/ferrium-blueprint:"),
              f"k8s deployment: immagine inattesa '{container.get('image')}'")
    report.ok(any(p.get("containerPort") == 8080 and p.get("name") == "http" for p in (container.get("ports") or [])),
              "k8s deployment: containerPort 8080/http mancante")
    _check_workload_security(report, "k8s deployment", container, pod.get("securityContext") or {}, pod, require_uid=True)
    selector = (spec.get("selector") or {}).get("matchLabels") or {}
    template_labels = (((spec.get("template") or {}).get("metadata")) or {}).get("labels") or {}
    report.ok(bool(selector) and all(template_labels.get(k) == v for k, v in selector.items()),
              "k8s deployment: selector non coerente con le label del pod")
    svc = (k8s.get("service.yaml") or {}).get("spec") or {}
    svc_port = next(iter(svc.get("ports") or []), {})
    report.ok(svc.get("type") == "ClusterIP" and svc_port.get("port") == 80 and svc_port.get("targetPort") == "http",
              "k8s service: atteso ClusterIP 80 -> targetPort http")
    report.ok(all((svc.get("selector") or {}).get(k) == v for k, v in selector.items()),
              "k8s service: selector non coerente con il deployment")
    ing = k8s.get("ingress.yaml") or {}
    ing_spec = ing.get("spec") or {}
    ing_ann = (ing.get("metadata") or {}).get("annotations") or {}
    report.ok(str(ing_ann.get("nginx.ingress.kubernetes.io/ssl-redirect", "")).lower() == "true",
              "k8s ingress: ssl-redirect atteso true")
    rules = ing_spec.get("rules") or []
    hosts = [h for tls in (ing_spec.get("tls") or []) for h in (tls.get("hosts") or [])]
    report.ok(bool(rules) and bool(hosts) and rules[0].get("host") in hosts, "k8s ingress: host/TLS non configurati")
    first_path = ((((rules[0].get("http") or {}).get("paths")) or [{}])[0]) if rules else {}
    backend = ((first_path.get("backend") or {}).get("service")) or {}
    report.ok(backend.get("name") == "ferrium-blueprint" and (backend.get("port") or {}).get("name") == "http",
              "k8s ingress: backend atteso ferrium-blueprint:http")
    hpa = (k8s.get("hpa.yaml") or {}).get("spec") or {}
    target = hpa.get("scaleTargetRef") or {}
    report.ok(target.get("kind") == "Deployment" and target.get("name") == "ferrium-blueprint"
              and hpa.get("minReplicas", 0) >= 2 and hpa.get("maxReplicas", 0) >= hpa.get("minReplicas", 1),
              "k8s hpa: scaleTargetRef/min/max non validi")
    pdb = (k8s.get("pdb.yaml") or {}).get("spec") or {}
    report.ok(pdb.get("minAvailable") == 1 and (pdb.get("selector") or {}).get("matchLabels", {}).get("app.kubernetes.io/name") == "ferrium-blueprint",
              "k8s pdb: minAvailable 1 o selector non validi")
    k8s_net = {name: d for name, d in k8s.items() if d.get("kind") == "NetworkPolicy"}
    deny = k8s_net.get("networkpolicy-default-deny.yaml") or {}
    allow = (k8s_net.get("networkpolicy-allow.yaml") or {}).get("spec") or {}
    report.ok(set((deny.get("spec") or {}).get("policyTypes") or []) >= {"Ingress", "Egress"},
              "k8s networkpolicy default-deny: policyTypes Ingress+Egress mancanti")
    ing_ok = any(
        (r.get("from") or []) and any("namespaceSelector" in f for f in r["from"])
        and any(p.get("port") == 8080 for p in (r.get("ports") or []))
        for r in (allow.get("ingress") or [])
    )
    report.ok(ing_ok, "k8s networkpolicy-allow: ingresso sulla 8080 da namespace ingress mancante")
    eg_ok = any(
        (r.get("to") or []) and any("namespaceSelector" in t for t in r["to"])
        and any(p.get("port") == 53 for p in (r.get("ports") or []))
        for r in (allow.get("egress") or [])
    )
    report.ok(eg_ok, "k8s networkpolicy-allow: uscita DNS (53) verso kube-system mancante")

    # --- OpenShift
    ocp = _load_manifest_dir(report, "deploy/openshift", OCP_FILES)
    ns_labels = ((ocp.get("namespace.yaml") or {}).get("metadata") or {}).get("labels") or {}
    report.ok(ns_labels.get("pod-security.kubernetes.io/enforce") == "restricted",
              "openshift namespace: Pod Security Admission 'restricted' mancante")
    report.ok((ocp.get("serviceaccount.yaml") or {}).get("automountServiceAccountToken") is False,
              "openshift serviceaccount: automountServiceAccountToken deve essere false")
    imagestream = (ocp.get("imagestream.yaml") or {}).get("spec") or {}
    report.ok(imagestream.get("lookupPolicy", {}).get("local") is True,
              "openshift imagestream: lookupPolicy.local deve essere true")
    build = ocp.get("buildconfig.yaml") or {}
    bspec = build.get("spec") or {}
    git = (bspec.get("source") or {}).get("git") or {}
    report.ok((bspec.get("source") or {}).get("type") == "Git"
              and git.get("uri") == "https://github.com/D-K-oss/Ferrium.git" and git.get("ref") == "main",
              f"openshift buildconfig: sorgente Git inattesa (uri={git.get('uri')}, ref={git.get('ref')})")
    docker_strategy = (bspec.get("strategy") or {}).get("dockerStrategy") or {}
    report.ok((bspec.get("strategy") or {}).get("type") == "Docker" and docker_strategy.get("dockerfilePath") == "Dockerfile",
              "openshift buildconfig: strategia Docker/Dockerfile non configurata")
    output_to = (bspec.get("output") or {}).get("to") or {}
    report.ok(output_to.get("kind") == "ImageStreamTag" and output_to.get("name") == "ferrium-blueprint:latest",
              "openshift buildconfig: output ImageStreamTag ferrium-blueprint:latest mancante")
    report.ok(any(t.get("type") == "ConfigChange" for t in (bspec.get("triggers") or [])),
              "openshift buildconfig: trigger ConfigChange mancante")
    dep = ocp.get("deployment.yaml") or {}
    dep_ann = ((dep.get("metadata") or {}).get("annotations")) or {}
    trigger_text = str(dep_ann.get("image.openshift.io/triggers", ""))
    report.ok("ImageStreamTag" in trigger_text and "ferrium-blueprint:latest" in trigger_text,
              "openshift deployment: annotation image.openshift.io/triggers mancante")
    spec = dep.get("spec") or {}
    pod = ((spec.get("template") or {}).get("spec")) or {}
    container = next((c for c in (pod.get("containers") or []) if c.get("name") == "blueprint"), {})
    report.ok(spec.get("replicas", 0) >= 2, "openshift deployment: repliche minime 2 richieste")
    report.ok(container.get("image") == "ferrium-blueprint:latest" and container.get("imagePullPolicy") == "Always",
              f"openshift deployment: immagine/pullPolicy inattesi ({container.get('image')}, {container.get('imagePullPolicy')})")
    report.ok(any(p.get("containerPort") == 8080 and p.get("name") == "http" for p in (container.get("ports") or [])),
              "openshift deployment: containerPort 8080/http mancante")
    _check_workload_security(report, "openshift deployment", container, pod.get("securityContext") or {}, pod, require_uid=False)
    selector = (spec.get("selector") or {}).get("matchLabels") or {}
    template_labels = (((spec.get("template") or {}).get("metadata")) or {}).get("labels") or {}
    report.ok(bool(selector) and all(template_labels.get(k) == v for k, v in selector.items()),
              "openshift deployment: selector non coerente con le label del pod")
    svc = (ocp.get("service.yaml") or {}).get("spec") or {}
    svc_port = next(iter(svc.get("ports") or []), {})
    report.ok(svc_port.get("port") == 80 and svc_port.get("targetPort") == "http"
              and all((svc.get("selector") or {}).get(k) == v for k, v in selector.items()),
              "openshift service: atteso 80 -> targetPort http con selector del deployment")
    route = (ocp.get("route.yaml") or {}).get("spec") or {}
    route_to = route.get("to") or {}
    tls = route.get("tls") or {}
    report.ok(route_to.get("kind") == "Service" and route_to.get("name") == "ferrium-blueprint"
              and (route.get("port") or {}).get("targetPort") == "http",
              "openshift route: destinazione Service ferrium-blueprint:http non valida")
    report.ok(tls.get("termination") == "edge" and tls.get("insecureEdgeTerminationPolicy") == "Redirect",
              "openshift route: TLS edge con redirect HTTP->HTTPS mancante")
    pdb = (ocp.get("pdb.yaml") or {}).get("spec") or {}
    report.ok(pdb.get("minAvailable") == 1, "openshift pdb: minAvailable 1 mancante")
    ocp_net = {name: d for name, d in ocp.items() if d.get("kind") == "NetworkPolicy"}
    deny = ocp_net.get("networkpolicy-default-deny.yaml") or {}
    allow = (ocp_net.get("networkpolicy-allow.yaml") or {}).get("spec") or {}
    report.ok(set((deny.get("spec") or {}).get("policyTypes") or []) >= {"Ingress", "Egress"},
              "openshift networkpolicy default-deny: policyTypes Ingress+Egress mancanti")
    ing_ok = any(
        (r.get("from") or []) and any("namespaceSelector" in f for f in r["from"])
        and any(p.get("port") == 8080 for p in (r.get("ports") or []))
        for r in (allow.get("ingress") or [])
    )
    report.ok(ing_ok, "openshift networkpolicy-allow: ingresso sulla 8080 da openshift-ingress mancante")
    eg_ok = any(
        (r.get("to") or []) and any("namespaceSelector" in t for t in r["to"])
        for r in (allow.get("egress") or [])
    )
    report.ok(eg_ok, "openshift networkpolicy-allow: uscita DNS verso openshift-dns mancante")

    # --- smoke test script
    smoke = read_text("scripts/smoke_container.sh")
    for token in [
        "/healthz", "Content-Security-Policy", "docs/02-apm-model.html", "search-index.json",
        "diagrams/archimate-model.png", "adr/0004-ai-token-guardrails.html",
        "docs/runbooks/kill-switch-docsai.html", "assets/vendor/mermaid.min.js", "404",
    ]:
        report.ok(token in smoke, f"scripts/smoke_container.sh: controllo mancante '{token}'")
    bash = _find_working_bash()
    if bash:
        proc = subprocess.run([bash, "-n", "scripts/smoke_container.sh"], cwd=str(ROOT),
                              capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        report.ok(proc.returncode == 0, f"smoke_container.sh: errore di sintassi bash: {(proc.stderr or '').strip()[:300]}")
    else:
        report.warn("bash funzionante non trovato: controllo sintassi di smoke_container.sh saltato")

    # --- render Kustomize (opzionale, se kubectl è installato)
    if not run_kustomize:
        report.warn("render kubectl kustomize saltato su richiesta (--no-kustomize)")
        return
    kubectl = shutil.which("kubectl")
    if not kubectl:
        report.warn("kubectl non trovato: render Kustomize Kubernetes/OpenShift saltato")
        return
    for rel, extra in (
        ("deploy/kubernetes", ["kind: Ingress", "kind: HorizontalPodAutoscaler"]),
        ("deploy/openshift", ["kind: Route", "kind: BuildConfig", "kind: ImageStream"]),
    ):
        try:
            proc = subprocess.run([kubectl, "kustomize", rel], cwd=str(ROOT), capture_output=True, text=True,
                                  timeout=90, encoding="utf-8", errors="replace")
        except Exception as exc:  # noqa: BLE001
            report.ok(False, f"kubectl kustomize {rel}: {exc}")
            continue
        report.ok(proc.returncode == 0, f"kubectl kustomize {rel} fallito: {(proc.stderr or '').strip()[:400]}")
        output = proc.stdout or ""
        required = ["kind: Namespace", "kind: ServiceAccount", "kind: Deployment", "kind: Service",
                    "kind: PodDisruptionBudget", "kind: NetworkPolicy", *extra]
        missing_kinds = [k for k in required if k not in output]
        report.ok(not missing_kinds, f"kubectl kustomize {rel}: risorse renderizzate mancanti {missing_kinds}")
        report.ok("ferrium-blueprint" in output, f"kubectl kustomize {rel}: output senza risorse ferrium-blueprint")


# --------------------------------------------------------------------------
# 10. Governance — ADR, guardrail documentati, registro waiver
# --------------------------------------------------------------------------
def check_governance(report: Report) -> None:
    adr_readme = read_text("adr/README.md")
    for idx, name in enumerate(ADR_FILES, start=1):
        rel = f"adr/{name}"
        text = read_text(rel)
        num = f"{idx:04d}"
        lines = text.splitlines()
        report.ok(bool(lines) and lines[0].startswith(f"# ADR-{num}"), f"{rel}: titolo atteso '# ADR-{num} — ...'")
        report.ok(re.search(r"\|\s*\*\*Stato\*\*\s*\|\s*Accettato\s*\|", text) is not None,
                  f"{rel}: stato 'Accettato' mancante")
        report.ok(re.search(r"\|\s*\*\*Data\*\*\s*\|\s*\d{4}-\d{2}-\d{2}\s*\|", text) is not None,
                  f"{rel}: data ISO mancante")
        positions: list[int] = []
        for heading in ADR_HEADINGS:
            pos = text.find("\n" + heading + "\n")
            report.ok(pos != -1, f"{rel}: sezione mancante '{heading}'")
            positions.append(pos)
        report.ok(all(p != -1 for p in positions) and positions == sorted(positions),
                  f"{rel}: sezioni ADR mancanti o fuori ordine")
        for i, heading in enumerate(ADR_HEADINGS):
            start = positions[i]
            if start == -1:
                continue
            following = [p for p in positions[i + 1:] if p != -1]
            end = following[0] if following else len(text)
            body = text[start + len(heading):end].strip()
            report.ok(len(body) >= 40, f"{rel}: sezione '{heading}' vuota o troppo corta")
        report.ok(len(lines) >= 60, f"{rel}: ADR troppo corto ({len(lines)} righe)")
        report.ok("€" in text, f"{rel}: nessuna quantificazione economica (€)")
        report.ok("trade-off" in text.lower(), f"{rel}: trade-off non discussi")
        report.ok(name in adr_readme, f"adr/README.md: link mancante a {name}")
        report.ok(f"ADR-{num}" in adr_readme, f"adr/README.md: riferimento ADR-{num} mancante")

    doc06 = read_text("docs/06-architecture-review-governance.md")
    rego = read_text("policies/architecture-guardrails.rego") + "\n" + read_text("policies/ai-guardrails.rego")
    ids = sorted(set(re.findall(r"\b(?:API|SEC|DATA|RES|FIN|AI|REV|LEG)-\d{3}\b", rego)))
    report.ok(len(ids) >= 19, f"guardrail attesi >= 19 nelle policy Rego, trovati {len(ids)}")
    missing_doc = [g for g in ids if g not in doc06]
    report.ok(not missing_doc, "guardrail nelle policy non documentati in docs/06: " + ", ".join(missing_doc))
    for token in ["API-001", "API-002", "API-003", "SEC-001", "SEC-002", "DATA-001", "RES-001", "FIN-001",
                  "FIN-002", "AI-001", "AI-004", "AI-005", "REV-001", "LEG-001"]:
        report.ok(token in rego, f"guardrail {token} non implementato nelle policy Rego")
    doc04 = read_text("docs/04-finops-ai-governance.md")
    for guard in ["AI-001", "AI-002", "AI-003", "AI-004", "AI-005", "DATA-001", "FIN-001", "FIN-002",
                  "RES-001", "RES-002", "SEC-001", "SEC-002"]:
        report.ok(guard in doc04, f"guardrail {guard} non citato in docs/04")
    report.ok(".github/ISSUE_TEMPLATE/architecture-review.yml" in doc06 and
              ".github/ISSUE_TEMPLATE/ai-use-case.yml" in doc04,
              "docs/06 e docs/04 devono collegare gli issue template GitHub")


def check_waivers(report: Report) -> None:
    doc = load_yaml("governance/waiver-register.yaml")
    report.ok(doc.get("kind") == "ArchitectureWaiverRegister", "waiver-register: kind inatteso")
    policy = doc.get("policy") or {}
    report.ok(policy.get("maxDurationDays") == 90, "waiver-register: maxDurationDays deve essere 90")
    report.ok(policy.get("renewalAllowed") is False, "waiver-register: renewalAllowed deve essere false")
    policy_text = " ".join(str(policy.get(k, "")) for k in ("extensionRule", "expiryBehavior")).lower()
    report.ok("nessun rinnovo" in policy_text or "non ammette" in policy_text,
              "waiver-register: extensionRule/expiryBehavior devono vietare il rinnovo automatico")
    report.ok(policy.get("ref") == "policies/finops/tagging-policy.yaml" and (ROOT / policy.get("ref", "")).is_file(),
              "waiver-register: policy.ref non punta alla tagging policy")
    expected_nonwaivable = {"AI-001", "AI-003", "SEC-001", "SEC-002", "LEG-001", "DATA-001"}
    codes = {str(x).split()[0] for x in (policy.get("nonWaivableGuardrails") or [])}
    report.ok(codes == expected_nonwaivable,
              f"waiver-register: guardrail non derogabili {sorted(codes)} (attesi {sorted(expected_nonwaivable)})")
    expected_fields = {
        "waiver_id", "guardrail_id", "service", "requested_by", "owner", "justification", "risk",
        "compensating_controls", "removal_plan", "requested_on", "expires_on", "status", "approved_by", "evidence",
    }
    report.ok(expected_fields <= set(policy.get("requiredFields") or []),
              f"waiver-register: requiredFields incompleti: {sorted(expected_fields - set(policy.get('requiredFields') or []))}")
    report.ok(set((policy.get("approvalMatrix") or {}).keys()) >= {"tier1", "tier2", "tier3"},
              "waiver-register: approvalMatrix deve coprire tier1/tier2/tier3")

    tag = load_yaml("policies/finops/tagging-policy.yaml")
    tag_waivers = tag.get("waivers") or {}
    report.ok(tag_waivers.get("maxDurationDays") == policy.get("maxDurationDays") == 90,
              "allineamento waiver: tagging-policy.maxDurationDays != registro (90)")
    report.ok(tag_waivers.get("renewalAllowed") is False and policy.get("renewalAllowed") is False,
              "allineamento waiver: renewalAllowed deve essere false in entrambi i file")

    waivers = doc.get("waivers")
    if not isinstance(waivers, list):
        report.ok(False, "waiver-register: 'waivers' deve essere una lista")
        return
    report.ok(True, "")
    today = dt.date.today()
    seen: dict[str, dict] = {}
    allowed_status = {"proposed", "approved", "rejected", "expired", "closed"}
    for idx, waiver in enumerate(waivers):
        if not isinstance(waiver, dict):
            report.ok(False, f"waiver[{idx}]: deve essere una mappa")
            continue
        wid = str(waiver.get("waiver_id", ""))
        label = f"waiver[{idx}] '{wid}'"
        missing = sorted(expected_fields - set(waiver))
        report.ok(not missing, f"{label}: campi obbligatori mancanti: {missing}")
        report.ok(re.fullmatch(r"W-\d{4}-\d{3}", wid) is not None, f"{label}: waiver_id deve avere formato W-YYYY-NNN")
        if wid in seen:
            report.ok(False, f"{label}: waiver_id duplicato")
        seen[wid] = waiver
        guard = str(waiver.get("guardrail_id", "")).strip()
        gcode = guard.split()[0] if guard else ""
        report.ok(bool(gcode), f"{label}: guardrail_id mancante")
        report.ok(gcode not in codes, f"{label}: guardrail '{gcode}' non derogabile (nonWaivableGuardrails)")
        report.ok(gcode != "FIN-001", f"{label}: FIN-001 non derogabile su risorse di produzione")
        for field in ("service", "requested_by", "owner", "justification", "removal_plan", "approved_by", "evidence"):
            report.ok(bool(str(waiver.get(field, "")).strip()), f"{label}: campo '{field}' vuoto")
        report.ok(waiver.get("risk") in {"basso", "medio", "alto"}, f"{label}: risk non valido ('{waiver.get('risk')}')")
        controls = waiver.get("compensating_controls")
        report.ok(isinstance(controls, list) and len(controls) > 0 and all(str(c).strip() for c in controls),
                  f"{label}: compensating_controls deve essere una lista non vuota")
        status = waiver.get("status")
        report.ok(status in allowed_status, f"{label}: status non valido ('{status}')")
        for field in ("renewal_allowed", "renewalAllowed", "auto_renew", "autoRenew", "renewed_from"):
            if field in waiver:
                report.ok(waiver.get(field) in (False, None, ""),
                          f"{label}: rinnovo vietato (campo '{field}'={waiver.get(field)!r})")
        dates: dict[str, dt.date] = {}
        for field in ("requested_on", "expires_on"):
            raw = waiver.get(field)
            try:
                dates[field] = dt.date.fromisoformat(str(raw))
            except ValueError:
                report.ok(False, f"{label}: {field} non è una data ISO ('{raw}')")
        if len(dates) == 2:
            span = (dates["expires_on"] - dates["requested_on"]).days
            report.ok(span >= 0, f"{label}: expires_on precede requested_on")
            report.ok(span <= 90, f"{label}: durata {span} giorni > massimo 90")
            if status in ("approved", "proposed"):
                report.ok(dates["expires_on"] >= today,
                          f"{label}: waiver {status} scaduto il {dates['expires_on']} (oggi {today}) — va chiuso")
                report.ok(dates["requested_on"] <= today, f"{label}: waiver {status} con data di richiesta futura")
            if status == "expired":
                report.ok(dates["expires_on"] < today,
                          f"{label}: waiver 'expired' ma scadenza futura ({dates['expires_on']})")
        if "supersedes" in waiver:
            old_id = str(waiver.get("supersedes"))
            old = seen.get(old_id)
            report.ok(old is not None, f"{label}: supersedes '{old_id}' inesistente (deve precedere nel registro)")
            if old is not None:
                report.ok(old.get("status") in {"expired", "closed"},
                          f"{label}: il waiver sostituito '{old_id}' deve essere expired/closed (status={old.get('status')})")
                report.ok(str(waiver.get("requested_on", "")) >= str(old.get("expires_on", "")),
                          f"{label}: il nuovo waiver non può partire prima della scadenza del precedente")


# --------------------------------------------------------------------------
# Riepilogo e main
# --------------------------------------------------------------------------
def print_summary(report: Report) -> int:
    total_checks = sum(int(st.get("checks", 0)) for st in report.stats.values())
    total_errors = len(report.errors)
    print()
    for name, st in report.stats.items():
        status = "OK  " if st.get("errors", 0) == 0 else "FAIL"
        note = f" — {st['note']}" if st.get("note") else ""
        print(f"[{status}] {name:<11} {int(st.get('checks', 0)):>4} controlli, {int(st.get('errors', 0))} errori{note}")
    if report.warnings:
        print("\nAvvisi:")
        for warning in report.warnings:
            print(f"  - {warning}")
    if report.errors:
        print(f"\nErrori ({len(report.errors)}):")
        for error in report.errors:
            print(f"  - {error}")
        print(f"\nRISULTATO: VALIDAZIONE FALLITA — {total_errors} errori su {total_checks} controlli")
        return 1
    print(f"\nRISULTATO: VALIDAZIONE SUPERATA — {total_checks} controlli, 0 errori, {len(report.warnings)} avvisi")
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(description="Validazione del repository Ferrium Blueprint.")
    parser.add_argument("--opa", metavar="PATH", help="binario OPA esplicito")
    parser.add_argument("--require-opa", action="store_true", help="fallisce se OPA non è disponibile")
    parser.add_argument("--skip-opa", action="store_true", help="salta i test OPA")
    parser.add_argument("--no-kustomize", action="store_true", help="salta kubectl kustomize")
    parser.add_argument("--debug", action="store_true", help="rilancia le eccezioni inattese")
    args = parser.parse_args(argv)

    print(f"Validazione Ferrium Blueprint — {ROOT}")
    report = Report()
    run_section(report, "struttura", check_structure, debug=args.debug)
    run_section(report, "link", check_links, debug=args.debug)
    metrics = run_section(report, "apm", check_apm, debug=args.debug) or []
    capability_map = run_section(report, "capacita", check_capabilities, metrics, debug=args.debug) or {}
    run_section(report, "numeri", check_numbers, metrics, debug=args.debug)
    run_section(report, "yaml", check_yaml, debug=args.debug)
    opa_path = find_opa(args.opa)
    run_section(report, "opa", check_opa, opa_path, args.require_opa, args.skip_opa, debug=args.debug)
    run_section(report, "archimate", check_archimate, capability_map, debug=args.debug)
    run_section(report, "mermaid", check_mermaid, debug=args.debug)
    run_section(report, "hosting", check_hosting, not args.no_kustomize, debug=args.debug)
    run_section(report, "governance", check_governance, debug=args.debug)
    run_section(report, "waiver", check_waivers, debug=args.debug)
    return print_summary(report)





if __name__ == "__main__":
    raise SystemExit(main())
