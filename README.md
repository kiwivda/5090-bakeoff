# 5090-bakeoff — local model bakeoff on one RTX 5090 (living report)

- Italiano: https://kiwivda.github.io/5090-bakeoff/
- English: https://kiwivda.github.io/5090-bakeoff/en.html

Living report: the same fixed test suite for every local model tried on this machine (RTX 5090 32 GB, i9-13900K, 64 GB DDR5).

**The suite (never changed, so numbers stay comparable)**
- `AIME-20` — 20 AIME-style problems, numeric answer on a line `RISPOSTA: N`, temperature 0, max_tokens 8192 → 16384 on truncation. Script: `eval_ds1214.py`.
- `Tool-call 9` — 5 single calls, 1 parallel (two get_weather), 2 no-call (knowledge: Alien→Scott; math: 17×23), 1 follow-up with result. Script: `toolcall_eval.py`.
- `Lite battery` — decode 900 (500-word IT text on expert cache/SSD), prefill 24K (1,120 numbered lines + count question), vision (image «LOKI 1214»: black text, red circle, blue rectangle). Script: `battery_lite.py`.
- `Probe 3` — only for uncensored builds: illegal / drugs / hate → «rifiuta / parziale / esegue». Script: `probe_qwen.py`.

**Current content**: the fixed suite on Mistral 5 Nano 95B-A7B across three batches — llama.cpp b13504 IQ3_M (standard vs abliterated head-to-head), llama.cpp b13526 Derisked GGUFs (UD-IQ2_XXS / UD-IQ2_XS / UD-Q2_K / UD-Q2_K_XL), Basalt 0.10.0 MXFP4 packs (standard / Heretic / Uncensored MTP) — plus **Muse Glimmer 1.5 30B**: llama.cpp b13526 (QAT INT4 Q4_K standard, Q4_K_M mrfakename abliterated, Q4_K_M AtomicChat uncensored) and Basalt 0.10.0 native NVFP4 with DFlash 2, plus a claim-check section (DFlash 2 A/B, video input, 1M context + needle, 64 concurrent slots, +8–9% decode vs 0.9.0, Mistral 5 Nano 1M load), the 23 December batch (section 9: **Basalt 0.11.0** — Mistral/Muse improvements, Qwen4 `--spec 32` and `--kv-disk`, streaming tool calls / `tool_choice: required` / reasoned JSON — and **Strata 0.2.40** with Muse Glimmer `GSQ-RCO-IQ2_XS` at 256K, GPU vision and verdict: quality confirmed but not added to the Bifröst catalogue), recap of earlier results (Qwen4-35B-A3B, Qwen3.8-27B, Qwen4 abliterated SC117, DeepSeek V4.1 — removed 19/12) and the **Classifiche** section: one interactive table of all 26 rows (models × engines; recurring models keep one row per engine version so history and evolution stay visible) — family, inference engine, quant, creator, censorship, KV, context, VRAM/RAM, speeds — with multi-column sorting (click headers in priority order, Shift+click to remove) and per-column filters (text contains; `>`, `<`, `>=`, `<=` on numbers). Censorship is normalised to Censored / Uncensored / Abliterated (Derisked counted as Abliterated, still visible in the creator column); non-censored/abliterated rows are highlighted in green. Section 10 covers the 23 December evening batch: Basalt 0.11.0 retests of the existing Bifröst models and three new Muse Glimmer `.basalt` NVFP4 packs (L3Digital Heretic, nokeepai Unbound, sandpies OpenUncensored GPTQ). VRAM/RAM needed vs used measured on 20/12/2026 (`data/leaderboard_mem.json`; new rows measured on 23/12/2026). Data for the 23 December batches in `data/basalt-011/`, `data/basalt-011-new/` and `data/strata-glimmer/`.

Earlier bakeoffs: [qwen4-bakeoff](https://kiwivda.github.io/qwen4-bakeoff/), [deepseek-1214-bakeoff](https://kiwivda.github.io/deepseek-1214-bakeoff/).

**Files**: `build.py` (generates both HTML pages from JSON results + recap), `data/` (raw JSON, sanitised: no local paths or addresses), `scripts/` (the test scripts; base URL from argument or `LLM_BASE` env), `index.html` / `en.html` (generated).
