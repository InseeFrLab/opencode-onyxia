# INSTALL — GLOBAL OpenCode configuration (applies to all projects)

This configuration installs **globally** into `~/.config/opencode/`.
It then applies to **all your projects**, on any interactive service
(VSCode-python, Jupyter, RStudio) launched on the SSP Cloud — without copying
it into each repository.

Target tree once installed:

```txt
~/.config/opencode/
├── opencode.jsonc      # native v2 config: providers, agents, permissions
├── AGENTS.md           # Onyxia context applied to ALL sessions
├── prompts/*.md        # agent system prompts
├── commands/*.md       # slash commands (/new-project, /check-secrets, /diagnose)
└── skills/<name>/      # global skills (NB: without the .opencode prefix)
    ├── SKILL.md        #   instructions loaded on demand
    ├── references/     #   optional: detailed recipes, loaded only when needed
    ├── scripts/        #   optional: executable helpers (diagnostics, setup)
    └── assets/         #   optional: copyable templates
```

---

## 1. Install OpenCode v2

This configuration uses the **native OpenCode v2 format** (it cannot be read by v1).
Remove any v1 install first — v1 and v2 both provide the `opencode` command.

```bash
curl -fsSL https://opencode.ai/v2/install | bash
opencode --version      # must print v2.x
```

## 2. Get an Open WebUI API key

In `https://llm.lab.sspcloud.fr`: profile menu -> **Settings** -> **Account** ->
**API Keys** -> generate/show a key (format `sk-...`).

## 3. Set the two environment variables (once and for all)

Put them in `~/.bashrc` so they apply to every service:

```bash
echo 'export OPENAI_BASE_URL="https://llm.lab.sspcloud.fr/api"' >> ~/.bashrc
echo 'export OPENAI_API_KEY="sk-……"' >> ~/.bashrc
source ~/.bashrc
```

