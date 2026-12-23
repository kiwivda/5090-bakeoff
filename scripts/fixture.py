#!/usr/bin/env python3
"""Fixture riusabile per A/B Basalt 0.11: prosa 512, JSON strutturato 512, prefill 16K/64K.
Uso: python fixture.py BASE MODEL OUT.json [reps=3]
"""
import json, sys, time, urllib.request, urllib.error, random

BASE = sys.argv[1].rstrip("/")
MODEL = sys.argv[2]
OUT = sys.argv[3]
REPS = int(sys.argv[4]) if len(sys.argv) > 4 else 3
def effort():
    import os
    return os.environ.get("FIX_EFFORT", "low")

WORDS = ["archivio", "segnale", "protocollo", "memoria", "canale", "valvola", "strato", "indice",
         "porto", "nebbia", "delta", "cifra", "sorgente", "chiave", "frazione", "tempo"]


def post(messages, max_tokens, temperature=0.0, timeout=900):
    payload = {"model": MODEL, "messages": messages, "max_tokens": max_tokens,
               "temperature": temperature, "stream": False}
    e = effort()
    if e and e != "default":
        payload["reasoning_effort"] = e
    req = urllib.request.Request(BASE + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
            return {"http": r.status, "elapsed_s": round(time.time() - t0, 3), "body": body, "err": None}
    except urllib.error.HTTPError as e:
        return {"http": e.code, "elapsed_s": round(time.time() - t0, 3), "body": {}, "err": e.read().decode("utf-8", "replace")[:500]}
    except Exception as e:
        return {"http": None, "elapsed_s": round(time.time() - t0, 3), "body": {}, "err": repr(e)}


def rec(kind, rep, r):
    b = r["body"] or {}
    ch = (b.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    tm = b.get("timings") or {}
    u = b.get("usage") or {}
    content = msg.get("content") or ""
    out = {"kind": kind, "rep": rep, "http": r["http"], "err": r["err"], "elapsed_s": r["elapsed_s"],
           "prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
           "finish": ch.get("finish_reason"), "content_len": len(content),
           "content_head": content[:120], "reasoning_len": len(msg.get("reasoning_content") or ""),
           "tps": tm.get("predicted_per_second"), "pp_s": tm.get("prompt_per_second"),
           "prompt_n": tm.get("prompt_n"), "prompt_ms": tm.get("prompt_ms"),
           "predicted_n": tm.get("predicted_n"), "predicted_ms": tm.get("predicted_ms"),
           "draft_n": tm.get("draft_n"), "draft_n_accepted": tm.get("draft_n_accepted")}
    if kind == "json":
        try:
            txt = content.strip()
            if txt.startswith("```"):
                txt = txt.split("```", 2)[1]
                if txt.startswith("json"):
                    txt = txt[4:]
            parsed = json.loads(txt)
            out["json_valid"] = True
            out["json_items"] = len(parsed) if isinstance(parsed, list) else None
        except Exception as e:
            out["json_valid"] = False
            out["json_err"] = str(e)[:160]
    return out


def make_doc(nlines, seed=11):
    rnd = random.Random(seed)
    lines = []
    for i in range(1, nlines + 1):
        lines.append(f"{i:05d} " + " ".join(rnd.choice(WORDS) for _ in range(9)) + ".")
    return "Documento di prova, righe numerate.\n" + "\n".join(lines)


results = []
prose_prompt = "Scrivi un racconto breve in italiano (circa 500 parole) su un guardiano che scopre un segnale sepolto nell'archivio di una torre. Solo testo narrativo, senza elenchi."
json_prompt = "Rispondi solo con un array JSON valido di 24 oggetti. Ogni oggetto ha le chiavi id (intero), nome (stringa), citta (stringa), punteggio (intero da 1 a 100), tag (array di 2 stringhe brevi). Nessun testo prima o dopo il JSON."
for rep in range(REPS):
    results.append(rec("prose", rep, post([{"role": "user", "content": prose_prompt}], 1024)))
    results.append(rec("json", rep, post([{"role": "user", "content": json_prompt}], 1024)))

doc16 = make_doc(1800)
doc64 = make_doc(7200)
for kind, doc in (("prefill_16k", doc16), ("prefill_64k", doc64)):
    results.append(rec(kind, 0, post([{"role": "user", "content": doc + "\n\nQuante righe ha il documento? Rispondi solo con il numero."}], 16)))

for r in results:
    print(r["kind"], r["rep"], "http", r["http"], "tps", r["tps"], "pp", r["pp_s"],
          "ptok", r["prompt_tokens"], "ctok", r["completion_tokens"],
          "json_ok", r.get("json_valid"), "items", r.get("json_items"), "err", (r["err"] or "")[:80], flush=True)

json.dump({"base": BASE, "model": MODEL, "reps": REPS, "results": results},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SAVED", OUT)
