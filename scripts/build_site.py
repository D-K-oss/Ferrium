#!/usr/bin/env python3
"""Build the Ferrium Blueprint static documentation portal.

Il portale è un sito statico navigabile (nessun server applicativo, nessuna
risorsa esterna): i Markdown del repository vengono convertiti in HTML, i
diagrammi Mermaid sono renderizzati nel browser con la libreria inclusa in
``site/assets/vendor``, il modello ArchiMate è esposto come PNG/SVG nativo e
gli altri file del repository (CSV, YAML, Rego, .mmd, .archimate, ...) sono
copiati nel sito per essere scaricati o ispezionati.

Uso:
    python scripts/build_site.py --output dist
    python -m http.server 8080 --directory dist

Richiede solo il pacchetto ``markdown`` (nessuna dipendenza di rete).
"""
from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

try:
    import markdown
except ImportError:  # pragma: no cover
    sys.exit("Dipendenza mancante: installa con `python -m pip install markdown`.")

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_NAME = "Ferrium Blueprint"
SITE_TAGLINE = "Strategic Modernization & AI Governance"
REPO_URL = "https://github.com/D-K-oss/Ferrium"

# Directory/copy settings ------------------------------------------------------
EXCLUDED_DIRS = {
    ".git", ".github-cache", "dist", "site", "node_modules", "__pycache__",
    ".pytest_cache", ".venv", "venv", ".idea", ".vscode", ".tools", ".mypy_cache",
    "fonts",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}
EXCLUDED_FILES = {".DS_Store", "Thumbs.db"}

GROUP_ORDER = ["Panoramica", "Documenti", "Runbook", "ADR", "Diagrammi", "Risorse"]

DIR_META = {
    "policies": (
        "Policy e guardrail",
        "Policy as code (OPA/Rego) e policy FinOps: guardrail architetturali, "
        "guardrail AI e tagging obbligatorio. Eseguono in CI e davanti a ogni richiesta AI.",
    ),
    ".github/ISSUE_TEMPLATE": (
        "Issue template di governance",
        "Form di richiesta Architecture Review e intake dei use case AI.",
    ),
    ".github/workflows": (
        "Workflow CI",
        "Automazione di validazione, test OPA, build e smoke test del container.",
    ),
    "deploy": (
        "Deploy Kubernetes e OpenShift",
        "Manifest hardened, Kustomize e risorse OpenShift per ospitare il portale.",
    ),
    "governance": (
        "Registro waiver",
        "Registro dei waiver di architettura con scadenza e compensazioni.",
    ),
    "scripts": (
        "Script di build e validazione",
        "Generazione del modello ArchiMate, export PNG, build del portale e validazione del repository.",
    ),
    "templates": (
        "Template operativi",
        "Template per ADR, Architecture Review, AI Use Case Intake e Architecture Contract.",
    ),
    "nginx": (
        "Configurazione Nginx",
        "Server block hardened del container runtime (porta 8080, security header, /healthz).",
    ),
    "diagrams": ("Diagrammi", "Sorgenti e export dei diagrammi."),
}

MERMAID_CARD = """<div class="diagram-card">
  <div class="diagram-toolbar">
    <span class="diagram-kind">Diagramma Mermaid</span>
    <div class="diagram-actions"><button type="button" class="diagram-zoom" data-zoom aria-label="Ingrandisci il diagramma">Ingrandisci</button></div>
  </div>
  <div class="diagram-scroll"><pre class="mermaid">{source}</pre></div>
</div>"""

SEARCH_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.2-3.2"></path></svg>'
)
MENU_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"></path></svg>'
)

# Gallery metadata -------------------------------------------------------------
ARCHIMATE_IMAGE = "archimate-model.png"
ARCHIMATE_VIEWS = {
    "archimate-model.archimate": "Modello nativo Archi 5.x (ArchiMate 3.2)",
    "archimate-model.png": "Export PNG — vista principale (3360×2520)",
    "archimate-model.svg": "Export SVG vettoriale",
}
MERMAID_GALLERY = [
    {
        "section": "c4",
        "file": "c4-context.mmd",
        "title": "C4 Level 1 — System Context",
        "kind": "C4 · System Context",
        "lead": "Attori (cliente B2B, driver, vettore partner, operations, finance), piattaforma composable, "
                "sistemi esterni e regolatori. Il monolite FREIGHT-ONE è un sistema esterno temporaneo in erosione fino al Q4 2028.",
    },
    {
        "section": "c4",
        "file": "c4-containers.mmd",
        "title": "C4 Level 2 — Container",
        "kind": "C4 · Container",
        "lead": "Edge e identità, experience layer, 8 servizi di dominio S1–S8, event backbone, piattaforma dati/AI, "
                "FinOps e osservabilità. Ogni contenitore dichiara tecnologia e responsabilità.",
    },
    {
        "section": "flussi",
        "file": "apm-decision-flow.mmd",
        "title": "APM — scoring e decision routing",
        "kind": "Flowchart · APM",
        "lead": "Dagli input (BV, SF, TR, run cost) alla priorità 20–100 e alle regole Retire / Consolidate / Modernize / Retain, "
                "fino al gate Q1 2027 e ai quick win.",
    },
    {
        "section": "flussi",
        "file": "migration-sequence.mmd",
        "title": "Transizione Strangler Fig — sequenza end-to-end",
        "kind": "Sequence · Migrazione",
        "lead": "Wave 0, Wave 1 e Wave 2: autenticazione sul gateway, outbox transazionale, CDC verso il lakehouse, "
                "parallel run, cutover con feature flag e decommissioning di FREIGHT-ONE.",
    },
    {
        "section": "flussi",
        "file": "finops-ai-guardrails.mmd",
        "title": "FinOps e AI Guardrails — flusso di richiesta AI",
        "kind": "Flowchart · AI Governance",
        "lead": "Guardrail bloccanti AI-001…AI-004, DLP, model routing, output validation, human-in-the-loop, "
                "Token Ledger, kill switch e audit log.",
    },
    {
        "section": "flussi",
        "file": "review-workflow.mmd",
        "title": "Architecture Review — guardrail automatici, tier e waiver",
        "kind": "Flowchart · Governance",
        "lead": "Controlli automatici in CI, tiering con SLA 2/5/10 giorni, decisioni, ADR e contract, "
                "waiver a scadenza massima 90 giorni e feedback loop sulle metriche.",
    },
]
GALLERY_SECTIONS = [
    ("archimate", "Modello ArchiMate 3.2 — Target Architecture 2028"),
    ("c4", "Diagrammi C4 — contesto e container"),
    ("flussi", "APM, transizione, FinOps/AI governance e Architecture Review"),
]


