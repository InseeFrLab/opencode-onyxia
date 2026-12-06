"""Dessine en SVG les trois maquettes de la première diapositive (complétion, chat, agent).

Ce ne sont pas de vraies captures d'écran : fenêtres stylisées, sans logo ni marque.

Usage : python3 scripts/make_mockups.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

FIG = Path(__file__).resolve().parent.parent / "figures"
FIG.mkdir(exist_ok=True)

W, H = 800, 720
MONO = "DejaVu Sans Mono, Menlo, Consolas, monospace"
SANS = "DejaVu Sans, Helvetica, Arial, sans-serif"
FS = 25  # taille du code
CW = 0.602 * FS  # largeur d'un caractère monospace

BLUE, INK, LIGHT, GREY = "#3559FC", "#22252F", "#ECEDF2", "#9AA6BE"
BG, BAR, GUTTER = "#1e1f26", "#2b2d37", "#5b6070"
KW, FN, STR, NUM, TXT, COM = "#c792ea", "#82aaff", "#c3e88d", "#f78c6c", "#d6d9e5", "#6b7089"
RED, GREEN = "#ff6b6b", "#5fd38d"


def rect(x, y, w, h, fill, r=0, stroke=None, sw=2):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{s}/>'


def text(x, y, s, fill, size=22, family=SANS, weight="normal", anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-family="{family}" '
            f'font-weight="{weight}" text-anchor="{anchor}" xml:space="preserve">{escape(s)}</text>')


def code(x, y, tokens, size=FS, weight="normal"):
    """tokens = [(texte, couleur), ...] dans un seul <text> ; y = ligne de base."""
    spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in tokens)
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-family="{MONO}" '
            f'font-weight="{weight}" xml:space="preserve">{spans}</text>')


def window(title, body, dark=True, tab=None):
    bar = BAR if dark else LIGHT
    out = [
        rect(1, 1, W - 2, H - 2, BG if dark else "white", 18, GREY),
        # barre de titre : arrondie en haut, droite en bas
        f'<path d="M1 57 V19 a18 18 0 0 1 18 -18 H{W - 19} a18 18 0 0 1 18 18 V57 Z" fill="{bar}"/>',
    ]
    for i, c in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        out.append(f'<circle cx="{30 + i * 30}" cy="28" r="8" fill="{c}"/>')
    out.append(text(W / 2, 35, title, "#c8cbd8" if dark else "#5b6070", 20, anchor="middle"))
    if tab:
        out += [rect(0, 57, 190, 44, BG), rect(0, 57, 190, 3, BLUE), text(20, 86, tab, TXT, 20)]
    out += body
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'role="img" aria-label="{escape(title)}">' + "".join(out) + "</svg>")


def header(y, h):
    """Bandeau de bloc : coins arrondis en haut, droit en bas."""
    return (f'<path d="M28 {y + h} V{y + 12} a12 12 0 0 1 12 -12 H{W - 40} a12 12 0 0 1 12 12 V{y + h} Z" '
            f'fill="{BAR}"/>')


# Même petite fonction dans les trois maquettes.
CODE = [
    [("import", KW), (" duckdb", TXT)],
    [],
    [("def", KW), (" charger_ventes", FN), ("(annee):", TXT)],
    [("    url = ", TXT), ('f"s3://bucket/ventes_{annee}.parquet"', STR)],
    [("    return", KW), (" duckdb.", TXT), ("sql", FN), ("(", TXT)],
]


def completion():
    b, y0, lh = [], 140, 40
    for i, toks in enumerate(CODE):
        y = y0 + i * lh
        b.append(text(58, y, str(i + 1), GUTTER, FS, MONO, anchor="end"))
        b.append(code(76, y, toks))
    n = len(CODE)
    y = y0 + n * lh
    typed = '        f"SELECT *'
    ghost = " FROM '{url}'\""
    b.append(text(58, y, str(n + 1), GUTTER, FS, MONO, anchor="end"))
    b.append(code(76, y, [("        f", TXT), ('"SELECT *', STR), (ghost, COM)]))
    b.append(rect(76 + CW * len(typed) + 2, y - 24, 3, 32, "#ffffff"))
    b.append(text(58, y + lh, str(n + 2), GUTTER, FS, MONO, anchor="end"))
    b.append(code(76, y + lh, [("    ).df()", COM)]))
    bx, by = 76 + CW * 8, y + lh + 40
    b += [
        rect(bx, by, 330, 52, BAR, 10, BLUE),
        rect(bx + 12, by + 10, 58, 32, BLUE, 6),
        text(bx + 41, by + 33, "Tab", "white", 20, anchor="middle"),
        text(bx + 84, by + 33, "accepter", TXT, 20),
        text(bx + 190, by + 33, "Échap : refuser", COM, 20),
        rect(1, H - 46, W - 2, 45, BLUE),
        text(22, H - 17, "Python   Ln 6, Col 19", "white", 20),
    ]
    return window("etl.py — éditeur", b, tab="etl.py")


def chat():
    b = []
    bw = 520
    b.append(rect(W - bw - 28, 80, bw, 106, BLUE, 16))
    b.append(text(W - bw - 8, 124, "Écris une fonction qui lit les", "white", 24))
    b.append(text(W - bw - 8, 158, "ventes en parquet sur S3.", "white", 24))
    b.append(text(28, 230, "Voici une version :", INK, 24))
    top, bot = 250, 478
    b += [
        rect(28, top, W - 56, bot - top, BG, 12),
        header(top, 44),
        text(48, top + 29, "python", "#c8cbd8", 20),
        rect(W - 230, top + 7, 186, 30, "none", 8, GREY),
        text(W - 137, top + 29, "Copier", "white", 20, anchor="middle"),
    ]
    for i, toks in enumerate(CODE):
        b.append(code(48, top + 76 + i * 32, toks))
    ax = W / 2
    b += [
        f'<line x1="{ax}" y1="{bot + 14}" x2="{ax}" y2="{bot + 72}" stroke="{BLUE}" stroke-width="7"/>',
        f'<polygon points="{ax - 18},{bot + 66} {ax + 18},{bot + 66} {ax},{bot + 94}" fill="{BLUE}"/>',
        text(ax + 34, bot + 58, "Ctrl+C", BLUE, 24, weight="bold"),
        text(ax + 34, bot + 88, "Ctrl+V", BLUE, 24, weight="bold"),
    ]
    ey = bot + 108
    b += [
        rect(28, ey, W - 56, H - 22 - ey, BG, 12),
        header(ey, 36),
        text(48, ey + 25, "etl.py", TXT, 20),
        code(48, ey + 70, CODE[2]),
    ]
    return window("Chat — assistant", b, dark=False)


def agent():
    b, y, step = [], 100, 34

    def line(tokens, dy=step):
        nonlocal y
        b.append(code(26, y, tokens))
        y += dy

    line([("› ", TXT), ("Ajoute les tests de charger_ventes", TXT)], step + 10)
    bullet = lambda: ("● ", BLUE)  # noqa: E731
    line([bullet(), ("read ", FN), ("etl.py", TXT)])
    line([bullet(), ("write ", FN), ("test_etl.py", TXT)])
    line([bullet(), ("bash ", FN), ("uv run pytest", TXT)])
    line([("  FAILED", RED), (" test_charger_ventes", TXT)])
    line([("  KeyError: ", RED), ("'annee'", NUM)], step + 10)
    b.append(text(26, y, "Je corrige le nom du paramètre…", "#c8cbd8", 24))
    y += step + 10
    line([bullet(), ("edit ", FN), ("etl.py", TXT)])
    line([bullet(), ("bash ", FN), ("uv run pytest", TXT)])
    line([("  12 passed", GREEN), (" in 0.9s", COM)], step + 10)
    line([bullet(), ("bash ", FN), ("ruff check .", TXT)])
    line([("  All checks passed!", GREEN)], step + 10)
    b.append(text(26, y, "Tests ajoutés, lint propre.", GREEN, 24, weight="bold"))
    b += [
        rect(20, H - 74, W - 40, 54, "none", 10, BLUE),
        text(40, H - 41, "Demander à l'agent…", COM, 20),
    ]
    return window("agent — terminal", b)


if __name__ == "__main__":
    for name, fn in (("completion", completion), ("chat", chat), ("agent", agent)):
        path = FIG / f"mock_{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print("écrit", path)
