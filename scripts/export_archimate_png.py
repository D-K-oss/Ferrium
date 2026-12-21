#!/usr/bin/env python3
"""Export the Ferrium ArchiMate target view to a presentation-ready PNG.

The renderer reuses the exact layout specification of
``scripts/generate_archimate.py`` (same coordinates, labels and palette) so the
native ArchiMate model, the SVG export and the PNG stay aligned. Requires
Pillow; no browser or Mermaid CLI is needed.

Usage:
    python scripts/export_archimate_png.py
    python scripts/export_archimate_png.py --scale 2 --output diagrams/archimate-model.png
    python scripts/export_archimate_png.py --check   # verifica pixel del PNG committato
"""
from __future__ import annotations

import argparse
import importlib.util
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = REPO_ROOT / "diagrams" / "archimate-model.png"


def _load_generator():
    """Import generate_archimate.py from the same directory (script or module)."""
    here = Path(__file__).resolve().parent / "generate_archimate.py"
    spec = importlib.util.spec_from_file_location("generate_archimate", here)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise ImportError(f"Cannot load {here}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = _load_generator()

# Font discovery ---------------------------------------------------------------
_FONT_CANDIDATES = {
    False: [
        "DejaVuSans.ttf",
        "segoeui.ttf",
        "LiberationSans-Regular.ttf",
        "Arial.ttf",
        "Helvetica.ttf",
    ],
    True: [
        "DejaVuSans-Bold.ttf",
        "segoeuib.ttf",
        "LiberationSans-Bold.ttf",
        "Arial Bold.ttf",
        "Arialbd.ttf",
    ],
}

# Font bundled with the repository: rendering must be identical on Windows, Linux and CI.
_BUNDLED_FONT_DIR = Path(__file__).resolve().parent / "fonts"
_FONT_DIRS = [_BUNDLED_FONT_DIR]
if os.environ.get("FERRIUM_FONT_DIR"):
    _FONT_DIRS.append(Path(os.environ["FERRIUM_FONT_DIR"]))
if os.environ.get("WINDIR"):
    _FONT_DIRS.append(Path(os.environ["WINDIR"]) / "Fonts")
_FONT_DIRS += [
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts/truetype/dejavu"),
    Path("/usr/share/fonts/truetype/liberation"),
    Path("/usr/share/fonts/truetype/liberation2"),
    Path("/usr/share/fonts"),
    Path("/Library/Fonts"),
    Path("/System/Library/Fonts/Supplemental"),
]


def _find_font(bold: bool) -> str | None:
    for directory in _FONT_DIRS:
        for name in _FONT_CANDIDATES[bold]:
            candidate = directory / name
            if candidate.is_file():
                return str(candidate)
    # Recursive fallback: any DejaVu/Liberation/Arial-like TTF in the directories.
    patterns = ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"] if bold else [
        "DejaVuSans.ttf", "LiberationSans-Regular.ttf"
    ]
    for directory in _FONT_DIRS:
        if not directory.is_dir():
            continue
        for pattern in patterns:
            for candidate in directory.rglob(pattern):
                return str(candidate)
    return None


_FONT_PATHS = {False: _find_font(False), True: _find_font(True)}
_FONT_CACHE: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}


def font(size: float, bold: bool = False, scale: float = 2.0):
    key = (max(1, round(size * scale)), bold)
    if key not in _FONT_CACHE:
        path = _FONT_PATHS[bold]
        if path:
            # BASIC layout avoids platform-dependent shaping (Raqm/HarfBuzz) differences.
            _FONT_CACHE[key] = ImageFont.truetype(path, key[0], layout_engine=ImageFont.Layout.BASIC)
        else:  # pragma: no cover - minimal fallback
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