# --------------------------------------------------------------------- helpers
def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def strip_tags(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def split_heading(h1: str) -> tuple[str, str]:
    """Return (numeric prefix, rest) from a heading like '04 — FinOps e AI Governance'."""
    clean = re.sub(r"[*_`]", "", h1).strip()
    match = re.match(r"^([A-Za-z]{0,4}-?\d{2,4}|\d{2,4})\s*[—–-]\s*(.+)$", clean)
    if match:
        return match.group(1), match.group(2).strip()
    return "", clean


def first_h1(md_text: str, fallback: str) -> str:
    for line in md_text.splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def first_description(md_text: str) -> str:
    lines = md_text.splitlines()
    in_code = False
    for raw in lines:
        line = raw.strip()
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not line or line.startswith(("#", ">", "|", "!", "---")):
            continue
        if re.match(r"^[-*+]\s", line) or re.match(r"^\d+[.)]\s", line):
            continue
        text = markdown_to_plain(line)
        if len(text) >= 40:
            return text if len(text) <= 220 else text[:217].rstrip() + "…"
    return ""


def markdown_to_plain(md_text: str) -> str:
    """Rough Markdown → plain text, sufficient for search and meta descriptions."""
    text = re.sub(r"```.*?```", " ", md_text, flags=re.S)
    text = re.sub(r"~~~.*?~~~", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\|?\s*:?-{2,}:?\s*\|?", " ", text)
    text = re.sub(r"^\s{0,3}#{1,6}\s*", "", text, flags=re.M)
    text = re.sub(r"^\s{0,3}>\s?", "", text, flags=re.M)
    text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.M)
    text = re.sub(r"[*_`~]", "", text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|])", r"\1", text)
    text = text.replace("|", " ")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def human_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.1f} MB"


def md_link_targets(md_text: str) -> list[str]:
    """Raw link/image targets in a Markdown document (ignores code fences)."""
    cleaned = re.sub(r"```.*?```", " ", md_text, flags=re.S)
    return [m.group(1) for m in re.finditer(r"!?\[[^\]]*\]\(([^)\s]+)", cleaned)]


@dataclass
class Page:
    src: str
    out: str
    group: str
    order: tuple
    title: str = ""
    nav_label: str = ""
    nav_num: str = ""
    show_in_nav: bool = True
    kind: str = "doc"  # doc | gallery | listing
    markdown_text: str = ""
    html_body: str = ""
    toc: list = field(default_factory=list)
    plain_text: str = ""
    description: str = ""
    headings: list = field(default_factory=list)
    dir_rel: str = ""

    @property
    def is_home(self) -> bool:
        return self.out == "index.html"


@dataclass
class SiteContext:
    root: Path
    pages: list
    page_map: dict
    dir_out: dict
    listings: dict
    static_files: set
    static_dirs: set
    unresolved: list = field(default_factory=list)


# ------------------------------------------------------------- repo discovery
def discover_repo(root: Path) -> tuple[set, set]:
    files: set = set()
    dirs: set = set()
    for path in root.rglob("*"):
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts):
            continue
        rel = "/".join(rel_parts)
        if path.is_dir():
            dirs.add(rel)
        elif path.is_file() and path.suffix not in EXCLUDED_SUFFIXES and path.name not in EXCLUDED_FILES:
            files.add(rel)
    return files, dirs


def out_path_for_source(src_rel: str) -> str:
    base = src_rel[:-3] if src_rel.endswith(".md") else src_rel
    if base.endswith("/README") or base == "README":
        base = base[: -len("README")] + "index" if base != "README" else "index"
    elif base.lower().endswith("/readme"):
        base = base[: -len("readme")] + "index"
    return base + ".html"


