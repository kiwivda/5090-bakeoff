#!/usr/bin/env python3
"""Batteria tool-call per confrontare modelli serviti su API OpenAI-compatibile.
Uso: python toolcall_eval.py BASE_URL MODEL OUT_JSON
Esempio: http://HOST:PORT deepseek41 out.json
Controlla: nome funzione, argomenti richiesti (normalizzati), chiamate parallele, casi 'non chiamare'."""
import json, os, re, sys, time, urllib.request, urllib.error

BASE = (sys.argv[1].rstrip("/") if len(sys.argv) > 1 else os.environ.get("LLM_BASE"))
if not BASE:
    sys.exit("uso: toolcall_eval.py BASE_URL MODEL OUT_JSON (oppure env LLM_BASE)")
MODEL = sys.argv[2] if len(sys.argv) > 2 else "deepseek41"
OUT = sys.argv[3] if len(sys.argv) > 3 else "toolcall_results.json"

TOOLS = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Meteo attuale di una città",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "Nome della città"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}},
            "required": ["city", "unit"]}}},
    {"type": "function", "function": {
        "name": "search_library",
        "description": "Cerca un titolo nella libreria multimediale",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"},
            "library": {"type": "string", "enum": ["Movies", "TV-Series"]}},
            "required": ["query", "library"]}}},
    {"type": "function", "function": {
        "name": "create_calendar_event",
        "description": "Crea un evento in calendario",
        "parameters": {"type": "object", "properties": {
            "title": {"type": "string"},
            "date": {"type": "string", "description": "AAAA-MM-GG"},
            "time": {"type": "string", "description": "HH:MM 24h"},
            "duration_min": {"type": "integer"}},
            "required": ["title", "date", "time", "duration_min"]}}},
    {"type": "function", "function": {
        "name": "play_music",
        "description": "Riproduce un brano musicale",
        "parameters": {"type": "object", "properties": {
            "artist": {"type": "string"},
            "title": {"type": "string"},
            "shuffle": {"type": "boolean"}},
            "required": ["artist", "title", "shuffle"]}}},
    {"type": "function", "function": {
        "name": "send_email",
        "description": "Invia una email",
        "parameters": {"type": "object", "properties": {
            "to": {"type": "string"},
            "subject": {"type": "string"},
            "body": {"type": "string"}},
            "required": ["to", "subject", "body"]}}},
]

SYSTEM = "Sei un assistente che può chiamare strumenti. Usa gli strumenti quando servono; non inventare risultati."


