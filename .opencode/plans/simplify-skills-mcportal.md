# Simplify skills + enable MCPortal

## 📋 specification

### Acceptance list

1. `ls .opencode/skills | wc -l && ls .opencode/skills-optional | wc -l` → `14` then `5`
2. `python3 -I scripts/check_permissions.py` → `NNN/NNN cases match` (exit 0), and
   `grep -c mcportal scripts/check_permissions.py` ≥ 4
3. `python3 -I scripts/check_install.py` → all cases pass; full install = 14 skills,
   `--with-genai` = 19 skills
4. `opencode mcp list` (installed config) → `✓ mcportal connected`, no `datagouv` entry
5. `python3 -I scripts/vendor_mlflow_skills.py && git status --porcelain .opencode/skills-optional`
   → empty output
6. description word count over `.opencode/skills/*/SKILL.md` → max ≤ 35 words, sum ≤ 600
7. `grep -rn "21 skills\|21 \*skills\*\|21 savoirs\|onyxia-reproducibility\|duckdb-docs" README.md INSTALL.md AGENTS.md docs/slides/*.qmd`
   → no match

### Steps

1. Move the 5 MLflow GenAI skills (`mlflow-docs`, `mlflow-evaluation`,
   `mlflow-trace-instrumentation`, `mlflow-trace-retrieval`, `mlflow-trace-analysis`)
   to `.opencode/skills-optional/`; add `install.sh --with-genai`; update `MANIFEST`,
   `scripts/vendor_mlflow_skills.py` (`--dest` default), `scripts/check_install.py`
   (14 vs 19 skills, fix stale model assertions), `THIRD_PARTY.md`, README/INSTALL.
2. Merge `duckdb-docs` into `eda-duckdb` → single `duckdb` skill (move
   `scripts/search_docs.py`, fold the 3-tier lookup into `SKILL.md`); delete
   `onyxia-reproducibility` (Dockerfile snippet → `argo-mlops/references/`,
   anti-patterns → `prompts/reviewer.md`); fix all cross-references.
3. Enable MCPortal in `opencode.jsonc` (`mcp.servers.mcportal`), drop the standalone
   `datagouv` entry, add `mcportal_*` / `opencode_read_mcp_resource` allow rules and
   deny them for `reviewer` and `dataviz-vision`; add ≥ 4 cases to
   `scripts/check_permissions.py`; update skill cases (`eda-duckdb` → `duckdb`).
4. Reword `insee-public-data` (MCPortal-first routing, July 2026 snapshot caveat) and
   `geodata` (IGN geodata MCP server); trim `AGENTS.md` duplicated blocks; shorten
   `/check-secrets` to a pointer to `onyxia-security-audit`.
5. Cap every skill description at ≤ 35 words (sum ≤ 600).
6. Update README/INSTALL MCP section, slides counts (`slides.qmd`,
   `make_harness.py`, `make_agent_loop.py` + regenerate `_harnais.qmd` / `_boucle.qmd`).

### Risks

- `build_dist.sh` fails if a MANIFEST path is not tracked by Git → commit
  `.opencode/skills-optional` before the tarball check.
- `check_install.py` case 6 compares tarball install vs repo install trees → MANIFEST
  and `install.sh` must stay consistent.
- `check_install.py` case 8 loads the bare config in a real opencode service → the
  `mcportal` entry must be valid JSON and not break startup.

## evidence
- [x] 1. `ls .opencode/skills | wc -l && ls .opencode/skills-optional | wc -l` → 14 then 5
      cmd:  ls .opencode/skills | wc -l && ls .opencode/skills-optional | wc -l
      out:  14 / 5
- [x] 3. `python3 -I scripts/check_install.py` → 39/39 checks pass (14 default, 19 with --with-genai)
      cmd:  python3 -I scripts/check_install.py
      out:  39/39 checks pass
- [x] 4. `opencode mcp list` → `✓ mcportal connected`, no datagouv
      cmd:  opencode mcp list
      out:  ○ excalidraw disabled / ✓ mcportal connected
- [x] 2. `python3 -I scripts/check_permissions.py` → 271/271 cases match, grep -c mcportal = 5
      cmd:  python3 -I scripts/check_permissions.py | tail -n 15 ; grep -c mcportal scripts/check_permissions.py
      out:  271/271 cases match (EXIT=0) / 5
- [ ] 5. `python3 -I scripts/vendor_mlflow_skills.py && git status --porcelain .opencode/skills-optional` → empty
- [ ] 6. description word count → max ≤ 35, sum ≤ 600
- [ ] 7. grep for "21 skills|21 *skills*|21 savoirs|onyxia-reproducibility|duckdb-docs" → no match

## state
step:  step 3 done (MCP rules = ask-all, option B); commit, then steps 4-6
files: opencode.jsonc, install.sh, MANIFEST, scripts/check_install.py, scripts/vendor_mlflow_skills.py,
       scripts/check_permissions.py, THIRD_PARTY.md, README.md, INSTALL.md, AGENTS.md,
       prompts/reviewer.md, .opencode/skills/duckdb/, .opencode/skills/argo-mlops/references/dockerfile.md,
       .opencode/skills-optional/, .opencode/plans/simplify-skills-mcportal.md
next:   commit step 3, then step 4 (reword insee-public-data + geodata, trim AGENTS.md, shorten /check-secrets)