def collect_pages(root: Path) -> list[Page]:
    pages: list[Page] = []

    def add_md(src_rel: str, group: str, order: tuple, nav_num: str | None = None,
               show_in_nav: bool = True, out_override: str | None = None) -> Page:
        path = root / src_rel
        md_text = path.read_text(encoding="utf-8")
        h1 = first_h1(md_text, path.stem)
        num, rest = split_heading(h1)
        if nav_num is None:
            nav_num = num
        page = Page(
            src=src_rel,
            out=out_override or out_path_for_source(src_rel),
            group=group,
            order=order,
            title=h1,
            nav_label=rest or h1,
            nav_num=nav_num,
            show_in_nav=show_in_nav,
            kind="doc",
            markdown_text=md_text,
            description=first_description(md_text),
        )
        pages.append(page)
        return page

    # Home
    home = add_md("README.md", "Panoramica", (0, 0), show_in_nav=True, out_override="index.html")
    home.nav_label = "Blueprint e business case"

    # Docs (top level, ordered by filename)
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for i, path in enumerate(sorted(docs_dir.glob("*.md"), key=lambda p: p.name.lower())):
            src_rel = path.relative_to(root).as_posix()
            add_md(src_rel, "Documenti", (1, i))

    # Runbooks
    runbook_dir = docs_dir / "runbooks"
    if runbook_dir.is_dir():
        for i, path in enumerate(sorted(runbook_dir.glob("*.md"), key=lambda p: p.name.lower())):
            src_rel = path.relative_to(root).as_posix()
            h1 = first_h1(path.read_text(encoding="utf-8"), path.stem)
            page = add_md(src_rel, "Runbook", (2, i), nav_num="")
            page.nav_label = re.sub(r"^Runbook\s*[—–-]\s*", "", h1).strip() or h1

    # ADR
    adr_dir = root / "adr"
    if adr_dir.is_dir():
        readme = adr_dir / "README.md"
        if readme.is_file():
            page = add_md("adr/README.md", "ADR", (4, 0), nav_num="",
                          out_override="adr/index.html")
            page.nav_label = "Indice e stato degli ADR"
        adr_files = sorted(p for p in adr_dir.glob("*.md") if p.name.lower() != "readme.md")
        for i, path in enumerate(adr_files, start=1):
            src_rel = path.relative_to(root).as_posix()
            page = add_md(src_rel, "ADR", (4, i))
            if page.nav_num:
                page.nav_label = page.nav_label

    # Templates
    tpl_dir = root / "templates"
    if tpl_dir.is_dir():
        for i, path in enumerate(sorted(tpl_dir.glob("*.md"), key=lambda p: p.name.lower())):
            src_rel = path.relative_to(root).as_posix()
            page = add_md(src_rel, "Risorse", (6, i), nav_num="")
            if page.out == "templates/index.html":
                page.nav_label = "Indice template"

    # Gallery
    gallery = Page(
        src="diagrams/index.html",
        out="diagrams/index.html",
        group="Diagrammi",
        order=(5, 0),
        title="Diagrammi e modello ArchiMate",
        nav_label="Galleria diagrammi e modello",
        nav_num="",
        show_in_nav=True,
        kind="gallery",
    )
    pages.append(gallery)
    return pages


def expand_dirs(root: Path, base_dirs: set) -> set:
    """Add every existing subdirectory below the given dirs (so listings link to listings)."""
    result = set(base_dirs)
    queue = list(base_dirs)
    while queue:
        current = queue.pop()
        directory = root / current
        if not directory.is_dir():
            continue
        for child in directory.iterdir():
            if not child.is_dir():
                continue
            rel = child.relative_to(root).as_posix()
            if rel not in result:
                result.add(rel)
                queue.append(rel)
    return result


def collect_referenced_dirs(root: Path, pages: list[Page], static_dirs: set) -> set:
    refs: set = set()
    for page in pages:
        if page.kind != "doc":
            continue
        src_dir = posixpath.dirname(page.src) or "."
        for target in md_link_targets(page.markdown_text):
            if target.startswith(("http://", "https://", "mailto:", "tel:", "#", "//")):
                continue
            path = unquote(target.split("#")[0].split("?")[0])
            if not path:
                continue
            norm = posixpath.normpath(path.lstrip("/") if path.startswith("/") else posixpath.join(src_dir, path))
            if norm in static_dirs:
                refs.add(norm)
    return refs


# --------------------------------------------------------------- HTML building
TABLE_RE = re.compile(r"<table>(.*?)</table>", re.S)
MERMAID_RE = re.compile(r'<pre><code class="language-mermaid">(.*?)</code></pre>', re.S)
LINK_ATTR_RE = re.compile(r'(href|src)="([^"]*)"')
TOC_HEADING_RE = re.compile(r'<h([23]) id="([^"]+)">(.*?)</h\1>', re.S)
TOC_STRIP_RE = re.compile(r'<a[^>]*class="headerlink"[^>]*>.*?</a>', re.S)

SKIP_SCHEMES = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "//")
# Il logo è mostrato nella hero del portale: evita il duplicato nel corpo Markdown della home.
HOME_LOGO_RE = re.compile(r'^\s*<img\b[^>]*\bsrc="(?:\./)?Logo\.jpeg"[^>]*>\s*(?:\n+|$)', re.I | re.M)


def wrap_tables(rendered: str) -> str:
    return TABLE_RE.sub(lambda m: f'<div class="table-wrap"><table>{m.group(1)}</table></div>', rendered)


def replace_mermaid_blocks(rendered: str) -> str:
    def _replacement(match: re.Match) -> str:
        source = html.unescape(match.group(1))
        return MERMAID_CARD.format(source=html.escape(source, quote=False))

    return MERMAID_RE.sub(_replacement, rendered)