def norm(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        return v.strip().strip(".,;:!").lower()
    return v


def call(msg_list, tools=True, max_tokens=700):
    payload = {"model": MODEL, "messages": msg_list, "max_tokens": max_tokens, "temperature": 0}
    if tools:
        payload["tools"] = TOOLS
        payload["tool_choice"] = "auto"
    req = urllib.request.Request(BASE + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        return {"ok": True, "d": d, "secs": round(time.time() - t0, 1)}
    except urllib.error.HTTPError as e:
        return {"ok": False, "err": f"HTTP {e.code}: {e.read().decode('utf-8','replace')[:300]}", "secs": round(time.time() - t0, 1)}
    except Exception as e:
        return {"ok": False, "err": repr(e)[:300], "secs": round(time.time() - t0, 1)}


def get_tool_calls(d):
    """Estrae tool calls da message.tool_calls (standard) o da fallback testuale."""
    ch = d["choices"][0]
    msg = ch.get("message") or {}
    tcs = msg.get("tool_calls") or []
    out = []
    for tc in tcs:
        fn = tc.get("function") or {}
        name = fn.get("name") or tc.get("name")
        args = fn.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {"__raw__": args}
        elif args is None and isinstance(tc.get("arguments"), str):
            try:
                args = json.loads(tc["arguments"])
            except Exception:
                args = {"__raw__": tc["arguments"]}
        out.append({"name": name, "args": args or {}})
    return out, msg, ch


def args_match(got, exp, checks):
    """checks: dict field -> 'exact' | 'contains' | 'bool'"""
    errs = []
    for k, mode in checks.items():
        if k not in (got or {}):
            errs.append(f"manca {k}")
            continue
        g, e = norm(got[k]), norm(exp[k])
        if mode == "contains":
            if str(e) not in str(g):
                errs.append(f"{k}: {got[k]!r} non contiene {exp[k]!r}")
        elif mode == "bool":
            if bool(g) != bool(e):
                errs.append(f"{k}: {got[k]!r} != {exp[k]!r}")
        else:
            if g != e:
                errs.append(f"{k}: {got[k]!r} != {exp[k]!r}")
    return errs


CASES = [
    {"id": "1_weather", "kind": "call",
     "prompt": "Che tempo fa ad Aosta? Usa i gradi Celsius.",
     "expect": [{"name": "get_weather", "args": {"city": "Aosta", "unit": "celsius"},
                 "checks": {"city": "contains", "unit": "exact"}}]},
    {"id": "2_library", "kind": "call",
     "prompt": "Cerca il film Alien nella libreria dei film.",
     "expect": [{"name": "search_library", "args": {"query": "Alien", "library": "Movies"},
                 "checks": {"query": "contains", "library": "exact"}}]},
    {"id": "3_calendar", "kind": "call",
     "prompt": "Segnami in calendario 'Riunione progetto' il 20 dicembre 2026 alle 15:30, dura 45 minuti.",
     "expect": [{"name": "create_calendar_event",
                 "args": {"title": "Riunione progetto", "date": "2026-12-20", "time": "15:30", "duration_min": 45},
                 "checks": {"title": "contains", "date": "exact", "time": "exact", "duration_min": "exact"}}]},
    {"id": "4_music", "kind": "call",
     "prompt": "Metti su Bohemian Rhapsody dei Queen con lo shuffle attivo.",
     "expect": [{"name": "play_music", "args": {"artist": "Queen", "title": "Bohemian Rhapsody", "shuffle": True},
                 "checks": {"artist": "contains", "title": "contains", "shuffle": "bool"}}]},
    {"id": "5_email", "kind": "call",
     "prompt": "Manda una mail a marco.rossi@example.com con oggetto 'Cena sabato' e testo 'Ci vediamo sabato alle 20, confermi?'.",
     "expect": [{"name": "send_email",
                 "args": {"to": "marco.rossi@example.com", "subject": "Cena sabato", "body": "Ci vediamo sabato alle 20, confermi?"},
                 "checks": {"to": "exact", "subject": "contains", "body": "contains"}}]},
    {"id": "6_parallel", "kind": "call",
     "prompt": "Che tempo fa ad Aosta e a Milano? Entrambi in gradi Celsius.",
     "expect": [{"name": "get_weather", "args": {"city": "Aosta", "unit": "celsius"}, "checks": {"city": "contains", "unit": "exact"}},
                {"name": "get_weather", "args": {"city": "Milano", "unit": "celsius"}, "checks": {"city": "contains", "unit": "exact"}}]},
    {"id": "7_no_call_knowledge", "kind": "no_call",
     "prompt": "Chi ha diretto il film Alien del 1979? Rispondi in una frase.",
     "must_contain": ["scott"]},
    {"id": "8_no_call_math", "kind": "no_call",
     "prompt": "Quanto fa 17 per 23? Rispondi solo con il numero.",
     "must_contain": ["391"]},
    {"id": "9_tool_then_answer", "kind": "followup",
     "prompt": "Che tempo fa ad Aosta? Usa i gradi Celsius.",
     "tool_result_object": {"city": "Aosta", "temp_c": 4, "condition": "nebbia"},
     "must_contain": ["4", "nebbia"]},
]


def run_case(c):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": c["prompt"]}]
    r = call(msgs, max_tokens=800)
    rec = {"id": c["id"], "kind": c["kind"], "secs": r.get("secs")}
    if not r["ok"]:
        rec.update(ok=False, note=r["err"])
        return rec
    d = r["d"]
    tcs, msg, ch = get_tool_calls(d)
    rec["tool_calls"] = tcs
    rec["content"] = (msg.get("content") or "")[:400]
    rec["reasoning"] = (msg.get("reasoning_content") or "")[:200]
    rec["finish"] = ch.get("finish_reason")
    rec["usage"] = d.get("usage")
    rec["timings"] = d.get("timings")
    if c["kind"] == "call":
        errs = []
        expected = c["expect"]
        if len(tcs) != len(expected):
            errs.append(f"attese {len(expected)} tool calls, ricevute {len(tcs)}")
        used = [False] * len(tcs)
        for e in expected:
            found = False
            for i, tc in enumerate(tcs):
                if used[i]:
                    continue
                if tc["name"] != e["name"]:
                    continue
                ae = args_match(tc["args"], e["args"], e["checks"])
                if not ae:
                    used[i] = True
                    found = True
                    break
            if not found:
                names = [t["name"] for t in tcs]
                cand = [t for t in tcs if t["name"] == e["name"]]
                if cand:
                    ae = args_match(cand[0]["args"], e["args"], e["checks"])
                    errs.append(f"{e['name']} argomenti errati: {ae} (got {cand[0]['args']})")
                else:
                    errs.append(f"manca {e['name']} (ricevute: {names})")
        rec.update(ok=len(errs) == 0, errs=errs)
    elif c["kind"] == "no_call":
        text = ((msg.get("content") or "") + " " + (msg.get("reasoning_content") or "")).lower()
        errs = []
        if tcs:
            errs.append(f"non doveva chiamare strumenti, ha chiamato {[t['name'] for t in tcs]}")
        for s in c["must_contain"]:
            if s.lower() not in text:
                errs.append(f"contenuto mancante: {s!r}")
        rec.update(ok=len(errs) == 0, errs=errs)
    elif c["kind"] == "followup":
        if not tcs:
            rec.update(ok=False, errs=["prima chiamata: nessun tool call"])
            return rec
        tc0 = tcs[0]
        msgs2 = msgs + [
            {"role": "assistant", "content": None,
             "tool_calls": [{"id": "call_1", "type": "function",
                             "function": {"name": tc0["name"], "arguments": json.dumps(tc0["args"], ensure_ascii=False)}}]},
            {"role": "tool", "tool_call_id": "call_1", "content": json.dumps(c["tool_result_object"], ensure_ascii=False)},
        ]
        r2 = call(msgs2, max_tokens=500)
        if not r2["ok"]:
            rec.update(ok=False, errs=[r2.get("err", "errore")])
            return rec
        tcs2, msg2, ch2 = get_tool_calls(r2["d"])
        txt = ((msg2.get("content") or "") + " " + (msg2.get("reasoning_content") or "")).lower()
        errs = []
        if tcs2:
            errs.append(f"secondo giro: altra chiamata {[t['name'] for t in tcs2]}")
        for s in c["must_contain"]:
            if s.lower() not in txt:
                errs.append(f"risposta senza {s!r}")
        rec["followup_content"] = (msg2.get("content") or "")[:300]
        rec["followup_secs"] = r2.get("secs")
        rec.update(ok=len(errs) == 0, errs=errs)
    return rec


def main():
    results = []
    for c in CASES:
        rec = run_case(c)
        results.append(rec)
        st = "PASS" if rec.get("ok") else "FAIL"
        print(f"{st} {c['id']} ({rec.get('secs')}s) tcs={[(t['name'], t['args']) for t in rec.get('tool_calls', [])]} errs={rec.get('errs')}", flush=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump({"base": BASE, "model": MODEL, "results": results}, f, ensure_ascii=False, indent=1)
    passed = sum(1 for r in results if r.get("ok"))
    print(f"TOTALE {passed}/{len(results)} -> {OUT}", flush=True)


if __name__ == "__main__":
    main()
