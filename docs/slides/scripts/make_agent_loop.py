"""Dessine la boucle d'un agent : OpenCode au centre, entre l'utilisateur, le LLM et les outils.

Exemple : « Mon service est rouge, pourquoi ? » (jeton S3 expiré), en 3 requêtes et 2 appels d'outils.
À gauche : les acteurs, avec OpenCode (l'agent) qui orchestre tout et dit ce qu'il fait à chaque étape ;
à droite : le contexte envoyé au LLM, qui grossit.
Chaque étape est un fragment Reveal.js (même data-fragment-index = même clic).
Les flèches et les légendes utilisent fade-in-then-out : une seule est visible à la fois.

Usage : python3 scripts/make_agent_loop.py   (écrit _boucle.qmd)
"""
import math
from pathlib import Path

from make_harness import BLUE, INK, LINE, PALE, SANS, MONO, brick, icon_chip, icon_skills, icon_tools, text

OUT = Path(__file__).resolve().parent.parent / "_boucle.qmd"

W, H = 1160, 520
MUTED, WASH = "#5b6070", "#F7F8FB"

# Géométrie (à gauche) : OpenCode au milieu, le LLM au-dessus, l'utilisateur et les outils en dessous
LLM = (260, 70)                  # centre de la brique LLM
OC = (10, 195, 500, 130)         # OpenCode : x, y, w, h
USER = (10, 410, 170, 90)
TOOL = (320, 410, 190, 90)
PX, PW = 570, 580                # panneau du contexte (à droite)
ROW0, PITCH = 62, 46

# Flèches (x1, y1, x2, y2)
REQ = (200, 193, 200, 126)       # OpenCode -> LLM
RESP = (320, 126, 320, 193)      # LLM -> OpenCode
EXEC = (385, 327, 385, 408)      # OpenCode -> outils
RES = (465, 408, 465, 327)       # outils -> OpenCode
ASK = (50, 408, 50, 327)         # utilisateur -> OpenCode
ANS = (130, 327, 130, 408)       # OpenCode -> utilisateur


def arrow(x1, y1, x2, y2, color, width):
    """Flèche en ligne + pointe triangulaire (pas de <marker> : rendu identique partout)."""
    a = math.atan2(y2 - y1, x2 - x1)
    hl, hw = 16, 9
    bx, by = x2 - hl * math.cos(a), y2 - hl * math.sin(a)
    px, py = -math.sin(a) * hw, math.cos(a) * hw
    return (f'<line x1="{x1}" y1="{y1}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round"/>'
            f'<polygon points="{x2},{y2} {bx + px:.1f},{by + py:.1f} {bx - px:.1f},{by - py:.1f}" fill="{color}"/>')


def frag(idx, body, kind="fragment"):
    return f'<g class="{kind}" data-fragment-index="{idx}">{body}</g>'


def hl(arr, label, lx, ly, anchor="start"):
    """Flèche surlignée avec son libellé."""
    return arrow(*arr, BLUE, 6) + text(lx, ly, label, BLUE, 16, "bold", anchor=anchor)


# Ce que fait OpenCode à chaque étape (légende dans sa boîte), et flèches allumées
CAPTIONS = {
    1: "ajoute la question, envoie tout au LLM",
    2: "lit la réponse : le LLM demande un outil",
    3: "vérifie les permissions, exécute l'outil",
    4: "ajoute le résultat, renvoie tout au LLM",
    5: "lit la réponse : un nouvel outil à lancer",
    6: "exécute la commande, lit la sortie",
    7: "renvoie tout au LLM",
    8: "pas d'outil demandé : affiche la réponse, fin",
}


def step_arrows(idx):
    req = lambda n: hl(REQ, f"requête n°{n}", 188, 166, "end")  # noqa: E731
    resp = lambda label: hl(RESP, label, 332, 166)  # noqa: E731
    ex = hl(EXEC, "exécute", 373, 372, "end") + hl(RES, "résultat", 477, 372)
    body = {
        1: hl(ASK, "question", 62, 372) + req(1),
        2: resp("appel d'outil"),
        3: ex,
        4: req(2),
        5: resp("appel d'outil"),
        6: ex,
        7: req(3),
        8: resp("réponse finale") + hl(ANS, "réponse", 142, 372),
    }[idx]
    return frag(idx, body, "fragment fade-in-then-out")


def caption(idx):
    """Légende « ce que fait OpenCode » : blanc sur le bleu de sa boîte."""
    x, y, w, h = OC
    return frag(idx, text(x + w / 2, y + 100, CAPTIONS[idx], "#fff", 17, "bold", anchor="middle"),
                "fragment fade-in-then-out")


def row(i, chip, chip_fill, label, mono=False, extra=None, chip_ink="#fff"):
    """Une ligne du contexte (sans l'enveloppe fragment)."""
    y = ROW0 + PITCH * i
    out = [f'<rect x="{PX + 15}" y="{y + 4}" width="112" height="28" rx="14" fill="{chip_fill}"/>',
           text(PX + 71, y + 24, chip, chip_ink, 14, "bold", anchor="middle"),
           text(PX + 142, y + 25, label, INK, 15 if mono else 17, family=MONO if mono else SANS)]
    if extra:
        out.append(text(PX + 142, y + 25 + 22, extra, INK, 17))
    return "".join(out)