def rewrite_links(rendered: str, page: Page, ctx: SiteContext) -> str:
    src_dir = posixpath.dirname(page.src) or "."
    out_dir = posixpath.dirname(page.out) or "."

    def _resolve(raw: str) -> str | None:
        value = html.unescape(raw)
        if not value or value.startswith("#") or value.startswith(SKIP_SCHEMES):
            return None
        # Split query/fragment to preserve them verbatim.
        fragment = ""
        query = ""
        if "#" in value:
            value, fragment = value.split("#", 1)
            fragment = "#" + fragment
        if "?" in value:
            value, query = value.split("?", 1)
            query = "?" + query
        if not value:
            return None
        decoded = unquote(value)
        if decoded.startswith("/"):
            target = posixpath.normpath(decoded.lstrip("/"))
        else:
            target = posixpath.normpath(posixpath.join(src_dir, decoded))
        if target.startswith(".."):
            return None
        if target in ctx.page_map:
            mapped = ctx.page_map[target]
        elif target in ("", "."):
            mapped = "index.html"
        elif target in ctx.dir_out:
            mapped = ctx.dir_out[target]
        elif target in ctx.static_files:
            mapped = target
        else:
            ctx.unresolved.append((page.src, raw))
            return None
        return posixpath.relpath(mapped, out_dir) + query + fragment

    def _replace(match: re.Match) -> str:
        attr, raw = match.group(1), match.group(2)
        resolved = _resolve(raw)
        if resolved is None:
            return match.group(0)
        return f'{attr}="{esc(resolved)}"'

    return LINK_ATTR_RE.sub(_replace, rendered)


def extract_toc(rendered: str) -> list[tuple[int, str, str]]:
    toc = []
    for match in TOC_HEADING_RE.finditer(rendered):
        level = int(match.group(1))
        ident = html.unescape(match.group(2))
        label = strip_tags(TOC_STRIP_RE.sub("", match.group(3)))
        if label:
            toc.append((level, ident, label))
    return toc


def render_markdown_page(page: Page, ctx: SiteContext) -> None:
    md = markdown.Markdown(
        extensions=["extra", "toc", "sane_lists"],
        extension_configs={"toc": {"toc_depth": "2-3", "anchorlink": False, "permalink": False}},
        output_format="html5",
    )
    source_md = page.markdown_text
    if page.is_home:
        source_md = HOME_LOGO_RE.sub("", source_md, count=1)
    rendered = md.convert(source_md)
    rendered = replace_mermaid_blocks(rendered)
    rendered = wrap_tables(rendered)
    rendered = rewrite_links(rendered, page, ctx)
    page.html_body = rendered
    page.toc = extract_toc(rendered)
    page.plain_text = markdown_to_plain(page.markdown_text)
    page.headings = [label for _, _, label in page.toc]
    if not page.description:
        page.description = first_description(page.markdown_text)


def render_gallery_page(page: Page, ctx: SiteContext) -> None:
    root = ctx.root
    parts: list[str] = ['<div class="markdown-body">']
    parts.append(
        '<p class="gallery-lead">Tutti i diagrammi del blueprint in un\'unica pagina: il modello ArchiMate 3.2 nativo, '
        'i diagrammi C4 e i flussi APM, transizione Strangler Fig, FinOps/AI governance e Architecture Review. '
        'I diagrammi Mermaid sono renderizzati nel browser; il modello ArchiMate è disponibile come immagine e come file '
        'nativo apribile con Archi 5.x.</p>'
    )
    toc = []
    for section_id, section_title in GALLERY_SECTIONS:
        toc.append((2, section_id, section_title))
        parts.append(f'<section class="gallery-section"><h2 id="{esc(section_id)}">{esc(section_title)}</h2>')
        if section_id == "archimate":
            parts.append(
                '<p class="gallery-lead">Cinque layer — Strategy &amp; Motivation, Business, Application, Technology, '
                'Implementation &amp; Migration — con 20 capability (C01–C20), 5 attori, 4 processi, 8 servizi di dominio '
                'S1–S8, 4 piattaforme condivise e 3 wave di migrazione. Il modello nativo contiene due viste editabili: '
                '<em>Ferrium Target Architecture 2028</em> e <em>Transition Roadmap</em>.</p>'
            )
            png = root / "diagrams" / ARCHIMATE_IMAGE
            dims = "3360×2520"
            if png.is_file():
                try:
                    from PIL import Image  # optional: only for the caption

                    with Image.open(png) as img:
                        dims = f"{img.width}×{img.height}"
                except Exception:  # pragma: no cover - Pillow facoltativo
                    pass
            parts.append(
                '<figure class="archimate-figure">'
                f'<img class="zoomable" src="{esc(ARCHIMATE_IMAGE)}" alt="Modello ArchiMate 3.2 — Ferrium Target Architecture 2028" '
                'width="1680" height="1260" tabindex="0" role="button">'
                f'<figcaption>Ferrium Composable Logistics Platform — Target Architecture 2028 · PNG {esc(dims)} · '
                'clicca per ingrandire e scorrere</figcaption></figure>'
            )
            parts.append('<div class="download-row">')
            chips = [
                ("archimate-model.png", f"PNG ({dims})"),
                ("archimate-model.svg", "SVG vettoriale"),
                ("archimate-model.archimate", "Modello Archi 5.x (.archimate)"),
            ]
            for filename, label in chips:
                parts.append(f'<a class="download-chip" href="{esc(filename)}" download>{esc(label)}</a>')
            parts.append("</div>")
            parts.append(
                '<p class="gallery-lead">Rigenerazione: <code>python scripts/generate_archimate.py</code> produce il modello '
                'nativo e l\'SVG; <code>python scripts/export_archimate_png.py</code> produce il PNG con Pillow.</p>'
            )
        else:
            sections = [item for item in MERMAID_GALLERY if item["section"] == section_id]
            if section_id == "c4":
                parts.append(
                    '<p class="gallery-lead">I due livelli C4 ricavati da <code>diagrams/c4-context.mmd</code> e '
                    '<code>diagrams/c4-containers.mmd</code>, allineati a <code>docs/03-target-architecture.md</code>.</p>'
                )
            else:
                parts.append(
                    '<p class="gallery-lead">I flussi decisionali e operativi: scoring APM, strangler end-to-end, '
                    'guardrail AI con Token Ledger, review automatica con tier e waiver.</p>'
                )
            for item in sections:
                mmd_path = root / "diagrams" / item["file"]
                if not mmd_path.is_file():
                    continue
                source = mmd_path.read_text(encoding="utf-8")
                anchor = item["file"].replace(".mmd", "")
                parts.append(f'<h3 id="{esc(anchor)}">{esc(item["title"])}</h3>')
                parts.append(f'<p class="gallery-lead">{esc(item["lead"])}</p>')
                parts.append(
                    f'<div class="diagram-card" data-title="{esc(item["title"])}">'
                    '<div class="diagram-toolbar">'
                    f'<span class="diagram-kind">{esc(item["kind"])}</span>'
                    '<div class="diagram-actions">'
                    f'<a class="diagram-source" href="{esc(item["file"])}" download>Sorgente .mmd</a>'
                    '<button type="button" class="diagram-zoom" data-zoom aria-label="Ingrandisci il diagramma">Ingrandisci</button>'
                    '</div></div>'
                    f'<div class="diagram-scroll"><pre class="mermaid">{html.escape(source, quote=False)}</pre></div>'
                    "</div>"
                )
        parts.append("</section>")
    parts.append("</div>")
    page.html_body = "\n".join(parts)
    page.toc = toc
    page.headings = [t for _, _, t in toc] + [item["title"] for item in MERMAID_GALLERY]
    page.plain_text = (
        "Diagrammi e modello ArchiMate 3.2 del blueprint Ferrium. Modello nativo Archi con viste Ferrium Target Architecture 2028 "
        "e Transition Roadmap, export PNG e SVG. Diagrammi C4 System Context e Container: attori, piattaforma composable, "
        "servizi di dominio S1-S8, event backbone, lakehouse, AI Gateway. Flussi: scoring APM con priorità e decisioni "
        "Retire Consolidate Modernize Retain; transizione Strangler Fig con outbox, CDC, parallel run e decommissioning; "
        "FinOps e AI guardrail con Token Ledger, DLP, model routing, kill switch; Architecture Review automatica con tier, "
        "SLA, waiver a 90 giorni e ADR."
    )
    page.description = "Galleria dei diagrammi: modello ArchiMate 3.2, C4 Context e Container, APM, Strangler Fig, FinOps/AI governance, Architecture Review."


