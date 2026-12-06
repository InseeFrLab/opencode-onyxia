"""Dessine le schéma « harnais » : le LLM au centre, les briques du harnais en étoile.

Chaque brique est un <g class="fragment"> : Reveal.js les fait apparaître au clic, une à une.
Le SVG est inséré tel quel dans la diapositive (inline, pas en <img>) via _harnais.qmd.

Usage : python3 scripts/make_harness.py
"""
import math
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "_harnais.qmd"

W, H = 1100, 530
CX, CY, RX, RY = 550, 250, 400, 170
SANS = "DejaVu Sans, Helvetica, Arial, sans-serif"
MONO = "DejaVu Sans Mono, Menlo, Consolas, monospace"
BLUE, INK, PALE, LINE = "#3559FC", "#22252F", "#E3E9FF", "#9AA6BE"
BW, BH = 260, 110  # taille d'une brique satellite


def text(x, y, s, fill, size, weight="normal", family=SANS, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'font-family="{family}" text-anchor="{anchor}">{escape(s)}</text>')


def brick(w, h, fill, stroke):
    """Brique façon Lego centrée sur (0, 0) : rectangle arrondi + deux tenons."""
    studs = "".join(
        f'<rect x="{sx - 18}" y="{-h / 2 - 12}" width="36" height="14" rx="5" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="3"/>' for sx in (-w / 4, w / 4)
    )
    return (studs + f'<rect x="{-w / 2}" y="{-h / 2}" width="{w}" height="{h}" rx="12" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="3"/>')


# Icônes : dessinées dans une boîte d'environ 56 px centrée sur (0, 0).
def icon_prompt():
    lines = "".join(f'<line x1="-9" y1="{y}" x2="9" y2="{y}" stroke="{BLUE}" stroke-width="3"/>'
                    for y in (-9, 0, 9))
    return (f'<rect x="-17" y="-23" width="34" height="46" rx="4" fill="#fff" stroke="{BLUE}" stroke-width="3"/>'
            + lines)


def icon_tools():
    return (f'<rect x="-26" y="-19" width="52" height="38" rx="6" fill="{INK}"/>'
            f'<text x="0" y="8" fill="#fff" font-size="22" font-weight="bold" font-family="{MONO}" '
            f'text-anchor="middle">&gt;_</text>')


def icon_skills():
    left = "M0 -13 C-8 -20 -20 -20 -27 -16 V16 C-20 12 -8 12 0 19 Z"
    right = "M0 -13 C8 -20 20 -20 27 -16 V16 C20 12 8 12 0 19 Z"
    return "".join(f'<path d="{p}" fill="#fff" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round"/>'
                   for p in (left, right))


def icon_mcp():
    return (f'<rect x="-10" y="-24" width="6" height="16" rx="2" fill="{BLUE}"/>'
            f'<rect x="4" y="-24" width="6" height="16" rx="2" fill="{BLUE}"/>'
            f'<rect x="-16" y="-9" width="32" height="22" rx="7" fill="{BLUE}"/>'
            f'<path d="M0 13 V20 C0 26 12 24 12 28" fill="none" stroke="{BLUE}" stroke-width="4" '
            f'stroke-linecap="round"/>')


def icon_guard():
    shield = "M0 -25 L22 -16 V2 C22 15 10 23 0 27 C-10 23 -22 15 -22 2 V-16 Z"
    return (f'<path d="{shield}" fill="#fff" stroke="{BLUE}" stroke-width="3" stroke-linejoin="round"/>'
            f'<polyline points="-10,2 -3,10 11,-8" fill="none" stroke="{BLUE}" stroke-width="4" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def icon_agents():
    def person(x, y, k):
        return (f'<g transform="translate({x} {y}) scale({k})"><circle cx="0" cy="-12" r="7" fill="{BLUE}"/>'
                f'<path d="M-11 12 C-11 -2 11 -2 11 12 Z" fill="{BLUE}"/></g>')
    return person(-20, 4, 0.8) + person(20, 4, 0.8) + person(0, 4, 1.1)


def icon_chip():
    pins = "".join(
        f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
        for k in (-9, 0, 9)
        for a, b, c, d in ((k, -22, k, -16), (k, 16, k, 22), (-22, k, -16, k), (16, k, 22, k))
    )
    return (f'<rect x="-16" y="-16" width="32" height="32" rx="5" fill="none" stroke="#fff" stroke-width="3"/>'
            f'<rect x="-7" y="-7" width="14" height="14" rx="2" fill="#fff"/>' + pins)


SATELLITES = [  # (étiquette, légende, icône) dans l'ordre d'apparition, dans le sens horaire depuis le haut
    ("Prompt", "AGENTS.md", icon_prompt),
    ("Outils", "bash, fichiers", icon_tools),
    ("Skills", "21 savoirs", icon_skills),
    ("MCP", "systèmes externes", icon_mcp),
    ("Garde-fous", "permissions", icon_guard),
    ("Sous-agents", "7 rôles", icon_agents),
]


def build():
    out = [f'<svg class="harness-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
           f'style="width:100%;max-height:540px" role="img" '
           f'aria-label="Le LLM au centre, entouré des composants du harnais">']
    # anneau « harnais » : derrière les briques, mais affiché en dernier (index de fragment explicite)
    out.append(
        f'<g class="fragment" data-fragment-index="7">'
        f'<ellipse cx="{CX}" cy="{CY}" rx="{RX}" ry="{RY}" fill="none" stroke="{BLUE}" stroke-width="4" '
        f'stroke-dasharray="4 12" stroke-linecap="round"/>'
        f'<text x="{CX}" y="{CY + 100}" fill="none" stroke="#fff" stroke-width="7" font-size="22" '
        f'font-weight="bold" font-family="{SANS}" text-anchor="middle">le harnais</text>'
        f'<text x="{CX}" y="{CY + 100}" fill="{BLUE}" font-size="22" font-weight="bold" '
        f'font-family="{SANS}" text-anchor="middle">le harnais</text>'
        f'<text x="{CX}" y="{H - 16}" fill="{BLUE}" font-size="28" font-weight="bold" font-family="{SANS}" text-anchor="middle">'
        f'modèle + harnais = agent</text></g>'
    )
    for i, (label, caption, icon) in enumerate(SATELLITES):
        a = math.radians(-90 + 60 * i)
        x, y = CX + RX * math.cos(a), CY + RY * math.sin(a)
        out.append(
            f'<g class="fragment" data-fragment-index="{i + 1}">'
            f'<line x1="{CX}" y1="{CY}" x2="{x:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-width="4"/>'
            f'<g transform="translate({x:.1f} {y:.1f})">' + brick(BW, BH, PALE, BLUE)
            + f'<g transform="translate({-BW / 2 + 52} 0)">{icon()}</g>'
            + text(-BW / 2 + 98, -2, label, INK, 22, "bold")
            + text(-BW / 2 + 98, 26, caption, "#5b6070", 16)
            + "</g></g>"
        )
    # LLM au centre : visible dès le départ, dessiné par-dessus les connecteurs
    out.append(
        f'<g transform="translate({CX} {CY})">' + brick(280, 140, INK, INK)
        + f'<g transform="translate(-92 -14)">{icon_chip()}</g>'
        + text(-52, 2, "LLM", "#fff", 44, "bold")
        + text(0, 42, "prédit la suite du texte", "#cfd2dc", 17, anchor="middle")
        + "</g>"
    )
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    OUT.write_text("```{=html}\n" + build() + "\n```\n", encoding="utf-8")
    print("écrit", OUT)
