import json, re, sys, time, urllib.request, os

SCR = os.path.dirname(os.path.abspath(__file__))
BATTERY = os.path.join(SCR, "aime_battery.json")
BASE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("LLM_BASE")
if not BASE:
    sys.exit("uso: BASE_URL [MODEL] [OUT.json] (argomento o env LLM_BASE)")
MODEL = sys.argv[2] if len(sys.argv) > 2 else "deepseek41"
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(SCR, "aime_ds1214.json")


def ask(q, max_tokens):
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": q + "\n\nTermina la risposta con una riga esattamente nel formato: RISPOSTA: <numero>"}],
        "max_tokens": max_tokens,
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(BASE + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1500) as r:
        d = json.load(r)
    ch = d["choices"][0]
    return (ch.get("message", {}).get("content") or ""), d.get("usage") or {}, d.get("timings") or {}, ch.get("finish_reason")


def grade(text, expect):
    m = re.findall(r"RISPOSTA:\s*\*{0,2}(-?\d+)", text, re.I)
    if m:
        got = int(m[-1])
    else:
        nums = re.findall(r"-?\d+", text)
        got = int(nums[-1]) if nums else None
    return (got == expect), got


def main():
    items = json.load(open(BATTERY, encoding="utf-8"))
    res = []
    if os.path.exists(OUT):
        try:
            res = json.load(open(OUT, encoding="utf-8")).get("results", [])
        except Exception:
            res = []
    done = {r["i"] for r in res}
    t0 = time.time()
    for i, it in enumerate(items, 1):
        if i in done:
            continue
        attempts = 0
        c = u = tm = fr = None
        got = None
        ok = False
        t_item = time.time()
        for mt in (8192, 16384):
            attempts += 1
            try:
                c, u, tm, fr = ask(it["q"], mt)
            except Exception as e:
                c, u, tm, fr = None, {}, {}, "error:" + str(e)[:100]
                break
            ok, got = grade(c, it["a"])
            if ok or fr != "length":
                break
        rec = {
            "i": i,
            "q": it["q"][:90],
            "ok": bool(ok),
            "expect": it["a"],
            "got": got,
            "attempts": attempts,
            "finish": fr,
            "secs": round(time.time() - t_item, 1),
            "toks": (u or {}).get("completion_tokens") or 0,
            "prompt_tokens": (u or {}).get("prompt_tokens") or 0,
            "decode_tps": (tm or {}).get("predicted_per_second"),
            "prompt_ms": (tm or {}).get("prompt_ms"),
            "draft_n": (tm or {}).get("draft_n"),
            "draft_accepted": (tm or {}).get("draft_n_accepted"),
            "tail": (c or "")[-200:],
        }
        res.append(rec)
        meta = {"base": BASE, "model": MODEL, "results": res, "updated": time.time()}
        json.dump(meta, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"[{i:02d}/{len(items)}] {'OK  ' if ok else 'FAIL'} expect={it['a']} got={got} "
              f"({rec['toks']} tok, {rec['secs']}s, {rec['decode_tps']} tok/s, finish={fr}, try={attempts})", flush=True)
    score = sum(1 for r in res if r["ok"])
    meta = {"base": BASE, "model": MODEL, "score": score, "total": len(res),
            "elapsed_s": round(time.time() - t0, 1), "results": res, "updated": time.time()}
    json.dump(meta, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("=" * 50)
    print(f"SCORE {MODEL}: {score}/{len(res)}  ({meta['elapsed_s']}s)")


if __name__ == "__main__":
    main()
