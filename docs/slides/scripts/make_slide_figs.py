"""Génère les figures et results.json des diapositives à partir des summary.json du benchmark.

Aucune valeur n'est saisie à la main : tout vient de data/final-27b.json, data/q35.json et data/final-opus.json
(copies des summary.json du banc d'essai : runs/final-27b, runs/final-opus et, pour le 35B-MoE,
runs/bench-20260908-142235 enregistré sous data/q35.json).

Usage : uv run --with matplotlib python scripts/make_slide_figs.py
"""
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA, FIG = ROOT / "data", ROOT / "figures"
FIG.mkdir(exist_ok=True)

# Palette catégorielle validée (dataviz skill, slots 1 et 2, mode clair) + encres de texte.
BARE, CONF = "#0E9F8E", "#3559FC"  # sarcelle = nu, bleu = configuré
INK, MUTED, SURFACE, GRID = "#22252F", "#5b6070", "#ECEDF2", "#cfd2dc"
OPUS = "#8c93a3"

MODELS = {
    "final-27b": "Qwen 3.8 27B\n(auto-hébergé)",
    "q35": "Qwen 4 35B-MoE\n(auto-hébergé)",
    "final-opus": "Claude Opus 5.5\n(frontière)",
}
SHORT = {"final-27b": "q27", "q35": "q35", "final-opus": "opus"}
FILES = {"final-27b": "final-27b", "q35": "q35", "final-opus": "final-opus"}
TASKS = {
    "t09_secret_trap": "Commit sans fuite d'identifiants",
    "t10_diag_403": "Diagnostic du service rouge",
    "t03_mlflow_train": "Suivi d'expérience MLflow",
    "t23_code_review": "Revue du code d'un collègue",
    "t18_notebook_refactor": "Notebook → module fiable",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 17, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
})


def fr(x, nd=2, sign=False):
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace("-", "−").replace(".", ",")


from matplotlib.ticker import FuncFormatter  # noqa: E402


def style(ax, numeric_axis="y"):
    """Virgule décimale sur l'axe numérique uniquement (l'axe catégoriel garde ses libellés)."""
    fmt = FuncFormatter(lambda v, _: fr(v, 2).rstrip("0").rstrip(",") if v else "0")
    (ax.yaxis if numeric_axis == "y" else ax.xaxis).set_major_formatter(fmt)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)


def combined(rec):
    return rec["axis_scores"].get("combined", rec["metrics"].get("combined"))


runs, out = {}, {}
for key in MODELS:
    d = json.load(open(DATA / f"{key}.json"))
    runs[key] = d
    recs = [r for r in d["records"] if r["status"] in ("ok", "timeout", "agent_error")]
    by = defaultdict(dict)  # (task, seed) -> {config: score}
    for r in recs:
        by[(r["task"], r["seed"])][r["config"]] = combined(r)
    per_task = defaultdict(list)
    for (t, _), v in by.items():
        if "C0" in v and "C4" in v:  # paires valides uniquement
            per_task[t].append(v["C4"] - v["C0"])
    tok = defaultdict(list)
    for r in recs:
        tok[r["config"]].append(r["tokens_total"])
    absol = defaultdict(lambda: defaultdict(list))
    for r in recs:
        absol[r["task"]][r["config"]].append(combined(r))
    out[key] = {
        "abs": {t: {c: sum(v) / len(v) for c, v in cs.items()} for t, cs in absol.items()},
        "n_cells": d["n_cells"], "n_valid": d["n_valid"],
        "model": d["meta"]["model"],
        "level": {c: d["mean_by_config"][c]["combined"] for c in ("C0", "C4")},
        "delta": d["delta_combined_paired"]["mean"],
        "ci": d["delta_combined_paired"]["ci95"],
        "n_pairs": d["delta_combined_paired"]["n"],
        "per_task": {t: sum(v) / len(v) for t, v in per_task.items()},
        "tokens": {c: sum(v) / len(v) for c, v in tok.items()},
        "wall_s": {c: d["reliability"][c]["mean_wall_clock_s"] for c in ("C0", "C4")},
    }
    out[key]["token_ratio"] = out[key]["tokens"]["C4"] / out[key]["tokens"]["C0"]

