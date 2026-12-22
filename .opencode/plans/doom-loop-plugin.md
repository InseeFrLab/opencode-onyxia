# Doom-loop guard — install the existing upstream plugin

## 📋 specification

### Acceptance list

1. `grep -n '"plugins"' opencode.jsonc` → `"plugins": ["opencode-doom-loop-detector@0.3.5"]`
2. `opencode plugin list` → `opencode.doom.loop  0.3.5  opencode-doom-loop-detector@0.3.5`
3. `opencode api get /api/plugin` (project location) → `opencode.doom.loop` is `active`
4. `diff -q opencode.jsonc ~/.config/opencode/opencode.jsonc` → no output (installed copy refreshed)
5. `python3 -I scripts/check_install.py` → `39/39 checks pass` (exit 0)
6. `python3 -I scripts/check_permissions.py` → `277/277 cases match` (exit 0), including the reviewer's
   read-only `opencode` allows (`--version`, `plugin list`, `api get`, `debug config`), `git check-ignore`,
   and the `opencode api post` / `opencode plugin add` denies
7. `grep -c "doom-loop\|doom_loop" README.md THIRD_PARTY.md` → both ≥ 1, and
   `licenses/opencode-doom-loop-detector.LICENSE` exists
8. `git check-ignore -v session-d46d5ba6-b51d-4d2f-8906-60c2230f1849.md` → ignored by `.gitignore` (`session-*.md`)

### Steps

1. Add `"plugins": ["opencode-doom-loop-detector@0.3.5"]` to `opencode.jsonc` (pinned, MIT,
   metal-huang/opencode-doom-loop-detector — the plugin proposed in anomalyco/opencode#59339).
2. Run `./install.sh` so `~/.config/opencode/opencode.jsonc` matches.
3. Document it in `README.md` (new "Doom-loop guard (plugin)" section) and `THIRD_PARTY.md`
   (section 3, not vendored), ship the upstream `LICENSE` under `licenses/`.
4. Reviewer follow-up (round 1 FAIL on items 2–3: its shell policy denied every `opencode` call):
   allow `opencode --version`, `opencode plugin list*`, `opencode api get *`, `opencode debug config*`
   for `reviewer` only (POST and `plugin add` stay denied), add 5 cases to `check_permissions.py`;
   ignore session transcripts (`session-*.md`) in `.gitignore`.
5. Re-run the two repo checks.

### Out of scope

- writing a custom plugin (the user asked for the existing upstream one);
- adding a `doom_loop` permission rule to `opencode.jsonc` (the plugin's evaluate hook turns the
  host default into an `ask`; no rule needed);
- vendoring the plugin source into `.opencode/plugins/` (it is an npm package with host peer deps).

### Risks

- OpenCode installs the npm package on startup → needs `registry.npmjs.org` at first load
  (verified: cached under `~/.cache/opencode/npm/opencode-doom-loop-detector@0.3.5/`);
- version pin `0.3.5` must be bumped deliberately;
- the plugin's `doom_loop` ask is the escape hatch: allow / deny with feedback.

## evidence

- [x] 1. `grep -n '"plugins"' opencode.jsonc`
      cmd:  grep -n '"plugins"' opencode.jsonc
      out:  263:  "plugins": ["opencode-doom-loop-detector@0.3.5"],
- [x] 2. `opencode plugin list`
      cmd:  opencode plugin list
      out:  ID                  VERSION  SOURCE
            opencode.doom.loop  0.3.5    opencode-doom-loop-detector@0.3.5
- [x] 3. `/api/plugin` (project location)
      cmd:  opencode api get /api/plugin -H "x-opencode-directory: /home/onyxia/work/opencode-onyxia"
      out:  opencode.doom.loop opencode-doom-loop-detector@0.3.5 active
- [x] 4. `diff -q opencode.jsonc ~/.config/opencode/opencode.jsonc`
      cmd:  ./install.sh && diff -q opencode.jsonc ~/.config/opencode/opencode.jsonc && echo SAME
      out:  ✓ Installed. / SAME
- [x] 5. `python3 -I scripts/check_install.py`
      cmd:  python3 -I scripts/check_install.py 2>&1 | tail -2
      out:  39/39 checks pass
- [x] 6. `python3 -I scripts/check_permissions.py`
      cmd:  python3 -I scripts/check_permissions.py 2>&1 | tail -2
      out:  277/277 cases match
- [x] 7. docs + license
      cmd:  grep -c "doom-loop\|doom_loop" README.md THIRD_PARTY.md; ls -l licenses/opencode-doom-loop-detector.LICENSE
      out:  README.md:4  THIRD_PARTY.md:5  / -rw-r--r-- 1068 licenses/opencode-doom-loop-detector.LICENSE
- [x] 8. session transcript ignored
      cmd:  git check-ignore -v session-d46d5ba6-b51d-4d2f-8906-60c2230f1849.md
      out:  .gitignore:40:session-*.md	session-d46d5ba6-b51d-4d2f-8906-60c2230f1849.md

## state
step:  reviewer round 2 PASS; both 🟡 warnings fixed (git check-ignore allow + opencode --version case)
files: opencode.jsonc, README.md, THIRD_PARTY.md, licenses/opencode-doom-loop-detector.LICENSE,
       .gitignore, scripts/check_permissions.py, .opencode/plans/doom-loop-plugin.md
next:  report to user