def render_listing_page(page: Page, ctx: SiteContext) -> None:
    root = ctx.root
    directory = root / page.dir_rel
    title, intro = DIR_META.get(
        page.dir_rel,
        (f"Indice — {page.dir_rel}/", f"File e cartelle presenti in <code>{esc(page.dir_rel)}/</code> nel repository."),
    )
    page.title = title
    page.description = strip_tags(intro)[:200]
    items: list[str] = []
    if directory.is_dir():
        children = sorted(directory.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        for child in children:
            if child.name in EXCLUDED_DIRS or child.suffix in EXCLUDED_SUFFIXES or child.name in EXCLUDED_FILES:
                continue
            rel = child.relative_to(root).as_posix()
            name = child.name + ("/" if child.is_dir() else "")
            if child.is_dir():
                href = posixpath.relpath(ctx.dir_out.get(rel, f"{rel}/index.html"), posixpath.dirname(page.out) or ".")
                size = "cartella"
            else:
                href = posixpath.relpath(rel, posixpath.dirname(page.out) or ".")
                size = human_size(child.stat().st_size)
            items.append(
                f'<li><a class="file-name" href="{esc(href)}">{esc(name)}</a>'
                f'<span class="file-size">{esc(size)}</span></li>'
            )
    listing = "\n".join(items)
    page.html_body = f'{intro}\n<ul class="listing">{listing}</ul>'
    page.toc = []
    page.plain_text = strip_tags(intro)
    page.headings = []


# ---------------------------------------------------------------- page shell
def nav_pages(ctx: SiteContext) -> list[Page]:
    pages = [p for p in ctx.pages if p.show_in_nav]
    return sorted(pages, key=lambda p: (GROUP_ORDER.index(p.group) if p.group in GROUP_ORDER else 99, p.order, p.title))


def render_sidebar(current: Page, ctx: SiteContext) -> str:
    prefix = root_prefix(current.out)
    items = nav_pages(ctx)
    groups: dict[str, list[str]] = {}
    for page in items:
        if page is current:
            aria = ' aria-current="page"'
        else:
            aria = ""
        href = prefix + page.out
        label = page.nav_label or page.title
        if page.nav_num:
            item = (
                f'<li><a class="nav-link" href="{esc(href)}" title="{esc(page.title)}"{aria}>'
                f'<span class="nav-num">{esc(page.nav_num)}</span>'
                f'<span class="nav-text">{esc(label)}</span></a></li>'
            )
        else:
            item = (
                f'<li><a class="nav-link is-plain" href="{esc(href)}" title="{esc(page.title)}"{aria}>'
                f'<span class="nav-text">{esc(label)}</span></a></li>'
            )
        groups.setdefault(page.group, []).append(item)
    out = ['<nav class="sidebar" id="sidebar" aria-label="Navigazione del blueprint">']
    for group in GROUP_ORDER:
        if group not in groups:
            continue
        out.append(f'<div class="nav-group"><p class="nav-group-title">{esc(group)}</p><ul class="nav-list">')
        out.extend(groups[group])
        out.append("</ul></div>")
    out.append(
        '<div class="sidebar-foot"><strong>Scenario illustrativo.</strong> Ferrium Logistics S.p.A. e tutti i dati '
        'economici sono fittizi e coerenti per un business case decisionale.<br>'
        f'<a href="{REPO_URL}" rel="noopener">Repository GitHub</a> · Licenza MIT</div>'
    )
    out.append("</nav>")
    return "\n".join(out)


def render_hero(ctx: SiteContext) -> str:
    prefix = ""
    actions = [
        (prefix + "docs/02-apm-model.html", "Business case e APM", "btn btn-primary"),
        (prefix + "docs/03-target-architecture.html", "Architettura target", "btn btn-ghost"),
        (prefix + "diagrams/index.html", "Modello ArchiMate", "btn btn-ghost"),
        (prefix + "adr/index.html", "Decisioni (ADR)", "btn btn-ghost"),
    ]
    buttons = "".join(f'<a class="{cls}" href="{esc(href)}">{esc(label)}</a>' for href, label, cls in actions)
    stats = [
        ("−39%", "run applicativo a regime: −€19,82M/anno"),
        ("€26,58M", "investimento one-off 2027–2028 · €5,80M in Q1"),
        ("+€32,4M", "NPV 5 anni @ 8% · ROI 189% · payback ~30 mesi"),
        ("Q4 2028", "spegnimento del monolite FREIGHT-ONE (A01)"),
    ]
    stat_html = "".join(f"<li><strong>{esc(v)}</strong><span>{esc(l)}</span></li>" for v, l in stats)
    return f"""<section class="hero" aria-label="Sintesi del blueprint">
  <div class="hero-inner">
    <div class="hero-brand">
      <img class="hero-logo" src="{esc(prefix + "Logo.jpeg")}" width="84" height="84" alt="Logo Ferrium Logistics S.p.A.">
      <p class="hero-eyebrow">Scenario illustrativo · Ferrium Logistics S.p.A.</p>
    </div>
    <h1>Strategic Modernization &amp; AI Governance Blueprint</h1>
    <p class="hero-lead">Da FREIGHT-ONE a una piattaforma logistica composable, API-first e governata: 20 capacità,
    30 applicazioni razionalizzate, 8 decisioni architetturali, FinOps e AI governance dal Day 1.</p>
    <div class="hero-actions">{buttons}</div>
    <ul class="hero-stats">{stat_html}</ul>
  </div>
</section>"""


def render_toc(page: Page) -> str:
    if not page.toc:
        return ""
    out = ['<aside class="toc" aria-label="Indice della pagina"><p class="toc-title">In questa pagina</p><ul class="toc-list">']
    for level, ident, label in page.toc:
        cls = "toc-h3" if level == 3 else "toc-h2"
        out.append(f'<li class="{cls}"><a href="#{esc(ident)}">{esc(label)}</a></li>')
    out.append("</ul></aside>")
    return "\n".join(out)


def render_pager(page: Page, ctx: SiteContext) -> str:
    items = nav_pages(ctx)
    try:
        idx = next(i for i, p in enumerate(items) if p.out == page.out)
    except StopIteration:
        return ""
    prev_page = items[idx - 1] if idx > 0 else None
    next_page = items[idx + 1] if idx + 1 < len(items) else None
    if not prev_page and not next_page:
        return ""
    out_dir = posixpath.dirname(page.out) or "."

    def link(target: Page | None, direction: str) -> str:
        if target is None:
            return '<span class="pager-spacer" aria-hidden="true"></span>'
        href = posixpath.relpath(target.out, out_dir)
        cls = "pager-next" if direction == "next" else "pager-prev"
        label = "Successivo" if direction == "next" else "Precedente"
        title = ("← " if direction == "prev" else "") + target.title + (" →" if direction == "next" else "")
        return (
            f'<a class="{cls}" href="{esc(href)}" rel="{direction}">'
            f'<span class="pager-label">{label}</span>'
            f'<span class="pager-title">{esc(title)}</span></a>'
        )

    return f'<nav class="pager" aria-label="Pagine adiacenti">{link(prev_page, "prev")}{link(next_page, "next")}</nav>'


def render_breadcrumb(page: Page, ctx: SiteContext) -> str:
    prefix = root_prefix(page.out)
    crumbs = []
    if not page.is_home:
        crumbs.append(f'<a href="{esc(prefix + "index.html")}">Panoramica</a>')
    if page.group not in ("Panoramica",):
        crumbs.append(f'<span>{esc(page.group)}</span>')
    if not page.is_home:
        crumbs.append(f'<span aria-current="page">{esc(page.title)}</span>')
    else:
        crumbs.append('<span aria-current="page">Blueprint e business case</span>')
    reading = ""
    if page.plain_text:
        words = len(page.plain_text.split())
        minutes = max(1, round(words / 190))
        reading = f'<span class="reading">{words} parole · ≈ {min(minutes, 99)} min</span>'
    return (
        '<nav class="breadcrumb" aria-label="Percorso">'
        + '<span class="sep">/</span>'.join(crumbs)
        + f"{reading}</nav>"
    )


def root_prefix(out_rel: str) -> str:
    directory = posixpath.dirname(out_rel) or "."
    rel = posixpath.relpath(".", directory)
    return "" if rel == "." else rel + "/"


def render_shell(page: Page, ctx: SiteContext) -> str:
    prefix = root_prefix(page.out)
    body_classes = []
    if page.is_home:
        body_classes.append("page-home")
    body_classes.append("portal")
    description = page.description or f"{page.title} — {SITE_NAME}: {SITE_TAGLINE}."
    page_title = f"{page.title} · {SITE_NAME}" if not page.is_home else f"{SITE_NAME} — {SITE_TAGLINE}"
    toc_html = render_toc(page)
    layout_class = "layout" if toc_html else "layout no-toc"
    hero_html = render_hero(ctx) if page.is_home else ""
    pager_html = render_pager(page, ctx)
    sidebar_html = render_sidebar(page, ctx)
    crumbs_html = render_breadcrumb(page, ctx)
    article_class = "article markdown-body" if page.kind in ("doc", "listing") else "article"
    year = 2026
    return f"""<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(page_title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="color-scheme" content="light">
  <meta property="og:title" content="{esc(page_title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:type" content="website">
  <link rel="stylesheet" href="{esc(prefix)}assets/styles.css">
  <link rel="icon" type="image/png" sizes="64x64" href="{esc(prefix)}assets/favicon.png">
  <link rel="apple-touch-icon" href="{esc(prefix)}assets/logo-mark.png">
  <script src="{esc(prefix)}assets/vendor/mermaid.min.js" defer></script>
  <script src="{esc(prefix)}assets/app.js" defer></script>
</head>
<body class="{' '.join(body_classes)}" data-root="{esc(prefix)}">
  <a class="skip-link" href="#contenuto">Salta al contenuto</a>
  <header class="topbar">
    <button type="button" class="menu-btn" aria-label="Apri o chiudi la navigazione" aria-controls="sidebar" aria-expanded="false">{MENU_ICON}</button>
    <a class="brand" href="{esc(prefix)}index.html" aria-label="{esc(SITE_NAME)} — home">
      <img class="brand-mark" src="{esc(prefix)}assets/logo-mark.png" width="36" height="36" alt="">
      <span class="brand-text"><strong>{esc(SITE_NAME)}</strong><small>{esc(SITE_TAGLINE)} · Ferrium Logistics S.p.A.</small></span>
    </a>
    <span class="topbar-spacer"></span>
    <button type="button" class="search-trigger" data-search-open aria-label="Apri la ricerca nel blueprint">
      {SEARCH_ICON}<span class="search-label">Cerca nel blueprint…</span><kbd>Ctrl K</kbd>
    </button>
    <a class="topbar-link" href="{REPO_URL}" rel="noopener">GitHub ↗</a>
  </header>
  {sidebar_html}
  <div class="sidebar-overlay" aria-hidden="true"></div>
  <div class="page">
    {hero_html}
    <main id="contenuto" class="{layout_class}">
      <article class="{article_class}">
        {crumbs_html}
        {page.html_body}
        {pager_html}
      </article>
      {toc_html}
    </main>
    <footer class="site-footer">
      <span>{esc(SITE_NAME)} · Strategic Modernization &amp; AI Governance Blueprint · scenario illustrativo, dati fittizi.</span>
      <span><a href="{REPO_URL}" rel="noopener">D-K-oss/Ferrium</a> · Licenza MIT · portale statico generato da <code>scripts/build_site.py</code></span>
    </footer>
  </div>
  <dialog id="lightbox" class="lightbox" aria-label="Vista ingrandita del diagramma">
    <div class="lightbox-head"><strong class="lightbox-title">Diagramma</strong><button type="button" class="lightbox-close" aria-label="Chiudi vista ingrandita">×</button></div>
    <div class="lightbox-body"></div>
  </dialog>
  <dialog id="search-dialog" class="search-dialog" aria-label="Ricerca nel blueprint">
    <div class="search-head">
      {SEARCH_ICON}
      <input id="search-input" class="search-input" type="search" placeholder="Cerca nel blueprint…" autocomplete="off" spellcheck="false" aria-label="Cerca nel blueprint">
      <button type="button" class="search-close" aria-label="Chiudi ricerca">×</button>
    </div>
    <div class="search-hint">Cerca in documenti, ADR, diagrammi e template.</div>
    <ul class="search-results" aria-live="polite"></ul>
  </dialog>
</body>
</html>
"""


# ------------------------------------------------------------------ pipeline
def copy_tree(root: Path, out_dir: Path) -> None:
    def _ignore(directory: str, names: list[str]) -> set[str]:
        ignored = set()
        current = Path(directory).resolve()
        for name in names:
            candidate = current / name
            if name in EXCLUDED_DIRS or name in EXCLUDED_FILES or candidate.suffix in EXCLUDED_SUFFIXES:
                ignored.add(name)
            elif candidate.resolve() == out_dir.resolve():
                ignored.add(name)
        return ignored

    shutil.copytree(root, out_dir, ignore=_ignore, dirs_exist_ok=True)


def build_context(root: Path) -> SiteContext:
    pages = collect_pages(root)
    static_files, static_dirs = discover_repo(root)
    page_map = {p.src: p.out for p in pages if p.kind == "doc"}

    referenced_dirs = collect_referenced_dirs(root, pages, static_dirs)
    referenced_dirs.add("policies")
    all_dirs = expand_dirs(root, referenced_dirs)

    # Directories that already have a generated index page (home, ADR, templates, gallery).
    dir_out: dict[str, str] = {}
    for page in pages:
        if page.out.endswith("/index.html"):
            dir_out[posixpath.dirname(page.out)] = page.out

    listings: dict[str, Page] = {}
    for directory in sorted(all_dirs):
        if directory in dir_out:
            continue
        candidate_out = f"{directory}/index.html"
        title_meta = DIR_META.get(directory)
        group = "Risorse"
        page = Page(
            src=f"{directory}/index.html",
            out=candidate_out,
            group=group,
            order=(6, 900),
            title=title_meta[0] if title_meta else f"Indice — {directory}/",
            nav_label=title_meta[0] if title_meta else directory,
            nav_num="",
            show_in_nav=(directory == "policies"),
            kind="listing",
            dir_rel=directory,
        )
        if directory == "policies":
            page.order = (6, 40)
        pages.append(page)
        listings[directory] = page
        dir_out[directory] = candidate_out

    ctx = SiteContext(
        root=root,
        pages=pages,
        page_map=page_map,
        dir_out=dir_out,
        listings=listings,
        static_files=static_files,
        static_dirs=static_dirs,
    )
    return ctx


def copy_static(root: Path, out_dir: Path) -> None:
    # Copy everything except build inputs (site/) so linked artefacts stay downloadable.
    def _ignore(directory: str, names: list[str]) -> set[str]:
        ignored = set()
        current = Path(directory).resolve()
        for name in names:
            candidate = current / name
            if name in EXCLUDED_DIRS or name in EXCLUDED_FILES or candidate.suffix in EXCLUDED_SUFFIXES:
                ignored.add(name)
            elif candidate.resolve() == out_dir.resolve():
                ignored.add(name)
        return ignored

    out_dir.mkdir(parents=True, exist_ok=True)
    for child in root.iterdir():
        if child.name in EXCLUDED_DIRS or child.name in EXCLUDED_FILES:
            continue
        if child.resolve() == out_dir.resolve():
            continue
        target = out_dir / child.name
        if child.is_dir():
            shutil.copytree(child, target, ignore=_ignore, dirs_exist_ok=True)
        elif child.suffix not in EXCLUDED_SUFFIXES:
            shutil.copy2(child, target)

    assets_src = root / "site" / "assets"
    if assets_src.is_dir():
        shutil.copytree(assets_src, out_dir / "assets", dirs_exist_ok=True)


def build(root: Path, out_dir: Path, quiet: bool = False) -> dict:
    root = root.resolve()
    out_dir = out_dir.resolve()
    if out_dir == root or out_dir in root.parents:
        raise SystemExit("La cartella di output non può essere il repository o un suo antenato.")
    if root not in out_dir.parents and out_dir != root:
        # Output outside the repo is allowed, but protect common dangerous targets.
        if out_dir == Path(out_dir.anchor) or out_dir == Path.home().resolve():
            raise SystemExit("Cartella di output non sicura.")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    copy_static(root, out_dir)
    ctx = build_context(root)
    for page in ctx.pages:
        if page.kind == "doc":
            render_markdown_page(page, ctx)
        elif page.kind == "gallery":
            render_gallery_page(page, ctx)
        elif page.kind == "listing":
            render_listing_page(page, ctx)

    for page in ctx.pages:
        html_text = render_shell(page, ctx)
        target = out_dir / page.out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html_text, encoding="utf-8", newline="\n")

    # Search index: documents + gallery, root-relative URLs.
    entries = []
    for page in sorted(ctx.pages, key=lambda p: (GROUP_ORDER.index(p.group) if p.group in GROUP_ORDER else 99, p.order)):
        if page.kind not in ("doc", "gallery") or not page.show_in_nav:
            continue
        entries.append({
            "title": page.title,
            "url": page.out,
            "group": page.group,
            "text": page.plain_text,
            "headings": page.headings,
        })
    (out_dir / "search-index.json").write_text(
        json.dumps({"pages": entries}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
        newline="\n",
    )

    stats = {
        "pages": len(ctx.pages),
        "docs": sum(1 for p in ctx.pages if p.kind == "doc"),
        "listings": sum(1 for p in ctx.pages if p.kind == "listing"),
        "files": sum(1 for p in out_dir.rglob("*") if p.is_file()),
        "unresolved": ctx.unresolved,
        "size": sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file()),
    }
    if not quiet:
        print(f"Portale generato in {out_dir}")
        print(f"  pagine: {stats['pages']} (documenti {stats['docs']} + gallery 1 + indici {stats['listings']})")
        print(f"  file totali: {stats['files']} · {human_size(stats['size'])}")
        if ctx.unresolved:
            print(f"  ATTENZIONE: {len(ctx.unresolved)} link interni non risolti:")
            for src, raw in ctx.unresolved[:15]:
                print(f"    - {src}: {raw}")
        else:
            print("  link interni: tutti risolti")
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=REPO_ROOT / "dist",
                        help="Cartella di output del sito (default: dist)")
    parser.add_argument("--root", type=Path, default=REPO_ROOT,
                        help="Radice del repository (default: directory del progetto)")
    parser.add_argument("--quiet", action="store_true", help="Riduci l'output a console")
    parser.add_argument("--strict", action="store_true", help="Esci con errore se restano link interni non risolti")
    args = parser.parse_args()
    stats = build(args.root, args.output, quiet=args.quiet)
    if args.strict and stats["unresolved"]:
        print("Link interni non risolti in modalità strict.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