> Recommended: store the key in **Vault** (Onyxia's "Mes secrets" tab) and
> inject it as an environment variable when creating services — the key then
> never appears in plain text.

## 4. Install the config globally

### Method 0 — Onyxia init script (recommended on SSP Cloud, no manual step)

Onyxia runs a *personal initialization script* at the start of every service. In Onyxia → **My account** →
**Services**, set:

| Field | Value |
|---|---|
| Initialization script | `https://raw.githubusercontent.com/inseefrlab/opencode-onyxia/main/onyxia-init.sh` |
| Arguments | e.g. `--version v1.0.0` (default: latest release), `--bare` (models only), `--claude` |

At start-up, `onyxia-init.sh`:
1. installs opencode v2 with the official installer, unless a v2 `opencode` is already on `PATH`;
2. downloads the release tarball `opencode-onyxia.tar.gz` and its `.sha256` from GitHub Releases, verifies the
   checksum, and runs the bundled `install.sh` with your arguments (same result as Method A);
3. warns if `OPENAI_BASE_URL` / `OPENAI_API_KEY` are missing (on SSP Cloud the platform injects them).

It **never makes the service fail**. Every error is logged to `~/.cache/opencode-onyxia-init.log`, and the service
starts without the config.

Things to know:
- Onyxia fetches the script with `curl` **without `-L`**, so the URL must not redirect. Use the
  `raw.githubusercontent.com` URL above. `github.com/.../releases/latest/download/onyxia-init.sh` redirects and
  would run nothing. To pin the script itself, replace `main` with a tag.
- Pin `--version` for reproducible services. `latest` follows each new release.
- Onyxia accepts a single init script. If you already have one, call this script from it:
  ```bash
  curl -fsSL https://raw.githubusercontent.com/inseefrlab/opencode-onyxia/main/onyxia-init.sh | bash -s -- --version v1.0.0
  ```
- Overrides: `OPENCODE_ONYXIA_REPO=<owner>/<repo>` (a fork's releases), `OPENCODE_ONYXIA_URL=<base url>` (any
  location holding the two files, e.g. a MinIO bucket), `OPENCODE_ONYXIA_SKIP_OPENCODE=1`.
- The checksum guards against a corrupted or truncated download. It is fetched from the same release, so it does
  not authenticate the publisher.

The tarball contains only the runtime files listed in `MANIFEST` (config, `AGENTS.md`, prompts, skills,
commands, `install.sh`, licenses) plus a `VERSION` file. No dev scripts or tests.

### Method A — provided script (recommended)

From the unpacked repository folder:

```bash
cd opencode-onyxia
./install.sh
```

The script copies `opencode.jsonc`, `AGENTS.md`, `prompts/` and `commands/`
into `~/.config/opencode/`, and the skills into `~/.config/opencode/skills/`
(it backs up an existing config first — moving a legacy v1 `command/` directory into the
backup — and keeps bundled skill scripts executable).

Optional — also expose the skills to **Claude Code**:

```bash
./install.sh --claude      # additionally copies the skills to ~/.claude/skills/
```

Optional — the **MLflow GenAI pack** (5 skills: `mlflow-docs`, `mlflow-trace-instrumentation`,
`mlflow-trace-retrieval`, `mlflow-trace-analysis`, `mlflow-evaluation`). They are not installed by default:

```bash
./install.sh --with-genai  # 14 default skills + the 5 GenAI skills = 19
```

They need an **MLflow >= 3 server** (`MLFLOW_TRACKING_URI`); the skills check the version first and stop if it
is older or unreachable. `--with-genai` cannot be combined with `--bare`.

#### Models only: `./install.sh --bare`

If you only want the SSP Cloud LLM gateway models in your own opencode setup:

```bash
./install.sh --bare
```

It writes a single, small `~/.config/opencode/opencode.jsonc` (about 130 lines, generated from the full
config so the two never drift) with:

- the `onyxia` provider and its 3 models (context/output limits, thinking settings and the
  `#think` / `#build` / `#plan` / `#review` / `#vision` sampling variants),
- the default model (`onyxia/general`) and the model used for session titles.

It installs **no** agents, permissions, policies, MCP servers, skills, commands, prompts or `AGENTS.md`, and
`--claude` cannot be combined with it. Things to know:

- **opencode then runs on its own defaults: every tool is allowed without a prompt** (shell included) and any
  provider can be used. The permission model and the "only the self-hosted provider" policy of the full install
  are not part of it.
- An existing `opencode.jsonc` / `opencode.json` is **backed up and replaced** (`backup-<timestamp>/`): re-add your
  own settings afterwards. Files from a previous full install (`AGENTS.md`, `skills/`, `prompts/`, `commands/`)
  are left in place and stay active; the script says so.
- Re-run `./install.sh --bare` after a `git pull` to pick up model changes. You still need `OPENAI_BASE_URL` and
  `OPENAI_API_KEY` (step 3 above).
- `python3 -I scripts/check_install.py` tests the full and bare installs, the release tarball and `onyxia-init.sh`.

### Method B — manual

```bash
cd opencode-onyxia
mkdir -p ~/.config/opencode/prompts ~/.config/opencode/skills ~/.config/opencode/commands
cp  opencode.jsonc AGENTS.md  ~/.config/opencode/
cp -r prompts/.               ~/.config/opencode/prompts/
cp -r .opencode/skills/.      ~/.config/opencode/skills/
cp -r .opencode/commands/.    ~/.config/opencode/commands/
# optional MLflow GenAI pack:
# cp -r .opencode/skills-optional/. ~/.config/opencode/skills/
```

### Method C — track the repository with Git (easy updates via `git pull`)

```bash
git clone https://github.com/InseeFrLab/opencode-onyxia ~/opencode-onyxia
cd ~/opencode-onyxia && ./install.sh
# to update later:  cd ~/opencode-onyxia && git pull && ./install.sh
```

> Do not clone directly *into* `~/.config/opencode`: global skills must live
> in `~/.config/opencode/skills/` (without the `.opencode/` prefix a *project*
> config uses). The script handles this detail.

> **Git authentication**: use `gh auth login` or a credential helper. Never
> put a token in the remote URL (`https://ghp_…@github.com/…`) — it ends up
> in plain text in `.git/config`, survives in every clone, and is exactly the
> kind of leak the `/check-secrets` command hunts for.

## 5. Use it, from any project

```bash
cd ~/work/any-project
opencode
```

- `/models` -> `general` (DeepSeek 4.1 Flash), `review` (Qwen4 35B MoE), `qwen3-vl`
  under "SSPCloud LLM (self-hosted)".
- **Tab** -> switch `build` <-> `plan`.
- `@python-ds`, `@r-ds`, `@mlops`, `@reviewer`, `@dataviz-vision` -> subagents
  (also delegated automatically). Skills load based on context.
- `/new-project`, `/check-secrets`, `/diagnose` -> bundled commands.

The global config applies everywhere; no per-project installation is needed.

---

## Overriding locally in a project (optional)

A project adds to or overrides the global config with its own `opencode.jsonc`, `AGENTS.md` and
`.opencode/{skills,commands,agents}/` — precedence, merge rules, recipes (model, permissions, agents, skills,
commands, instructions, MCP) and caveats are in the README section
**"Overriding the config for one project"**.

## MCP servers

`opencode.jsonc` declares two `remote` MCP servers:

- **mcportal** (`https://mcportal.lab.sspcloud.fr/mcp`) — **enabled by default**. The SSP Cloud
  gateway to the platform's MCP servers (`mcpdiffusion` for Melodi/RMES, `geodata` for IGN
  geocoding and admin boundaries, `sirene`, `dataviz`, `datagouv`). It runs **on the platform**
  (`*.lab.sspcloud.fr`), so context stays inside the SSP Cloud perimeter. It exposes three tools
  (`search_tools`, `call_tool`, `send_feedback`) and `catalog://` resources; the upstream tools
  are called as `{server}_{tool}` (e.g. `mcpdiffusion_search_melodi_datasets`). The `insee-public-data`
  and `geodata` skills route to it first.
