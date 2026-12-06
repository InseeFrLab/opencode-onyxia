"""Dessine le harnais « en blocs indépendants » : technique, plateforme, métier, gouvernance.

Chaque bloc (avec sa flèche) est un fragment Reveal.js ; l'assemblage final apparaît en dernier.
Contour pointillé = bloc importé d'une source externe. Écrit _blocs.qmd.

Usage : python3 scripts/make_blocks.py
"""
from pathlib import Path

from make_agent_loop import arrow
from make_harness import BLUE, INK, LINE, PALE, SANS, icon_guard, icon_prompt, icon_skills, icon_tools, text

OUT = Path(__file__).resolve().parent.parent / "_blocs.qmd"
W, H = 1160, 520
MUTED = "#5b6070"
BX, BW, GAP, BY, BH = 12, 266, 24, 10, 290

BLOCS = [  # (titre, sous-titre, lignes, propriétaire, icône, importé ?)
    ("Technique", "bien utiliser les outils",
     ["uv · ruff · pytest", "duckdb · polars", "mlflow · git · Quarto"],
     "importé : skills existants", icon_tools, True),
    ("Plateforme", "le SSP Cloud en pratique",
     ["AGENTS.md", "S3 · Vault · MLflow", "Argo · jeton de 7 jours"],
     "équipe plateforme", icon_prompt, False),
    ("Métier", "ce que seul l'institut sait",
     ["nomenclatures, enquêtes", "secret statistique", "MCP vers les entrepôts"],
     "experts métier", icon_skills, False),
    ("Gouvernance", "build et run",
     ["permissions, garde-fous", "LLM auto-hébergé imposé", "versions figées", "évaluation continue (CI)"],
     "organisation", icon_guard, False),
]


def bloc(i, titre, sous, lignes, owner, icon, importe):
    x = BX + i * (BW + GAP)
    dash = ' stroke-dasharray="10 7"' if importe else ""
    out = [f'<rect x="{x}" y="{BY}" width="{BW}" height="{BH}" rx="14" fill="{PALE}" stroke="{BLUE}" '
           f'stroke-width="3.5"{dash}/>',
           f'<g transform="translate({x + 44} {BY + 50}) scale(0.85)">{icon()}</g>',
           text(x + 82, BY + 58, titre, INK, 23, "bold"),
           text(x + 18, BY + 92, sous, MUTED, 16)]
    for k, line in enumerate(lignes):
        out.append(text(x + 18, BY + 130 + 30 * k, "· " + line, INK, 17))
    py = BY + BH - 50
    out.append(f'<rect x="{x + 14}" y="{py}" width="{BW - 28}" height="34" rx="17" fill="{INK}"/>')
    out.append(text(x + BW / 2, py + 23, owner, "#fff", 15, "bold", anchor="middle"))
    cx = x + BW / 2
    out.append(arrow(cx, BY + BH + 4, cx, 345, BLUE, 5))
    return f'<g class="fragment" data-fragment-index="{i + 1}">' + "".join(out) + "</g>"


def build():
    o = [f'<svg class="blocs-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
         f'style="width:100%;max-height:540px" role="img" '
         f'aria-label="Le harnais assemblé à partir de quatre blocs indépendants">']
    for i, b in enumerate(BLOCS):
        o.append(bloc(i, *b))
    o.append('<g class="fragment" data-fragment-index="5">'
             f'<rect x="{BX}" y="350" width="{W - 2 * BX}" height="84" rx="14" fill="{BLUE}"/>'
             + text(W / 2, 392, "Harnais de l'institut", "#fff", 32, "bold", anchor="middle")
             + text(W / 2, 421, "assemblé, versionné, évalué à chaque changement", "#dbe3ff", 18, anchor="middle")
             + text(W / 2, H - 22, "modèle + harnais = agent", BLUE, 28, "bold", anchor="middle")
             + "</g>")
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    OUT.write_text("```{=html}\n" + build() + "\n```\n", encoding="utf-8")
    print("écrit", OUT)
