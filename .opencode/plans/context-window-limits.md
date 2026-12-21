# Context window limits — raise the declared window to the real max_model_len

## 📋 specification

### Acceptance list

1. `grep -n '"limit"' opencode.jsonc` → `general` = `{ "context": 1000000, "input": 1000000, "output": 32768 }`,
   `review` = `{ "context": 1000000, "input": 1000000, "output": 16384 }`, `qwen3-8-27b` = `{ "context": 196608, "input": 196608, "output": 32768 }`
2. `opencode debug config | grep -A6 '"compaction"'` → `buffer` is the percentage string (not silently dropped) and `keep.tokens` ≥ 32000
3. `python3 -I scripts/check_install.py` → exit 0
4. `python3 -I scripts/check_permissions.py` → exit 0
5. `diff -q opencode.jsonc ~/.config/opencode/opencode.jsonc` → no output (installed copy refreshed)
6. a chat completion with a ~300k-token prompt through `$OPENAI_BASE_URL` → HTTP 200

### Steps

1. Raise `limit` on `general` (1000000/1000000/32768), `review` (1000000/1000000/16384), `qwen3-8-27b` (196608/196608/32768);
   add the real `max_model_len` next to each `FALLBACK` comment.
2. Switch `compaction.buffer` to `"15%"`, raise `keep.tokens` to 32000, verify with `opencode debug config`
   (fall back to an integer ~150000 if the percentage is ignored).
3. Rewrite the stale notes: `opencode.jsonc:21-22`, `INSTALL.md:279-281`, `README.md:269` example.
4. Reinstall to `~/.config/opencode/` (`./install.sh`) and run the acceptance probes.

### Out of scope

- changing the kubeai/vLLM deployment (`--max-model-len` is already `auto` = 1M);
- raising `tool_output.max_lines/max_bytes`;
- re-declaring `qwen3-vl` / `qwen3-6-35b-moe` (not served by the gateway);
- any model other than the four above.

### Risks

- shared vLLM instance: a 1M-token request consumes the KV pool → probe at 300k, keep `buffer` at 15 %,
  drop to 262144 if latency is unacceptable;
- alias failover to qwen3-8-27b (196 608) with a 1M limit → 400 from vLLM → document the max in the fallback comment;
- percentage `buffer` ignored by the installed opencode build → check `opencode debug config`, keep the integer form as fallback;
- quality degrades at extreme lengths; compaction is also a safety net → larger `keep.tokens`, manual `/compact` still available.

## evidence

- [x] 1. `grep -n '"limit"' opencode.jsonc`
      cmd:  grep -n '"limit"' opencode.jsonc
      out:  114: "limit": { "context": 1000000, "input": 1000000, "output": 32768 }
            130: "limit": { "context": 1000000, "input": 1000000, "output": 16384 }
            175: "limit": { "context": 196608, "input": 196608, "output": 32768 }
            188: "limit": { "context": 131072, "input": 131072, "output": 16384 }
            203: "limit": { "context": 65536, "output": 16384 }
- [x] 2. `opencode debug config | grep -A6 '"compaction"'`
      cmd:  opencode debug config | grep -n -A8 '"compaction"'
      out:  4595: "compaction": { "auto": true, "keep": { "tokens": 32000 }, "buffer": "15%" }
            (line 2212 is the stale installed copy, refreshed by ./install.sh)
- [x] 3. `python3 -I scripts/check_install.py`
      cmd:  python3 -I scripts/check_install.py
      out:  39/39 checks pass  (EXIT=0)
- [x] 4. `python3 -I scripts/check_permissions.py`
      cmd:  python3 -I scripts/check_permissions.py
      out:  271/271 cases match  (EXIT=0)
- [x] 5. `diff -q opencode.jsonc ~/.config/opencode/opencode.jsonc`
      cmd:  ./install.sh && diff -q opencode.jsonc ~/.config/opencode/opencode.jsonc && echo SAME
      out:  ✓ Installed. / SAME
- [x] 6. ~300k-token chat completion → HTTP 200
      cmd:  python3 probe (deepseek-4-1-flash, 1 240 000 chars ≈ 310k tokens, max_tokens 8)
      out:  status 200 elapsed 3.7s

## state

step:  all acceptance items verified; committing
files: opencode.jsonc, INSTALL.md, README.md, .opencode/plans/context-window-limits.md
next:  commit, then @reviewer