- **excalidraw** (`https://api.excalidraw.com/api/v1/mcp`) — `"disabled": true`. Diagram creation;
  requires a key in `EXCALIDRAW_API_KEY`.

> **Confidentiality**: a `remote` MCP server **sends context outside the
> platform** (to the third-party service). Enable only knowingly and only
> with public / non-sensitive content. `mcportal` is on-platform and enabled;
> `excalidraw` is off-platform and stays disabled.

To enable `excalidraw` (or add another server) for one project only, prefer a per-project
override — an `opencode.json` at the root of the repository concerned:

```json
{ "mcp": { "servers": { "excalidraw": { "type": "remote", "url": "https://api.excalidraw.com/api/v1/mcp", "disabled": false } } } }
```

The `insee-public-data` skill documents the MCPortal routing and the non-MCP
alternatives (pynsee, R insee package, Parquet-first ingestion).

## Maintaining the vendored third-party skills

`THIRD_PARTY.md` documents the adapted DuckDB and MLflow skills. The MLflow ones are re-created from the revision
pinned in `UPSTREAM.lock`:

```bash
python3 -I scripts/vendor_mlflow_skills.py     # downloads the pinned revision, re-applies the Onyxia edits
git diff .opencode/skills-optional             # empty unless the pin or the script changed
```

To update, review the upstream diff, bump the SHA in `UPSTREAM.lock`, re-run the script (it fails loudly if an
edit no longer applies) and update `THIRD_PARTY.md`. The DuckDB skills are adapted by hand: port upstream changes
manually and re-test the snippets.

## Publishing a release (maintainers)

```bash
python3 -I scripts/check_permissions.py && python3 -I scripts/check_install.py
git tag v1.2.0 && git push origin v1.2.0
```

`.github/workflows/release.yml` reruns both checks, then builds the tarball with `scripts/build_dist.sh` and
publishes a GitHub Release with `opencode-onyxia.tar.gz`, `opencode-onyxia.tar.gz.sha256` and `onyxia-init.sh`.
The same workflow runs the checks on every pull request. To ship a new file, add its path to `MANIFEST`: the build
fails on an untracked or misspelled path, and `check_install.py` compares the tarball with `MANIFEST`. Build
locally with `scripts/build_dist.sh v0.0.0-test` (output in `dist/`, git-ignored). Two builds of the same commit
produce identical bytes.

## Updating the global config

With Method 0, new services pick up the release that `--version` points to (or the newest one, with `latest`).
With a clone, after a `git pull`, rerun:

```bash
./install.sh
```

## Notes

- OpenCode is not sandboxed: `shell` commands run on the pod. Routine commands run without
  prompts; `opencode.jsonc` asks for `rm`, `git push`, publishing to `diffusion/`, cluster mutations and uploads,
  and hard-denies `sudo`, remote deletions and every LLM provider except the self-hosted `onyxia` one
  (README, "Permissions"). Check changes with
  `python3 -I scripts/check_permissions.py`.
- The models being self-hosted, exchanges stay within the Insee perimeter.
- The gateway does not publish context/output token limits, but vLLM enforces
  them: a request with `max_tokens` above the model's `max_model_len` is
  rejected with `cannot be greater than max_model_len=N`. The `limit` values in
  `opencode.jsonc` are those real values (probed 2026-12-21): deepseek-4-1-flash
  and qwen4-35b-moe 1 048 576, qwen3-8-27b 196 608, gemma4-26b-moe 131 072.
  Re-probe after a model change:
  `curl -s "$OPENAI_BASE_URL/chat/completions" -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d '{"model":"<id>","messages":[{"role":"user","content":"hi"}],"max_tokens":5000000}'`.
  `limit.input` is set alongside `limit.context`: OpenCode's window is
  `limit.input` capped at `limit.context`.
- OpenCode's own auth credentials (`opencode auth login`) are stored outside
  the repository (`~/.local/share/opencode/`); they cannot be committed by
  accident.
