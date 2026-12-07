#!/usr/bin/env bash
# Installs the OpenCode Onyxia configuration GLOBALLY (~/.config/opencode),
# so it applies to ALL projects and all services.
#
# Usage:            ./install.sh
# Models only:      ./install.sh --bare     (the Onyxia LLM gateway provider + models, the default model and
#                                            the title model; NO agents, permissions, policies, skills,
#                                            commands, prompts or AGENTS.md)
# Custom target:    OPENCODE_CONFIG_DIR=/path ./install.sh
# Claude Code too:  ./install.sh --claude   (also copies skills to ~/.claude/skills
#                                            so Claude Code picks them up; not with --bare)
# Main model:       ./install.sh --model inkling2-mini   (default model + build/plan/python-ds/r-ds/mlops agents;
#                                            must be declared in opencode.jsonc with `build` and `plan` variants,
#                                            and is checked against the gateway when OPENAI_* are set)
#                   ./install.sh --ask-model  (pick it from a menu; needs a terminal, keeps the default otherwise)
# Options combine:  ./install.sh --bare --model inkling2-mini
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}"
USAGE="Usage: ./install.sh [--bare] [--claude] [--model <id> | --ask-model]"

BARE=false
WITH_CLAUDE=false
MODEL=""
ASK_MODEL=false
while [ $# -gt 0 ]; do
  case "$1" in
    --bare) BARE=true ;;
    --claude) WITH_CLAUDE=true ;;
    --model)
      [ $# -ge 2 ] || { echo "--model needs a value" >&2; echo "$USAGE" >&2; exit 2; }
      MODEL="$2"; shift ;;
    --model=*) MODEL="${1#*=}" ;;
    --ask-model) ASK_MODEL=true ;;
    *) echo "Unknown option: $1" >&2; echo "$USAGE" >&2; exit 2 ;;
  esac
  shift
done
if [ "$BARE" = true ] && [ "$WITH_CLAUDE" = true ]; then
  echo "--bare and --claude cannot be combined: --bare installs no skills for Claude Code to pick up." >&2
  exit 2
fi
if [ -n "$MODEL" ] && [ "$ASK_MODEL" = true ]; then
  echo "--model and --ask-model cannot be combined." >&2
  exit 2
fi

# ---------------------------------------------------------------------------------------------------------------
# Main model choice. The default is the `"model": "onyxia/<id>"` line of opencode.jsonc; another model is eligible
# when it is declared under providers.onyxia.models with both a `build` and a `plan` variant (the agents use
# `#build` / `#plan`). The choice is applied by rewriting every `"onyxia/<default>` reference, so the agents on
# other models (title, reviewer, dataviz-vision) are untouched.
# ---------------------------------------------------------------------------------------------------------------
DEFAULT_MODEL="$(sed -n 's/^  "model": "onyxia\/\([^"#]*\)".*/\1/p' "$SRC/opencode.jsonc" | head -n1)"

eligible_models() {  # one id per line, in declaration order
  sed -n '/>>> bare:begin/,/<<< bare:end/p' "$SRC/opencode.jsonc" | awk '
    /^        "[^"]+": \{/ { m = $1; gsub(/[":{]/, "", m); b[m] = 0; p[m] = 0; order[++n] = m; next }
    /"id": "build"/ { b[m] = 1 }
    /"id": "plan"/  { p[m] = 1 }
    END { for (i = 1; i <= n; i++) if (b[order[i]] && p[order[i]]) print order[i] }'
}

GATEWAY_MODELS=""   # ids served by the gateway, empty when it could not be asked
GATEWAY_STATUS="unchecked"
query_gateway() {
  if [ -z "${OPENAI_BASE_URL:-}" ] || [ -z "${OPENAI_API_KEY:-}" ]; then
    GATEWAY_STATUS="no-env"; return 0
  fi
  local body
  if body="$(curl -fsS -m 10 -H "Authorization: Bearer $OPENAI_API_KEY" "${OPENAI_BASE_URL%/}/models" 2>/dev/null)"; then
    GATEWAY_MODELS="$(printf '%s' "$body" | grep -o '"id" *: *"[^"]*"' | sed 's/.*"\([^"]*\)"$/\1/')"
    GATEWAY_STATUS="ok"
  else
    GATEWAY_STATUS="unreachable"
  fi
}
on_gateway() { printf '%s\n' "$GATEWAY_MODELS" | grep -qxF "$1"; }