class Canvas:
    """Thin wrapper that scales layout coordinates and handles RGBA overlays."""

    def __init__(self, width: int, height: int, scale: float):
        self.w, self.h, self.s = width, height, scale
        self.image = Image.new("RGBA", (round(width * scale), round(height * scale)), "#ffffff")
        self._overlay = None
        self._odraw = None

    def begin_overlay(self):
        self.flush_overlay()
        self._overlay = Image.new("RGBA", self.image.size, (0, 0, 0, 0))
        self._odraw = ImageDraw.Draw(self._overlay)

    def flush_overlay(self):
        if self._overlay is not None:
            self.image = Image.alpha_composite(self.image, self._overlay)
            self._overlay = None
            self._odraw = None

    @property
    def draw(self) -> ImageDraw.ImageDraw:
        if self._odraw is not None:
            return self._odraw
        return ImageDraw.Draw(self.image)

    def p(self, value: float) -> float:
        return value * self.s

    # Primitives -------------------------------------------------------------
    def rect(self, x, y, w, h, fill, radius=0.0, outline=None, width=1.0, layer="top"):
        target = self._odraw if (layer == "overlay" and self._odraw is not None) else self.draw
        box = [self.p(x), self.p(y), self.p(x + w), self.p(y + h)]
        r = self.p(radius)
        if r > 0:
            target.rounded_rectangle(box, radius=r, fill=fill, outline=outline,
                                     width=max(1, round(self.p(width))) if outline else 0)
        else:
            target.rectangle(box, fill=fill, outline=outline,
                             width=max(1, round(self.p(width))) if outline else 0)

    def line(self, x1, y1, x2, y2, fill, width=1.0):
        self.draw.line([self.p(x1), self.p(y1), self.p(x2), self.p(y2)],
                       fill=fill, width=max(1, round(self.p(width))))

    def text(self, x, y, value, size, fill, bold=False, anchor="ls"):
        self.draw.text((self.p(x), self.p(y)), value, font=font(size, bold, self.s),
                       fill=fill, anchor=anchor)

    def arrow(self, x1, y1, x2, y2, color, width=1.8, head=7.0):
        dx, dy = x2 - x1, y2 - y1
        length = max(math.hypot(dx, dy), 1e-6)
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        bx, by = x2 - ux * head, y2 - uy * head
        p1 = (bx + px * head * 0.55, by + py * head * 0.55)
        p2 = (bx - px * head * 0.55, by - py * head * 0.55)
        line_end_x, line_end_y = x2 - ux * (head - 1), y2 - uy * (head - 1)
        # Slightly rounded join for the shaft, then the triangle head (matches the SVG).
        self.draw.line([self.p(x1), self.p(y1), self.p(line_end_x), self.p(line_end_y)],
                       fill=color, width=max(1, round(self.p(width))))
        self.draw.polygon([(self.p(x2), self.p(y2)), (self.p(p1[0]), self.p(p1[1])),
                           (self.p(p2[0]), self.p(p2[1]))], fill=color)


def _mix(hex_color: str, alpha: float):
    """RGBA tuple for an overlay fill; alpha in 0..255."""
    c = hex_color.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), round(alpha))


