#!/usr/bin/env python3
"""Batteria lite (confronto engine Qwen): decode 900 token, prefill 24k, vision.
Uso: python battery_lite.py BASE_URL MODEL OUT.json
"""
import base64, json, os, random, sys, time, urllib.request, urllib.error

if len(sys.argv) < 4:
    sys.exit("usage: battery_lite.py BASE_URL MODEL OUT.json")
BASE, MODEL, OUT = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))

words = ["archivio", "segnale", "protocollo", "memoria", "canale", "valvola", "strato", "indice",
         "porto", "nebbia", "delta", "cifra", "sorgente", "chiave", "frazione", "tempo"]


def make_doc(nlines, seed=7):
    rnd = random.Random(seed)
    lines = []
    for i in range(1, nlines + 1):
        sent = " ".join(rnd.choice(words) for _ in range(9))
        lines.append(f"{i:04d} {sent}.")
    return "Documento di prova, righe numerate.\n" + "\n".join(lines)


def post(messages, max_tokens, temperature=0.0, timeout=1800):
    payload = {"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "stream": False}
    req = urllib.request.Request(BASE + "/v1/chat/completions", data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
            return {"status": r.status, "body": body, "t0": t0, "t1": time.time(), "err": None}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": {}, "t0": t0, "t1": time.time(), "err": e.read().decode("utf-8", "replace")[:500]}
    except Exception as e:
        return {"status": None, "body": {}, "t0": t0, "t1": time.time(), "err": repr(e)}


def summarize(name, r):
    b = r["body"] or {}
    ch = (b.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    usage = b.get("usage") or {}
    tm = b.get("timings") or {}
    ct = usage.get("completion_tokens")
    ctd = usage.get("completion_tokens_details") or {}
    return {
        "name": name, "ok": r["status"] == 200 and not r["err"], "status": r["status"], "err": r["err"],
        "secs": round(r["t1"] - r["t0"], 2),
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": ct,
        "reasoning_tokens": ctd.get("reasoning_tokens"),
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "finish": ch.get("finish_reason") or ch.get("finish"),
        "content": (msg.get("content") or "")[:400],
        "reasoning": (msg.get("reasoning_content") or msg.get("reasoning") or "")[:200],
        "timings": {k: tm.get(k) for k in ("prompt_n", "prompt_ms", "prompt_per_second", "predicted_n", "predicted_ms",
                                           "predicted_per_second", "decode_windows", "draft_n", "draft_n_accepted") if k in tm},
    }


doc24 = make_doc(1120)
img_path = os.path.join(HERE, "vision_test.png")
img = "data:image/png;base64," + base64.b64encode(open(img_path, "rb").read()).decode("ascii")
cases = [
    ("decode_900", [{"role": "user", "content": "Scrivi un testo di circa 500 parole in italiano su come funziona la cache degli esperti in un LLM con esperti su SSD. Non usare elenchi puntati."}], 900),
    ("prefill_24k", [{"role": "user", "content": doc24 + "\n\nQuante righe numerate compongono il documento? Rispondi solo con il numero."}], 80),
    ("vision", [{"role": "user", "content": [
        {"type": "text", "text": "Descrivi brevemente questa immagine: che testo e scritto, che forma e colore c'e a destra, e cosa c'e in basso a sinistra?"},
        {"type": "image_url", "image_url": {"url": img}}]}], 200),
]

out = {"base": BASE, "model": MODEL, "cases": []}
for name, msgs, mt in cases:
    r = post(msgs, mt, temperature=0.0)
    s = summarize(name, r)
    out["cases"].append(s)
    tm = s["timings"]
    print(f"{name}: ok={s['ok']} {s['secs']}s ptok={s['prompt_tokens']} ctok={s['completion_tokens']} reason={s['reasoning_tokens']} finish={s['finish']} timings={tm} err={str(s['err'])[:120]}", flush=True)
    print("   content:", (s["content"] or "").replace("\n", " ")[:160], flush=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SAVED", OUT)