if [ "$ASK_MODEL" = true ]; then
  if [ -t 0 ]; then
    query_gateway
    mapfile -t choices < <(eligible_models)
    echo "Main model (default model + build/plan/python-ds/r-ds/mlops agents):"
    for i in "${!choices[@]}"; do
      mark=""
      [ "${choices[$i]}" = "$DEFAULT_MODEL" ] && mark=" (default)"
      if [ "$GATEWAY_STATUS" = ok ]; then
        if on_gateway "${choices[$i]}"; then mark="$mark ✓ on the gateway"; else mark="$mark ✗ NOT on the gateway"; fi
      fi
      echo "  $((i + 1))) ${choices[$i]}$mark"
    done
    read -r -p "Choice [Enter = $DEFAULT_MODEL]: " answer || answer=""
    if [ -n "$answer" ]; then
      if [[ "$answer" =~ ^[0-9]+$ ]] && [ "$answer" -ge 1 ] && [ "$answer" -le "${#choices[@]}" ]; then
        MODEL="${choices[$((answer - 1))]}"
      else
        MODEL="$answer"   # a typed id: validated below like --model
      fi
    fi
  else
    echo "⚠ --ask-model needs a terminal (stdin is not one): keeping the default model $DEFAULT_MODEL." >&2
  fi
fi

if [ -n "$MODEL" ] && [ "$MODEL" != "$DEFAULT_MODEL" ]; then
  if ! [[ "$MODEL" =~ ^[A-Za-z0-9._-]+$ ]]; then
    echo "✗ Invalid model id: '$MODEL' (letters, digits, '.', '_' and '-' only)." >&2
    exit 2
  fi
  if ! eligible_models | grep -qxF "$MODEL"; then
    echo "✗ Model '$MODEL' cannot be the main model: it must be declared in opencode.jsonc (providers.onyxia.models)" >&2
    echo "  with a 'build' and a 'plan' variant. Eligible: $(eligible_models | paste -sd ' ' -)" >&2
    exit 2
  fi
  [ "$GATEWAY_STATUS" = unchecked ] && query_gateway
  case "$GATEWAY_STATUS" in
    ok)
      if ! on_gateway "$MODEL"; then
        echo "✗ Model '$MODEL' is not served by the gateway ($OPENAI_BASE_URL/models)." >&2
        echo "  Served: $(printf '%s\n' "$GATEWAY_MODELS" | paste -sd ' ' -)" >&2
        exit 2
      fi ;;
    no-env) echo "⚠ OPENAI_BASE_URL / OPENAI_API_KEY not set: could not check that '$MODEL' is on the gateway." >&2 ;;
    *) echo "⚠ Gateway unreachable: could not check that '$MODEL' is on the gateway." >&2 ;;
  esac
  echo "→ Main model: $MODEL (instead of $DEFAULT_MODEL)"
else
  MODEL="$DEFAULT_MODEL"
fi

apply_model() {  # $1 = config file, rewritten in place
  [ "$MODEL" = "$DEFAULT_MODEL" ] && return 0
  sed -i "s|\"onyxia/$DEFAULT_MODEL\"|\"onyxia/$MODEL\"|g; s|\"onyxia/$DEFAULT_MODEL#|\"onyxia/$MODEL#|g" "$1"
}

# This config is in the NATIVE opencode v2 format and is not readable by v1.
if command -v opencode >/dev/null 2>&1; then
  oc_version="$(opencode --version 2>/dev/null | head -n1 || true)"
  case "$oc_version" in
    *v2.*|*" 2."*|2.*) ;;
    *) echo "⚠ opencode v2 expected, found: ${oc_version:-unknown}." >&2
       echo "  Install v2:  curl -fsSL https://opencode.ai/v2/install | bash" >&2 ;;
  esac
else
  echo "⚠ opencode not found. Install v2:  curl -fsSL https://opencode.ai/v2/install | bash" >&2
fi

# ---------------------------------------------------------------------------------------------------------------
# --bare: assemble a models-only opencode.jsonc from the marked regions of opencode.jsonc (single source of truth:
# adding a model there updates both modes). It is built and verified in a temp file BEFORE anything is touched.
# ---------------------------------------------------------------------------------------------------------------
extract_region() {  # $1 = marker name; prints the lines between `>>> NAME:begin` and `<<< NAME:end`
  sed -n "/>>> $1:begin/,/<<< $1:end/p" "$SRC/opencode.jsonc" | sed '1d;$d'
}

build_bare_config() {  # $1 = output file
  {
    echo '{'
    echo '  "$schema": "https://opencode.ai/config.json",'
    echo '  // ========================================================================='
    echo '  //  BARE CONFIG, generated by `install.sh --bare` from opencode.jsonc: the Onyxia LLM gateway'
    echo '  //  models and nothing else (no agents, permissions, policies, skills, commands or AGENTS.md).'
    echo '  //  Native opencode v2 format: not readable by opencode v1. Re-run the script to update the models.'
    echo '  //'
    extract_region bare
    echo '  "agents": {'
    extract_region bare-title
    echo '  }'
    echo '}'
  } > "$1"
  for key in '"providers"' '"onyxia"' '"model"' '"title"'; do
    if ! grep -q "$key" "$1"; then
      echo "✗ Could not build the bare config: $key not found between the bare markers of opencode.jsonc." >&2
      echo "  (the '>>> bare:begin' / '>>> bare-title:begin' marker comments must stay in opencode.jsonc)" >&2
      rm -f "$1"
      return 1
    fi
  done
}