def render_png(scale: float = 2.0) -> Image.Image:
    W, H = G.W, G.H
    cv = Canvas(W, H, scale)

    # Background
    cv.rect(0, 0, W, H, G.CANVAS_BG)

    # Header -----------------------------------------------------------------
    cv.text(30, 30, "Ferrium Composable Logistics Platform — Target Architecture 2028",
            21, G.INK, bold=True)
    cv.text(30, 49, "Da FREIGHT-ONE a piattaforma API-first, event-driven, data-driven e AI-governata · "
                    "scenario illustrativo Ferrium Logistics S.p.A.", 10.5, G.INK_SOFT)
    cv.text(1652, 29, "Azure EU · Italy North (primaria) — Sweden Central (DR)",
            10.5, G.INK, bold=True, anchor="rs")
    cv.text(1652, 48, "ArchiMate 3.2 · Fonte: diagrams/archimate-model.archimate · 20 capability · "
                      "8 servizi di dominio", 9.2, G.INK_SOFT, anchor="rs")

    # Bands ------------------------------------------------------------------
    label_cx = G.BAND_X + G.LABEL_W / 2
    for band in G.BANDS:
        y, h = band["y"], band["h"]
        cv.rect(G.BAND_X, y, G.BAND_W, h, band["bg"], radius=12,
                outline=band["border"], width=1.4)
        cv.rect(G.BAND_X, y, G.LABEL_W, h, band["color"], radius=12)
        cv.rect(G.BAND_X + G.LABEL_W - 14, y, 14, h, band["color"])
        # Re-draw the band border on top of the label so the rounded outline stays crisp.
        cv.draw.rounded_rectangle(
            [cv.p(G.BAND_X), cv.p(y), cv.p(G.BAND_X + G.BAND_W), cv.p(y + h)],
            radius=cv.p(12), outline=band["border"], width=max(1, round(cv.p(1.4))),
        )
        lines = band["label"]
        size = 11.6 if max(len(line) for line in lines) <= 13 else 10.2
        line_h = 15
        start_y = y + h / 2 - (len(lines) - 1) * line_h / 2 + size * 0.34
        for i, line in enumerate(lines):
            cv.text(label_cx, round(start_y + i * line_h, 1), line, size, "#ffffff",
                    bold=True, anchor="ms")

    # Flow arrows in the gaps between band labels
    for a, b in zip(G.BANDS, G.BANDS[1:]):
        cv.arrow(G.BAND_X + G.LABEL_W / 2, a["y"] + a["h"] + 2,
                 G.BAND_X + G.LABEL_W / 2, b["y"] - 2, "#64748b", 1.8, 6)

    # Section captions -------------------------------------------------------
    cv.text(G.CONTENT_X, 405, "EXPERIENCE CHANNELS", 8.8, "#1e40af", bold=True)
    cv.text(G.CONTENT_X, 484, "DOMAIN SERVICES S1–S8 · BOUNDED CONTEXT, UNICO OWNER DEL DATO, TIER 0/1",
            8.8, "#1e40af", bold=True)
    cv.text(G.CONTENT_X, 636, "SHARED PLATFORM · API-FIRST, EVENTI, DATI E AI GOVERNATI",
            8.8, "#3730a3", bold=True)

    node_by_id = {n["id"]: n for n in G.NODES}

    # Connectors platform -> technology
    for platform_id, tech_id, _color in G.PLATFORM_TECH_LINKS:
        p = node_by_id[platform_id]
        t = node_by_id[tech_id]
        cx = p["x"] + p["w"] / 2
        cv.arrow(round(cx, 1), p["y"] + p["h"], round(cx, 1), t["y"] - 1, "#64748b", 1.8, 7)

    # Wave arrows
    for i in range(3):
        left = node_by_id[G.WAVE_NODE_IDS[i]]
        right = node_by_id[G.WAVE_NODE_IDS[i + 1]]
        cy = left["y"] + left["h"] / 2
        cv.arrow(left["x"] + left["w"] + 1, cy, right["x"] - 1, cy, "#b45309", 2.0, 7)

    # Implementation footer ---------------------------------------------------
    cv.line(G.CONTENT_X, 1176, 1632, 1176, "#fcd34d", 1.2)
    cv.text(G.CONTENT_X, 1198,
            "Exit criteria: decommissioning verificato · run-rate misurato da FinOps · "
            "SLO Tier 0 rispettati · riconciliazione billing <0,1% · nessun dual-write",
            8.9, "#78350f", bold=True)

    # Shadows (single overlay composite)
    cv.begin_overlay()
    for n in G.NODES:
        cv.rect(n["x"] + 2, n["y"] + 3, n["w"], n["h"], (15, 23, 42, 18), radius=9, layer="overlay")
    cv.flush_overlay()

    # Nodes ------------------------------------------------------------------
    for n in G.NODES:
        x, y, w, h, kind = n["x"], n["y"], n["w"], n["h"], n["kind"]
        st = G.KIND_STYLE[kind]
        cv.rect(x, y, w, h, st["fill"], radius=9, outline=st["border"], width=1.3)
        cv.rect(x + 1, y + 9, 4, h - 18, st["accent"], radius=2)

        padding = 12
        if n.get("tag"):
            tag = n["tag"]
            tw = G.pill_width(tag, 8.2, 10)
            cv.rect(x + padding, y + 11, tw, 16, st["accent"], radius=8)
            cv.text(round(x + padding + tw / 2, 1), y + 22.2, tag, 8.2, "#ffffff",
                    bold=True, anchor="ms")
        if n.get("badge"):
            badge = n["badge"]
            bw = 30
            bx = x + w - padding - bw
            badge_color = "#b91c1c" if n.get("badge_tier") == 0 else "#334155"
            cv.rect(bx, y + 11, bw, 16, badge_color, radius=8)
            cv.text(round(bx + bw / 2, 1), y + 22.2, badge, 8.2, "#ffffff",
                    bold=True, anchor="ms")

        title_size = n.get("title_size", 11.4)
        sub_size = n.get("sub_size", 9.1)
        title_lines = n.get("title_lines", [n["title"]])
        sub_lines = n.get("sub_lines", [])

        if kind == "capability":
            title_y, title_lh = y + 44, 14
        elif kind in ("wave", "plateau"):
            title_y, title_lh = y + 45, 14.5
        elif kind == "technology":
            title_y, title_lh = y + 25, 15
        elif kind == "platform":
            title_y, title_lh = y + 24, 14.5
        elif kind in ("outcome", "motivation"):
            title_y, title_lh = y + 24, 15
        else:
            title_y, title_lh = y + 22, 14

        for i, line in enumerate(title_lines):
            cv.text(x + padding, round(title_y + i * title_lh, 1), line, title_size,
                    G.INK, bold=True)

        if sub_lines:
            if kind in ("wave", "plateau"):
                sub_y, sub_lh = title_y + len(title_lines) * title_lh + 6, 15.6
            elif kind == "technology":
                sub_y, sub_lh = title_y + len(title_lines) * title_lh + 7, 16.4
            elif kind == "platform":
                sub_y, sub_lh = title_y + len(title_lines) * title_lh + 3, 15.5
            elif kind in ("outcome", "motivation"):
                sub_y, sub_lh = title_y + len(title_lines) * title_lh + 3, 14.5
            else:
                sub_y, sub_lh = title_y + len(title_lines) * title_lh + 4, 14.5
            for i, line in enumerate(sub_lines):
                cv.text(x + padding, round(sub_y + i * sub_lh, 1), line, sub_size, G.INK_SOFT)

    return cv.image.convert("RGB")


