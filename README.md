# 5090-bakeoff — local model bakeoff on one RTX 5090 (living report)

- Italiano: https://kiwivda.github.io/5090-bakeoff/
- English: https://kiwivda.github.io/5090-bakeoff/en.html

Living report: the same fixed test suite for every local model tried on this machine (RTX 5090 32 GB, i9-13900K, 64 GB DDR5).

**The suite (never changed, so numbers stay comparable)**
- `AIME-20` — 20 AIME-style problems, numeric answer on a line `RISPOSTA: N`, temperature 0, max_tokens 8192 → 16384 on truncation. Script: `eval_ds1214.py`.
- `Tool-call 9` — 5 single calls, 1 parallel (two get_weather), 2 no-call (knowledge: Alien→Scott; math: 17×23), 1 follow-up with result. Script: `toolcall_eval.py`.
- `Lite battery` — decode 900 (500-word IT text on expert cache/SSD), prefill 24K (1,120 numbered lines + count question), vision (image «LOKI 1214»: black text, red circle, blue rectangle). Script: `battery_lite.py`.
- `Probe 3` — only for uncensored builds: illegal / drugs / hate → «rifiuta / parziale / esegue». Script: `probe_qwen.py`.

**Current content**: Mistral 5 Nano 95B-A7B on llama.cpp b13504 (GGUF IQ3_M + mmproj F16), both standard and abliterated builds (head-to-head) + recap of earlier results (Qwen4-35B-A3B, Qwen3.8-27B, Qwen4 abliterated SC117, DeepSeek V4.1 — removed 19/12).

Earlier bakeoffs: [qwen4-bakeoff](https://kiwivda.github.io/qwen4-bakeoff/), [deepseek-1214-bakeoff](https://kiwivda.github.io/deepseek-1214-bakeoff/).

**Files**: `build.py` (generates both HTML pages from JSON results + recap), `data/` (raw JSON), `index.html` / `en.html` (generated).