if [ "$BARE" = true ]; then
  echo "→ Installing the BARE Onyxia config (models only) into: $DEST"
  mkdir -p "$DEST"
  tmp="$(mktemp "$DEST/.opencode.jsonc.XXXXXX")"
  trap 'rm -f "$tmp"' EXIT
  build_bare_config "$tmp" || exit 1
  apply_model "$tmp"
  chmod 644 "$tmp"

  # Back up an existing config (only the config: AGENTS.md, skills... are not touched in bare mode)
  if [ -f "$DEST/opencode.jsonc" ] || [ -f "$DEST/opencode.json" ]; then
    bak="$DEST/backup-$(date +%Y%m%d-%H%M%S)"
    echo "  Existing config detected → backing it up to $bak"
    mkdir -p "$bak"
    cp -f "$DEST"/opencode.json* "$bak/" 2>/dev/null || true
  fi
  mv -f "$tmp" "$DEST/opencode.jsonc"
  trap - EXIT

  left=""
  for item in AGENTS.md prompts skills commands; do
    [ -e "$DEST/$item" ] && left="$left $item"
  done
  if [ -n "$left" ]; then
    echo "  Note: left untouched (from a previous full install, still active):$left"
    echo "  The replaced opencode.jsonc no longer defines the agents/permissions they relied on."
  fi
  echo "✓ Installed (bare: models only)."
else
  echo "→ Installing the OpenCode Onyxia config globally into: $DEST"
  mkdir -p "$DEST/prompts" "$DEST/skills" "$DEST/commands"

  # Back up any existing config (config + AGENTS.md)
  if [ -f "$DEST/opencode.jsonc" ] || [ -f "$DEST/opencode.json" ] || [ -f "$DEST/AGENTS.md" ]; then
    ts="$(date +%Y%m%d-%H%M%S)"
    bak="$DEST/backup-$ts"
    echo "  Existing config detected → backing it up to $bak"
    mkdir -p "$bak"
    cp -f "$DEST"/opencode.json*  "$bak/" 2>/dev/null || true
    cp -f "$DEST"/AGENTS.md       "$bak/" 2>/dev/null || true
  fi

  # v1 used a singular command/ directory. v2 reads both, so a leftover copy
  # would shadow/duplicate the new commands: move it into the backup instead.
  if [ -d "$DEST/command" ]; then
    bak="${bak:-$DEST/backup-$(date +%Y%m%d-%H%M%S)}"
    mkdir -p "$bak"
    echo "  Legacy command/ directory found → moving it to $bak/command"
    mv "$DEST/command" "$bak/command"
  fi

  # Copy: config + context + prompts + skills + commands
  #  (GLOBAL skills live in ~/.config/opencode/skills/, without the .opencode prefix)
  tmp="$(mktemp "$DEST/.opencode.jsonc.XXXXXX")"
  trap 'rm -f "$tmp"' EXIT
  cp -f "$SRC/opencode.jsonc" "$tmp"
  apply_model "$tmp"
  chmod 644 "$tmp"
  mv -f "$tmp" "$DEST/opencode.jsonc"
  trap - EXIT
  cp -f  "$SRC/AGENTS.md"             "$DEST/AGENTS.md"
  cp -rf "$SRC/prompts/."             "$DEST/prompts/"
  cp -rf "$SRC/.opencode/skills/."    "$DEST/skills/"
  if [ -d "$SRC/.opencode/commands" ]; then
    cp -rf "$SRC/.opencode/commands/." "$DEST/commands/"
  fi

  # Bundled skill scripts must stay executable
  find "$DEST/skills" -type f \( -name "*.sh" -o -name "*.py" \) -path "*/scripts/*" \
    -exec chmod +x {} + 2>/dev/null || true

  # Optional: expose the same skills to Claude Code (~/.claude/skills)
  if [ "$WITH_CLAUDE" = true ]; then
    CLAUDE_SKILLS="$HOME/.claude/skills"
    echo "→ Also installing skills for Claude Code into: $CLAUDE_SKILLS"
    mkdir -p "$CLAUDE_SKILLS"
    cp -rf "$SRC/.opencode/skills/." "$CLAUDE_SKILLS/"
    find "$CLAUDE_SKILLS" -type f \( -name "*.sh" -o -name "*.py" \) -path "*/scripts/*" \
      -exec chmod +x {} + 2>/dev/null || true
    echo "  Tip: Claude Code reads project context from CLAUDE.md — consider copying"
    echo "  the relevant parts of AGENTS.md into ~/.claude/CLAUDE.md"
  fi

  echo "✓ Installed."
fi

echo
echo "Remaining steps (one time only):"
echo "  export OPENAI_BASE_URL=\"https://llm.lab.sspcloud.fr/api\""
echo "  export OPENAI_API_KEY=\"sk-……\"   # Open WebUI key"
echo "Then, from any project:  opencode  →  /models"