def check_png(image: Image.Image, target: Path) -> int:
    """Compare the regenerated image with the committed PNG (pixel-exact)."""
    if not target.is_file():
        print(f"ERRORE: PNG mancante: {target}", file=sys.stderr)
        return 1
    with Image.open(target) as existing:
        existing_rgb = existing.convert("RGB")
    if existing_rgb.size != image.size:
        print(
            f"ERRORE: dimensioni {existing_rgb.width}×{existing_rgb.height} diverse da quelle attese "
            f"{image.width}×{image.height} ({target})",
            file=sys.stderr,
        )
        return 1
    if existing_rgb.tobytes() == image.tobytes():
        print(f"OK: {target} coerente con il modello ({image.width}×{image.height}, pixel identici)")
        return 0
    from PIL import ImageChops

    diff = ImageChops.difference(existing_rgb, image)
    r, g, b = diff.split()
    maxdiff = ImageChops.lighter(ImageChops.lighter(r, g), b)
    hist = maxdiff.histogram()
    total = image.width * image.height
    differing = sum(hist[1:])
    severe = sum(hist[33:])
    print(
        f"ERRORE: {target} non coerente con il modello: {differing}/{total} pixel diversi "
        f"({differing / total:.4%}), {severe} con differenza >32, bbox {maxdiff.getbbox()}",
        file=sys.stderr,
    )
    print("Rigenera con: python scripts/export_archimate_png.py", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="PNG output path (default: diagrams/archimate-model.png)")
    parser.add_argument("--scale", type=float, default=2.0,
                        help="Pixel scale factor (default: 2 → 3360×2520)")
    parser.add_argument("--width", type=int, default=None,
                        help="Optional max output width in pixels (overrides --scale)")
    parser.add_argument("--check", action="store_true",
                        help="Non scrive il PNG: verifica che quello esistente coincida pixel per pixel")
    args = parser.parse_args()

    scale = args.scale
    if args.width:
        if args.width <= 0:
            parser.error("--width must be positive")
        scale = args.width / G.W
    if scale <= 0:
        parser.error("--scale must be positive")

    image = render_png(scale=scale)
    if args.check:
        return check_png(image, args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.output, format="PNG", optimize=True)
    kb = args.output.stat().st_size / 1024
    print(f"Wrote {args.output} ({image.width}×{image.height}, {kb:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
