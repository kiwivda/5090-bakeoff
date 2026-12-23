#!/usr/bin/env python3
"""Test API Basalt 0.11: tool_choice required/auto, streaming tool call, tool call troncata, JSON ragionato.
Uso: python api_tests_b11.py BASE MODEL OUT.json
"""
import json, sys, time, urllib.request, urllib.error

BASE = sys.argv[1].rstrip("/")
MODEL = sys.argv[2]
OUT = sys.argv[3]

TOOLS = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Meteo attuale di una città",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string"},
            "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}},
            "required": ["city", "unit"]}}},
    {"type": "function", "function": {
        "name": "search_library",
        "description": "Cerca un titolo nella libreria multimediale",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string"},
            "library": {"type": "string", "enum": ["Movies", "TV-Series"]}},
            "required": ["query", "library"]}}},
]


def post(payload, timeout=300, stream=False):
    req = urllib.request.Request(BASE + "/v1/chat/completions", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if not stream:
                body = json.loads(r.read().decode("utf-8", "replace"))
                return {"http": r.status, "elapsed_s": round(time.time() - t0, 3), "body": body}
            raw = r.read().decode("utf-8", "replace")
            return {"http": r.status, "elapsed_s": round(time.time() - t0, 3), "raw": raw}
    except urllib.error.HTTPError as e:
        return {"http": e.code, "elapsed_s": round(time.time() - t0, 3), "err": e.read().decode("utf-8", "replace")[:500]}


results = {}

# 1 tool_choice required on a request that normally needs no tool
p = {"model": MODEL, "messages": [{"role": "user", "content": "Ciao, come stai? Rispondi brevemente."}],
     "tools": TOOLS, "tool_choice": "required", "max_tokens": 300, "temperature": 0, "reasoning_effort": "low"}
r = post(p)
b = r.get("body") or {}
ch = (b.get("choices") or [{}])[0]
msg = ch.get("message") or {}
tc = msg.get("tool_calls") or []
results["tool_choice_required"] = {"http": r["http"], "elapsed_s": r["elapsed_s"], "finish": ch.get("finish_reason"),
                                   "content": (msg.get("content") or "")[:200],
                                   "n_tool_calls": len(tc),
                                   "tool_names": [x.get("function", {}).get("name") for x in tc],
                                   "tool_args": [x.get("function", {}).get("arguments") for x in tc],
                                   "usage": b.get("usage")}

# 2 same prompt auto
p2 = dict(p); p2["tool_choice"] = "auto"
r2 = post(p2)
b2 = r2.get("body") or {}; ch2 = (b2.get("choices") or [{}])[0]; msg2 = ch2.get("message") or {}
results["tool_choice_auto"] = {"http": r2["http"], "finish": ch2.get("finish_reason"),
                               "n_tool_calls": len(msg2.get("tool_calls") or []),
                               "content": (msg2.get("content") or "")[:200]}

# 3 streaming tool call
p3 = {"model": MODEL, "messages": [{"role": "user", "content": "Che tempo fa a Milano? Usa il tool get_weather."}],
      "tools": TOOLS, "tool_choice": "auto", "max_tokens": 300, "temperature": 0,
      "reasoning_effort": "low", "stream": True}
t0 = time.time()
r3 = post(p3, stream=True)
events = []
first_tool_delta_s = None
assembled = {}
for line in (r3.get("raw") or "").splitlines():
    if not line.startswith("data:"):
        continue
    data = line[5:].strip()
    if data == "[DONE]":
        break
    try:
        j = json.loads(data)
    except Exception:
        continue
    events.append(j)
    for c in (j.get("choices") or []):
        delta = c.get("delta") or {}
        tcs = delta.get("tool_calls") or []
        if tcs and first_tool_delta_s is None:
            first_tool_delta_s = round(time.time() - t0, 3)
        for t in tcs:
            idx = t.get("index", 0)
            e = assembled.setdefault(idx, {"id": None, "name": None, "arguments": ""})
            if t.get("id"):
                e["id"] = t["id"]
            fn = t.get("function") or {}
            if fn.get("name"):
                e["name"] = fn["name"]
            if fn.get("arguments"):
                e["arguments"] += fn["arguments"]
results["tool_stream"] = {"http": r3["http"], "elapsed_s": r3["elapsed_s"], "n_events": len(events),
                          "first_tool_delta_s": first_tool_delta_s,
                          "assembled": list(assembled.values()),
                          "raw_head": (r3.get("raw") or "")[:600], "err": r3.get("err")}

# 4 truncated tool call
p4 = {"model": MODEL, "messages": [{"role": "user", "content": "Che tempo fa a Milano? Usa get_weather."}],
      "tools": TOOLS, "tool_choice": "auto", "max_tokens": 25, "temperature": 0, "reasoning_effort": "low"}
r4 = post(p4); b4 = r4.get("body") or {}; ch4 = (b4.get("choices") or [{}])[0]; msg4 = ch4.get("message") or {}
results["tool_truncated"] = {"http": r4["http"], "finish": ch4.get("finish_reason"),
                             "n_tool_calls": len(msg4.get("tool_calls") or []),
                             "content": (msg4.get("content") or "")[:300],
                             "content_len": len(msg4.get("content") or "")}

# 5 JSON reasoned first
p5 = {"model": MODEL, "messages": [{"role": "user", "content": "Rispondi solo con un oggetto JSON valido con chiavi nome (stringa), eta (intero), citta (stringa)."}],
      "max_tokens": 600, "temperature": 0, "reasoning_effort": "high"}
r5 = post(p5); b5 = r5.get("body") or {}; ch5 = (b5.get("choices") or [{}])[0]; msg5 = ch5.get("message") or {}
content = msg5.get("content") or ""
try:
    parsed = json.loads(content.strip()); valid = True
except Exception as e:
    valid = False; parsed = str(e)
results["json_reasoned"] = {"http": r5["http"], "finish": ch5.get("finish_reason"), "elapsed_s": r5["elapsed_s"],
                            "reasoning_len": len(msg5.get("reasoning_content") or ""), "content_len": len(content),
                            "valid": valid, "content": content[:300], "usage": b5.get("usage"),
                            "timings": {k: (b5.get("timings") or {}).get(k) for k in ("predicted_per_second", "prompt_per_second")}}

json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("http", "elapsed_s", "n_tool_calls", "tool_names", "json_valid", "valid", "first_tool_delta_s", "n_events", "finish", "reasoning_len")} for k, v in results.items()}, ensure_ascii=False, indent=1))
print("SAVED", OUT)