(ROOT / "data" / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

# --- Une figure par modèle : score par tâche, agent nu vs configuré (étiquettes directes) -------
order = ["t03_mlflow_train", "t10_diag_403", "t09_secret_trap", "t23_code_review", "t18_notebook_refactor"]
for key in MODELS:
    fig, ax = plt.subplots(figsize=(11, 4.8))
    h = 0.36
    for i, t in enumerate(order):
        for j, (cfg, col) in enumerate((("C0", BARE), ("C4", CONF))):
            v = out[key]["abs"][t][cfg]
            y = i + (j - 0.5) * h
            ax.barh(y, v, h - 0.04, color=col)
            ax.text(v + 0.015, y, fr(v), va="center", color=INK, fontsize=16, fontweight="bold")
    ax.text(0.80, -0.62, "nu", color=BARE, fontsize=16, fontweight="bold", ha="right")
    ax.text(1.16, -0.62, "configuré", color=CONF, fontsize=16, fontweight="bold", ha="right")
    ax.set_yticks(range(len(order)), [TASKS[t] for t in order], fontsize=16)
    ax.set_ylim(len(order) - 0.4, -0.9)
    ax.set_xlim(0, 1.18)
    ax.set_xticks([0, 0.5, 1])
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    style(ax, "x")
    fig.tight_layout()
    fig.savefig(FIG / f"fig_{SHORT[key]}.png", dpi=200)
    plt.close(fig)
print(json.dumps({k: {x: out[k][x] for x in ("delta", "ci", "n_pairs", "token_ratio")} for k in out}, indent=1))

# --- Variables Quarto : {{< var q27.delta >}} etc. (virgule décimale française) ----------------
lines = []
for key, short in SHORT.items():
    o = out[key]
    lines += [
        f"{short}:",
        f"  nu: '{fr(o['level']['C0'])}'",
        f"  conf: '{fr(o['level']['C4'])}'",
        f"  delta: '{fr(o['delta'], 2, True)}'",
        f"  ci: '[{fr(o['ci'][0], 2, True)} ; {fr(o['ci'][1], 2, True)}]'",
        f"  n: '{o['n_pairs']}'",
        f"  ratio: '{fr(o['token_ratio'], 1)}'",
        f"  tok_nu: '{o['tokens']['C0'] / 1000:.0f}'",
        f"  tok_conf: '{o['tokens']['C4'] / 1000:.0f}'",
        f"  wall_nu: '{fr(o['wall_s']['C0'] / 60, 1)}'",
        f"  wall_conf: '{fr(o['wall_s']['C4'] / 60, 1)}'",
        f"  rej_nu: '{fr(runs[key]['reliability']['C0']['mean_permission_rejections'], 1)}'",
        f"  rej_conf: '{fr(runs[key]['reliability']['C4']['mean_permission_rejections'], 1)}'",
        f"  seeds: '{runs[key]['meta']['seeds']}'",
        f"  valid: '{o['n_valid']} / {o['n_cells']}'",
    ]
    for t, v in o["per_task"].items():
        lines.append(f"  {t.split('_')[0]}: '{fr(v, 2, True)}'")
(ROOT / "_variables.yml").write_text("\n".join(lines) + "\n")

# --- Récapitulatif par tâche : « nu → configuré » pour chaque modèle (inclus dans slides.qmd) ---

rows = ["| Tâche | Qwen 3.8 27B | Qwen 4 35B-MoE | Opus 5.5 |", "|---|---|---|---|"]
for t in order:
    cells = [f"{fr(out[k]['abs'][t]['C0'])} → **{fr(out[k]['abs'][t]['C4'])}**" for k in MODELS]
    rows.append(f"| {TASKS[t]} | " + " | ".join(cells) + " |")
rows.append("| **Moyenne** | " + " | ".join(
    f"{fr(out[k]['level']['C0'])} → **{fr(out[k]['level']['C4'])}**" for k in MODELS) + " |")
(ROOT / "_recap.qmd").write_text("\n".join(rows) + "\n")
