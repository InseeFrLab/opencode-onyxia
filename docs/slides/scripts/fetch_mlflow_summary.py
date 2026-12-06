"""Reconstruit un summary.json (même forme que ceux du banc d'essai) depuis un run parent MLflow.

    export MLFLOW_TRACKING_URI=... MLFLOW_TRACKING_USERNAME=... MLFLOW_TRACKING_PASSWORD=...
    python3 scripts/fetch_mlflow_summary.py <run_parent_id> data/q35.json

Lecture seule ; les identifiants ne viennent QUE de l'environnement.
"""
import base64
import json
import os
import sys
import urllib.request
from collections import defaultdict

uri = os.environ["MLFLOW_TRACKING_URI"].rstrip("/")
auth = base64.b64encode(
    f"{os.environ['MLFLOW_TRACKING_USERNAME']}:{os.environ['MLFLOW_TRACKING_PASSWORD']}".encode()).decode()


def call(path, body=None):
    req = urllib.request.Request(f"{uri}/api/2.0/mlflow/{path}", headers={
        "Authorization": f"Basic {auth}", "Content-Type": "application/json"},
        data=json.dumps(body).encode() if body is not None else None)
    return json.load(urllib.request.urlopen(req, timeout=60))


parent_id, out = sys.argv[1], sys.argv[2]
parent = call(f"runs/get?run_id={parent_id}")["run"]
pm = {m["key"]: m["value"] for m in parent["data"]["metrics"]}
pp = {p["key"]: p["value"] for p in parent["data"]["params"]}

cells, token = [], None
while True:  # le filtre sur le parent n'est pas pris en charge par ce serveur : on filtre ici
    body = {"experiment_ids": [parent["info"]["experiment_id"]], "max_results": 200,
            **({"page_token": token} if token else {})}
    page = call("runs/search", body)
    cells += [r for r in page.get("runs", [])
              if {t["key"]: t["value"] for t in r["data"]["tags"]}.get("mlflow.parentRunId") == parent_id]
    token = page.get("next_page_token")
    if not token:
        break

records = []
for r in cells:
    t = {x["key"]: x["value"] for x in r["data"]["tags"]}
    m = {x["key"]: x["value"] for x in r["data"]["metrics"]}
    p = {x["key"]: x["value"] for x in r["data"]["params"]}
    records.append({"task": t["bench.task"], "config": t["bench.config"], "seed": int(p["seed"]),
                    "status": t["bench.status"], "axis_scores": {"combined": m.get("score_combined")},
                    "metrics": m, "tokens_total": m.get("tokens_total", 0)})
valid = [r for r in records if r["status"] in ("ok", "timeout", "agent_error")]
by = defaultdict(dict)
for r in valid:
    by[(r["task"], r["seed"])][r["config"]] = r["axis_scores"]["combined"]
n_pairs = sum(1 for v in by.values() if "C0" in v and "C4" in v)


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


rel = {c: {"mean_wall_clock_s": mean([r["metrics"].get("wall_clock_s", 0) for r in valid if r["config"] == c]),
           "mean_permission_rejections": pm.get(f"mean_permission_rejections_{c}", 0.0)} for c in ("C0", "C4")}
json.dump({
    "meta": {"model": pp["model"], "seeds": int(pp["seeds"]), "run_name": pp["run_name"],
             "harness_commit": pp.get("harness_commit")},
    "mean_by_config": {c: {"combined": pm[f"combined_{c}"]} for c in ("C0", "C4")},
    "delta_combined_paired": {"mean": pm["delta_combined_paired"], "n": n_pairs,
                              "ci95": [pm["delta_combined_paired_ci_low"], pm["delta_combined_paired_ci_high"]]},
    "reliability": rel, "n_cells": len(records), "n_valid": len(valid), "records": records,
}, open(out, "w"), indent=1, ensure_ascii=False)
print(pp["model"], len(records), "cellules,", len(valid), "valides,", n_pairs, "paires")