def request_box(idx, last_row, n):
    """Cadre en pointillés : ce qui est renvoyé au LLM lors de la requête n°n."""
    bottom = ROW0 + PITCH * last_row + 40
    body = (f'<rect x="{PX + 6}" y="{ROW0 - 6}" width="{PW - 12}" height="{bottom - ROW0 + 10}" rx="10" '
            f'fill="none" stroke="{BLUE}" stroke-width="3.5" stroke-dasharray="9 7"/>'
            + text(PX + PW - 12, bottom + 22, f"envoyé au LLM : requête n°{n}", BLUE, 16, "bold", anchor="end"))
    return frag(idx, body, "fragment fade-in-then-out")


def box(x, y, w, h, fill, stroke):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="3"/>'


def person():
    """Petit bonhomme (utilisateur), centré sur (0, 0)."""
    return (f'<circle cx="0" cy="-12" r="9" fill="{BLUE}"/>'
            f'<path d="M-15 16 C-15 -2 15 -2 15 16 Z" fill="{BLUE}"/>')


def build():
    o = [f'<svg class="loop-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
         f'style="width:100%;max-height:540px" role="img" aria-label="La boucle d\'un agent, orchestrée par OpenCode">']

    # Flèches grises de fond : toutes les communications passent par OpenCode
    for a in (REQ, RESP, EXEC, RES, ASK, ANS):
        o.append(arrow(*a, LINE, 4))

    # OpenCode : grande boîte pleine au centre
    ox, oy, ow, oh = OC
    o.append(box(ox, oy, ow, oh, BLUE, BLUE))
    o.append(text(ox + ow / 2, oy + 42, "OpenCode", "#fff", 32, "bold", anchor="middle"))
    o.append(text(ox + ow / 2, oy + 68, "l'agent : le harnais en marche", "#dbe3ff", 16, anchor="middle"))
    # légende de départ (disparaît au premier clic), puis une légende par étape
    o.append(frag(1, text(ox + ow / 2, oy + 100, "assemble prompt, AGENTS.md, outils, skills", "#fff", 17, "bold",
                          anchor="middle"), "fragment fade-out"))
    for i in range(1, 9):
        o.append(caption(i))

    # LLM : ne fait que répondre
    o.append(f'<g transform="translate({LLM[0]} {LLM[1]})">' + brick(220, 100, INK, INK)
             + f'<g transform="translate(-62 -10) scale(0.8)">{icon_chip()}</g>'
             + text(-28, 6, "LLM", "#fff", 38, "bold")
             + text(0, 36, "répond, n'exécute rien", "#cfd2dc", 15, anchor="middle") + "</g>")

    # Utilisateur
    ux, uy, uw, uh = USER
    o.append(box(ux, uy, uw, uh, PALE, BLUE))
    o.append(f'<g transform="translate({ux + 36} {uy + 45})">{person()}</g>')
    o.append(text(ux + 64, uy + 52, "Utilisateur", INK, 20, "bold"))

    # Outils et skills : lancés par OpenCode
    tx, ty, tw, th = TOOL
    o.append(box(tx, ty, tw, th, PALE, BLUE))
    o.append(text(tx + tw / 2, ty + 32, "Outils · skills", INK, 20, "bold", anchor="middle"))
    o.append(f'<g transform="translate({tx + 70} {ty + 56}) scale(0.5)">{icon_tools()}</g>')
    o.append(f'<g transform="translate({tx + 122} {ty + 56}) scale(0.5)">{icon_skills()}</g>')
    o.append(text(tx + tw / 2, ty + 84, "lancés par OpenCode", MUTED, 13, anchor="middle"))

    # Panneau du contexte (à droite) : le fond est statique
    o.append(f'<rect x="{PX}" y="6" width="{PW}" height="{H - 12}" rx="14" fill="{WASH}" stroke="{LINE}" stroke-width="2"/>')
    o.append(text(PX + 20, 40, "Contexte reçu par le LLM, renvoyé à chaque requête", MUTED, 16, "bold"))
    o.extend([
        row(0, "système", MUTED, "prompt système + AGENTS.md"),
        row(1, "outils", MUTED, "bash · read · skill(nom)"),
        row(2, "skills", MUTED, "21 noms + descriptions (contenu non chargé)"),
    ])

    # Les étapes (un index de fragment = un clic)
    o.append(frag(1, row(3, "utilisateur", BLUE, "« Mon service est rouge, pourquoi ? »")))
    o.append(request_box(1, 3, 1))
    o.append(frag(2, row(4, "LLM", INK, 'skill("onyxia-storage-s3")', mono=True)))
    o.append(frag(3, row(5, "résultat", PALE, "« 403 : suspecter d'abord le jeton (7 j) »", chip_ink=INK)))
    o.append(request_box(4, 5, 2))
    o.append(frag(5, row(6, "LLM", INK, "bash: aws s3 ls s3://$USERNAME/", mono=True)))
    o.append(frag(6, row(7, "résultat", PALE, "403 Forbidden : ExpiredToken", chip_ink=INK)))
    o.append(request_box(7, 7, 3))
    o.append(frag(8, row(8, "LLM", INK, "Le jeton S3 a expiré (7 jours).",
                         extra="Relance le service pour en obtenir un nouveau.")))
    for i in range(1, 9):
        o.append(step_arrows(i))

    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    OUT.write_text("```{=html}\n" + build() + "\n```\n", encoding="utf-8")
    print("écrit", OUT)
