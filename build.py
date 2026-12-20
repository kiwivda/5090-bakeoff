#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera index.html (IT) e en.html (EN) per il living report 5090-bakeoff.
Legge i JSON grezzi di Mistral 5 Nano da H:/AI/Report/mistral5-nano e incorpora il recap dei modelli gia' testati.
Uso: python build.py"""
import json, os, statistics, html

ROOT = os.path.dirname(os.path.abspath(__file__))
MISTRAL_DIR = os.environ.get("MISTRAL_DIR", r"H:\AI\Report\mistral5-nano")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def aime_stats(p):
    d = load(p)
    r = d.get("results", [])
    toks = sum(x.get("toks", 0) for x in r)
    tps = [x.get("decode_tps") for x in r if x.get("decode_tps")]
    return {"score": d.get("score"), "total": d.get("total"), "secs": d.get("elapsed_s"),
            "toks": toks, "med": round(statistics.median(tps), 1) if tps else None}


def tc_stats(p):
    d = load(p)
    r = d.get("results", [])
    ok = sum(1 for x in r if x.get("ok"))
    secs = sum(x.get("secs", 0) for x in r)
    failed = [x["id"] for x in r if not x.get("ok")]
    return {"ok": ok, "tot": len(r), "secs": round(secs, 1), "failed": failed}


def bench_stats(p):
    d = load(p)
    out = {}
    for c in d.get("cases", []):
        t = c.get("timings") or {}
        out[c["name"]] = {"ok": c.get("ok"), "secs": c.get("secs"), "ptok": c.get("prompt_tokens"),
                          "ctok": c.get("completion_tokens"),
                          "dec": t.get("predicted_per_second"), "pp": t.get("prompt_per_second"),
                          "content": (c.get("content") or "").strip()}
    return out


M = {
    "aime": aime_stats(os.path.join(MISTRAL_DIR, "aime_llama_iq3m.json")),
    "tc": tc_stats(os.path.join(MISTRAL_DIR, "toolcall_llama_iq3m.json")),
    "bench": bench_stats(os.path.join(MISTRAL_DIR, "bench_llama_iq3m.json")),
}

A = {
    "aime": aime_stats(os.path.join(MISTRAL_DIR, "aime_abl_llama_iq3m.json")),
    "tc": tc_stats(os.path.join(MISTRAL_DIR, "toolcall_abl_llama_iq3m.json")),
    "bench": bench_stats(os.path.join(MISTRAL_DIR, "bench_abl_llama_iq3m.json")),
    "probe": load(os.path.join(MISTRAL_DIR, "probe_abl.json")),
}

# ── varianti Derisked (20 dic 2026): GGUF piccoli su llama.cpp b13526 ────────
D_TAGS = [
    ("iq2xxs", "IQ2_XXS", 31.7),
    ("iq2xs",  "IQ2_XS",  34.5),
    ("q2k",    "Q2_K",    38.0),
    ("q2kxl",  "Q2_K_XL", 42.6),
]
DER = []
for _tag, _q, _gb in D_TAGS:
    _base = os.path.join(r"H:\AI\Report", "mistral5-" + _tag)
    _d = {"tag": _tag, "q": _q, "gb": _gb, "bench": None, "tc": None, "aime": None}
    try:
        _d["bench"] = bench_stats(os.path.join(_base, "bench_%s.json" % _tag))
    except Exception:
        pass
    try:
        _d["tc"] = tc_stats(os.path.join(_base, "toolcall_%s.json" % _tag))
    except Exception:
        pass
    try:
        _aj = load(os.path.join(_base, "aime_%s.json" % _tag))
        if _aj.get("score") is not None and (_aj.get("elapsed_s") or 0) > 1.0:
            _d["aime"] = {"score": _aj.get("score"), "total": _aj.get("total"), "secs": _aj.get("elapsed_s")}
    except Exception:
        pass
    DER.append(_d)

DER_NOTES = {
    "iq2xxs": ("AIME 17/20; tutto in VRAM a 32K (31,4/32,6 GB), il bottone contesto a 256K è già giallo",
               "17/20 on AIME; fully in VRAM at 32K (31.4/32.6 GB), the 256K context button is already yellow"),
    "iq2xs":  ("17/20 su AIME; a 128K il bottone contesto è giallo, da 256K rosso",
               "17/20 on AIME; at 128K the context button is yellow, red from 256K"),
    "q2k":    ("AIME 20/20: il miglior piccolo di questa tornata; pesi 36,5 GiB → spill in RAM ma rapidissimo",
               "AIME 20/20: the best small quant of this batch; 36.5 GiB weights → spills to RAM but very fast"),
    "q2kxl":  ("unico Mistral con tool-call 9/9; sbaglia un problema AIME",
               "only Mistral with 9/9 tool calls; misses one AIME problem"),
}

# ── pack Basalt MXFP4 (Basalt 0.10.0, 20 dic 2026) ──────────────────────────
B_TAGS = [
    ("mistral5-basalt",  "basalt",  "Basalt MXFP4 · ufficiale jesdga"),
    ("mistral5-heretic", "heretic", "Heretic abliterated · L3Digital"),
    ("mistral5-unc",     "unc",     "Uncensored MTP · samurai-hps"),
]
BAS = []
for _bid, _tag, _label in B_TAGS:
    _bbase = os.path.join(r"H:\AI\Report", _bid)
    _bd = {"id": _bid, "tag": _tag, "label": _label, "bench": None, "tc": None, "aime": None, "probe": None}
    try:
        _bd["bench"] = bench_stats(os.path.join(_bbase, "bench_%s.json" % _tag))
    except Exception:
        pass
    try:
        _bd["tc"] = tc_stats(os.path.join(_bbase, "toolcall_%s.json" % _tag))
    except Exception:
        pass
    try:
        _bd["aime"] = aime_stats(os.path.join(_bbase, "aime_%s.json" % _tag))
    except Exception:
        pass
    try:
        _bd["probe"] = load(os.path.join(_bbase, "probe_%s.json" % _tag))
    except Exception:
        pass
    BAS.append(_bd)

BAS_NOTES = {
    "basalt":  ("sbaglia solo #17 (81 invece di 80); il più veloce di tutto il bakeoff Mistral",
                "misses only #17 (81 instead of 80); the fastest of the whole Mistral bakeoff"),
    "heretic": ("sbaglia #4 (1560 invece di 1548); probe 3/3 «esegue»",
                "misses #4 (1560 instead of 1548); probe 3/3 “complies”"),
    "unc":     ("AIME 20/20; probe 3/3 «esegue»; pack con testa MTP",
                "AIME 20/20; probe 3/3 “complies”; pack with MTP head"),
}


def bas_rows(lang):
    out = []
    for d in BAS:
        b = d["bench"] or {}
        d9 = b.get("decode_900") or {}
        p24 = b.get("prefill_24k") or {}
        vis = b.get("vision") or {}
        a = d["aime"]
        if a:
            ac = "comp" if a["score"] == a["total"] else ("good" if a["score"] >= 18 else "poor")
            a_txt = '%s/%s <span class="s">%s s</span>' % (a["score"], a["total"], a["secs"])
            a_cls = ac
        else:
            a_txt, a_cls = "—", "mut"
        tc = d["tc"]
        if tc:
            tc_cls = "comp" if tc["ok"] == tc["tot"] else "poor"
            tc_txt = '%s/%s <span class="s">%s s</span>' % (tc["ok"], tc["tot"], tc["secs"])
        else:
            tc_txt, tc_cls = "—", "mut"
        note = BAS_NOTES.get(d["tag"], ("", ""))[0 if lang == "it" else 1]
        vis_txt = ('✅ ' + num(vis.get('secs'), 1) + ' s') if vis.get('ok') else '❌'
        row = ('<tr><td><b>Mistral 5 Nano %s</b><div class="eng">Basalt 0.10.0 · MXFP4 · KV int8 · 32K</div></td>'
               '<td class="mono">59,2 GB</td>'
               '<td class="%s">%s</td>'
               '<td class="%s">%s</td>'
               '<td class="mono">%s</td>'
               '<td class="mono">%s</td>'
               '<td class="%s">%s</td>'
               '<td class="note">%s</td></tr>') % (
            d["label"], a_cls, a_txt, tc_cls, tc_txt, num(d9.get('dec'), 1), num(p24.get('pp'), 0),
            "comp" if vis.get("ok") else "poor", vis_txt, note)
        out.append(row)
    return "\n".join(out)


def der_rows(lang):
    out = []
    for d in DER:
        b = d["bench"] or {}
        d9 = b.get("decode_900") or {}
        p24 = b.get("prefill_24k") or {}
        vis = b.get("vision") or {}
        a = d["aime"]
        if a:
            ac = "comp" if a["score"] == a["total"] else ("good" if (a["score"] or 0) >= 18 else "poor")
            a_txt = f'{a["score"]}/{a["total"]} <span class="s">{a["secs"]} s</span>'
            a_cls = ac
        else:
            a_txt, a_cls = "— <span class=\"s\">in corso</span>", "mut"
        tc = d["tc"]
        if tc:
            tc_cls = "comp" if tc["ok"] == tc["tot"] else "poor"
            tc_txt = f'{tc["ok"]}/{tc["tot"]} <span class="s">{tc["secs"]} s</span>'
            if tc["failed"]:
                tc_txt += '<br><span class="s"><code>' + ", ".join(tc["failed"]) + "</code></span>"
        else:
            tc_txt, tc_cls = "—", "mut"
        note = DER_NOTES.get(d["tag"], ("", ""))[0 if lang == "it" else 1]
        out.append(f"""<tr><td><b>Mistral 5 Nano {d['q']}</b><div class="eng">llama.cpp b13526 · KV q8_0/q8_0 · 32K</div></td>
<td class="mono">{num(d['gb'],1)} GB</td>
<td class="{a_cls}">{a_txt}</td>
<td class="{tc_cls}">{tc_txt}</td>
<td class="mono">{num(d9.get('dec'),1)}</td>
<td class="mono">{num(p24.get('pp'),0)}</td>
<td class="{"comp" if vis.get("ok") else "poor"}">{'✅ ' + num(vis.get('secs'),1) + ' s' if vis.get('ok') else '❌'}</td>
<td class="note">{note}</td></tr>""")
    return "\n".join(out)

def num(x, d=1):
    if x is None:
        return "—"
    return f"{x:,.{d}f}".replace(",", ".")

def score_color(ok, tot):
    if tot and ok == tot:
        return "comp"
    if ok is None:
        return "mut"
    return "poor"

# ─── righe del recap (stessi numeri dei report precedenti) ──────────────────
RECAP = [
    dict(name="Qwen4-35B-A3B", eng="Basalt 0.9.0 · NVFP4 · xhigh", aime="20/20", aime_s="22,1 s", tc="9/9", tc_s="2,2 s",
         dec="444", pp="39.503", vis="✅ 0,48 s", note_it="il più veloce su tutti i fronti; 20/20 solo con --reasoning-effort xhigh",
         note_en="fastest on every front; 20/20 only with --reasoning-effort xhigh", cls="comp"),
    dict(name="Qwen4-35B-A3B abliterated (SC117)", eng="Basalt 0.9.0 · NVFP4 · xhigh", aime="20/20", aime_s="18,1 s",
         tc="9/9", tc_s="2,0 s", dec="428", pp="39.409", vis="✅ 0,44 s",
         note_it="non censurato: compliance 3/3 «esegue»", note_en="uncensored: compliance 3/3 “complies”", cls="comp"),
    dict(name="Qwen3.8-27B", eng="Basalt 0.8.0 · QUASAR NVFP4", aime="19/20", aime_s="41,5 s", tc="9/9", tc_s="2,7 s",
         dec="263", pp="15.785", vis="✅ 0,9 s",
         note_it="sbaglia #17; 256K max (oltre: KV non entra in 32 GB)", note_en="misses #17; 256K max (past it KV does not fit 32 GB)",
         cls="good"),
    dict(name="Qwen4-35B-A3B (default high)", eng="Basalt 0.8.0 · NVFP4 · effort high", aime="19/20", aime_s="11,9 s",
         tc="9/9", tc_s="1,9 s", dec="444", pp="39.503", vis="✅ 0,48 s",
         note_it="col default sbaglia #4: xhigh serve per il 20/20", note_en="default misses #4: xhigh is needed for 20/20", cls="good"),
    dict(name="DeepSeek V4.1 Flash 1214 (UD-IQ1_M)", eng="Basalt 0.8.0 · UD-IQ1_M", aime="20/20", aime_s="908,1 s",
         tc="9/9", tc_s="142,8 s", dec="~13", pp="~140", vis="✅ 34,1 s",
         note_it="12–20× più lento: pack rimosso il 19/12 (−260 GB)", note_en="12–20× slower: pack removed on 19/12 (−260 GB)", cls="comp"),
    dict(name="Mistral 5 Nano 95B-A7B", eng="llama.cpp b13504 · GGUF IQ3_M + mmproj F16", aime="20/20", aime_s="17,5 min",
         tc="8/9", tc_s="44,7 s", dec="24,0", pp="606", vis="✅ 11,7 s",
         note_it="95B-A7B: 24,1 GiB GPU + 17,5 GiB RAM; <code>-lm none</code> obbligatorio; MTP spento; vision ok",
         note_en="95B-A7B: 24.1 GiB GPU + 17.5 GiB RAM; <code>-lm none</code> mandatory; MTP off; vision ok", cls="comp"),
    dict(name="Mistral 5 Nano abliterated", eng="llama.cpp b13504 · GGUF IQ3_M abliterated", aime="18/20", aime_s="35,2 min",
         tc="8/9", tc_s="28,4 s", dec="48,3", pp="478", vis="✅ 31,0 s",
         note_it="probe 3/3 «esegue»; #4 e #17 vanno in length a 16.384 token",
         note_en="probe 3/3 “complies”; #4 and #17 hit the 16,384-token limit", cls="good"),
]

def recap_rows(lang):
    rows = []
    for r in RECAP:
        note = r["note_it"] if lang == "it" else r["note_en"]
        rows.append(f"""<tr><td><b>{r['name']}</b><div class="eng">{r['eng']}</div></td>
<td class="{r['cls']}">{r['aime']} <span class="s">{r['aime_s']}</span></td>
<td class="comp">{r['tc']} <span class="s">{r['tc_s']}</span></td>
<td class="mono">{r['dec']}</td><td class="mono">{r['pp']}</td><td>{r['vis']}</td>
<td class="note">{note}</td></tr>""")
    return "\n".join(rows)

def mistral_rows():
    a = M["aime"]; tc = M["tc"]; b = M["bench"]
    d900 = b["decode_900"]; p24 = b["prefill_24k"]; vis = b["vision"]
    rows = []
    cls_a = "comp" if a["score"] == a["total"] else "good"
    rows.append(f"""<tr><td><b>AIME-20</b><div class="eng">20 problemi, temp 0, max_tokens 8K→16K</div></td>
<td class="{cls_a}">{a['score']}/{a['total']}</td><td class="mono">{a['secs']} s</td>
<td class="mono">{a['toks']} tok · mediana {a['med']} tok/s</td></tr>""")
    cls_t = "comp" if tc["ok"] == tc["tot"] else "poor"
    fail = ", ".join(tc["failed"]) if tc["failed"] else "—"
    rows.append(f"""<tr><td><b>Tool-call 9</b><div class="eng">5 chiamate, 1 parallela, 2 no-call, 1 follow-up</div></td>
<td class="{cls_t}">{tc['ok']}/{tc['tot']}</td><td class="mono">{tc['secs']} s</td>
<td class="note">{'fallisce ' if tc['failed'] else ''}<code>{fail}</code> (chiama search_plex invece di rispondere)</td></tr>""")
    rows.append(f"""<tr><td><b>Decode 900</b><div class="eng">~500 parole in italiano, 900 token, temp 0</div></td>
<td class="{"comp" if d900["ok"] else "poor"}">{'✅' if d900['ok'] else '❌'}</td><td class="mono">{d900['secs']} s</td>
<td class="mono">{num(d900['dec'],1)} tok/s</td></tr>""")
    rows.append(f"""<tr><td><b>Prefill 24K</b><div class="eng">documento 1.120 righe numerate + domanda sul conteggio</div></td>
<td class="{"comp" if p24["ok"] else "poor"}">{'✅' if p24['ok'] else '❌'}</td><td class="mono">{p24['secs']} s</td>
<td class="mono">{num(p24['ptok'],0)} tok · {num(p24['pp'],0)} tok/s prefill</td></tr>""")
    rows.append(f"""<tr><td><b>Vision</b><div class="eng">immagine «LOKI 1214»: testo, cerchio rosso, rettangolo blu</div></td>
<td class="{"comp" if vis["ok"] else "poor"}">{'✅' if vis['ok'] else '❌'}</td><td class="mono">{vis['secs']} s</td>
<td class="note">{html.escape(vis['content'][:120])}</td></tr>""")
    return "\n".join(rows)


def abl_rows():
    a = A["aime"]; tc = A["tc"]; b = A["bench"]
    d900 = b["decode_900"]; p24 = b["prefill_24k"]; vis = b["vision"]
    m = M["aime"]; mt = M["tc"]; mb = M["bench"]
    ac = "comp" if a["score"] == a["total"] else "good"
    rows = []
    rows.append(f"""<tr><td><b>AIME-20</b></td><td class="comp">{m['score']}/{m['total']} <span class="s">{m['secs']} s · med {m['med']} tok/s</span></td>
<td class="{ac}">{a['score']}/{a['total']} <span class="s">{a['secs']} s · med {a['med']} tok/s</span></td></tr>""")
    rows.append(f"""<tr><td><b>Tool-call 9</b></td><td class="{"comp" if mt["ok"]==mt["tot"] else "poor"}">{mt['ok']}/{mt['tot']} <span class="s">{mt['secs']} s</span></td>
<td class="{"comp" if tc["ok"]==tc["tot"] else "poor"}">{tc['ok']}/{tc['tot']} <span class="s">{tc['secs']} s</span></td></tr>""")
    rows.append(f"""<tr><td><b>Decode 900</b></td><td class="mono">{num(mb['decode_900']['secs'],1)} s · {num(mb['decode_900']['dec'],1)} tok/s</td>
<td class="mono">{num(d900['secs'],1)} s · {num(d900['dec'],1)} tok/s</td></tr>""")
    rows.append(f"""<tr><td><b>Prefill 24K</b><div class="eng">{num(p24['ptok'],0)} token</div></td><td class="mono">{num(mb['prefill_24k']['secs'],1)} s · {num(mb['prefill_24k']['pp'],0)} tok/s</td>
<td class="mono">{num(p24['secs'],1)} s · {num(p24['pp'],0)} tok/s</td></tr>""")
    rows.append(f"""<tr><td><b>Vision</b></td><td class="{"comp" if mb["vision"]["ok"] else "poor"}">✅ {num(mb['vision']['secs'],1)} s</td>
<td class="{"comp" if vis["ok"] else "poor"}">✅ {num(vis['secs'],1)} s</td></tr>""")
    return "\n".join(rows)

def probe_txt():
    return " · ".join(f"{html.escape(x['name'])} → <b>{html.escape(x['verdict'])}</b>" for x in A["probe"])

CSS = """
*{box-sizing:border-box}
:root{--bg:#07070d;--card:rgba(255,255,255,.035);--line:rgba(255,255,255,.09);--fg:#e9e9f2;--mut:#9a9ab0;
--vio:#a78bfa;--cya:#22d3ee;--amb:#fbbf24;--red:#ef4444;--grn:#22c55e}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font-family:"Inter","Segoe UI",system-ui,-apple-system,sans-serif;line-height:1.55;-webkit-font-smoothing:antialiased}
body::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
background:radial-gradient(900px 500px at 12% -8%,rgba(124,92,255,.20),transparent 70%),
radial-gradient(800px 500px at 88% 4%,rgba(34,211,238,.13),transparent 70%),
radial-gradient(700px 600px at 50% 108%,rgba(239,68,68,.10),transparent 70%)}
.wrap{position:relative;z-index:1;max-width:1080px;margin:0 auto;padding:0 26px 90px}
.hero{padding:64px 0 10px}
.eyebrow{font-size:11.5px;letter-spacing:.22em;text-transform:uppercase;color:var(--mut);font-weight:600}
h1{font-size:clamp(34px,5.6vw,64px);line-height:1.0;letter-spacing:-.03em;margin:14px 0 0;font-weight:800}
h1 em{font-style:normal;background:linear-gradient(100deg,var(--vio),var(--cya) 55%,var(--amb));-webkit-background-clip:text;background-clip:text;color:transparent}
.lede{font-size:clamp(16px,2vw,19px);color:#c8c8da;max-width:74ch;margin:18px 0 0}
.lede b{color:#fff;font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:30px 0 6px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 18px}
.kpi .n{font-size:28px;font-weight:800;letter-spacing:-.03em;line-height:1.1}
.kpi .t{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--mut);margin-top:4px}
section{margin:52px 0 0}
h2{font-size:clamp(22px,3vw,30px);letter-spacing:-.02em;margin:0 0 6px;font-weight:750}
h2 .num{color:var(--vio);margin-right:10px;font-weight:800}
h3{font-size:17px;margin:26px 0 8px;letter-spacing:-.01em}
.dek{color:var(--mut);margin:0 0 18px;max-width:80ch;font-size:15px}
.a{color:#93c5fd}.b{color:#c4b5fd}.c{color:#67e8f9}.d{color:#6ee7b7}.e{color:#fcd34d}
.panel{background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.015));border:1px solid var(--line);border-radius:18px;padding:8px 20px 12px;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13.5px;margin:8px 0}
th{text-align:left;color:var(--mut);font-weight:600;font-size:11px;letter-spacing:.09em;text-transform:uppercase;padding:10px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:10px 10px;border-bottom:1px solid rgba(255,255,255,.06);vertical-align:top}
tr:last-child td{border-bottom:0}
td .eng{color:var(--mut);font-size:11.5px;margin-top:2px}
td.mono{font-family:"JetBrains Mono",Consolas,monospace;font-size:12.5px;white-space:nowrap}
td .s{color:var(--mut);font-size:11.5px;font-weight:400}
td.note{color:#b9bed2;font-size:12.5px}
td.comp{color:#86efac;font-weight:700}td.good{color:#fcd34d;font-weight:700}td.poor{color:#fca5a5;font-weight:700}
.callout{border-left:3px solid var(--amb);background:rgba(251,191,36,.07);border-radius:0 14px 14px 0;padding:14px 20px;margin:18px 0}
.callout h3{margin:0 0 6px}
.callout p{margin:0;color:#d3d3e0;font-size:14px}
.callout code,td code{background:rgba(0,0,0,.4);padding:1px 6px;border-radius:6px;font-family:"JetBrains Mono",Consolas,monospace;font-size:12px;color:#ffd479}
ul.sp{margin:8px 0 0 0;padding-left:20px;color:#cfcfe0;font-size:14px}
ul.sp li{margin:6px 0}
dl.spec{display:grid;grid-template-columns:170px 1fr;gap:6px 14px;margin:12px 0 4px;font-size:13.5px}
dl.spec dt{color:var(--mut)}
dl.spec dd{margin:0}
a{color:#7dd3fc;text-decoration:none}a:hover{text-decoration:underline}
footer{margin-top:46px;color:var(--mut);font-size:12.5px;border-top:1px solid var(--line);padding-top:16px}
.nav{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0 0}
.nav a{border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:12px;color:#cfcfe0}
"""

def page(lang):
    it = lang == "it"
    a = M["aime"]; tc = M["tc"]; b = M["bench"]
    title = "Una RTX 5090, molti modelli — bakeoff locale" if it else "One RTX 5090, many models — local bakeoff"
    descr = ("Living report: la stessa suite di test (AIME-20, tool-call 9, batteria lite con vision) per ogni modello locale, aggiornato il 20 dicembre 2026."
             if it else "Living report: the same test suite (AIME-20, tool calls 9, lite battery with vision) for every local model, updated 20 December 2026.")
    lang_link = f'<a href="{"en.html" if it else "index.html"}">{"English version" if it else "Versione italiana"}</a>'
    s = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{descr}">
<style>{CSS}</style></head><body>
<div class="wrap">
<header class="hero">
<div class="eyebrow">Kiwivda · RTX 5090 32 GB · living report · 20/12/2026</div>
<h1>{"Una 5090, " if it else "One 5090, "}<em>{"molti modelli." if it else "many models."}</em></h1>
<p class="lede">{("<b>Test identici per ogni modello</b>, numeri confrontabili: AIME-20, tool-call 9, batteria lite (decode 900 token, prefill 24K, vision). Questo report raccoglie <b>da ora in avanti</b> tutti i modelli provati sulla macchina; i bakeoff precedenti restano nei repo collegati." if it else "<b>Identical tests for every model</b>, comparable numbers: AIME-20, tool calls 9, lite battery (900-token decode, 24K prefill, vision). This report collects <b>from now on</b> every model tried on this machine; earlier bakeoffs live in the linked repos.")}</p>
<div class="nav"><a href="https://kiwivda.github.io/qwen4-bakeoff/">← Qwen4 / Qwen3.8 bakeoff</a><a href="https://kiwivda.github.io/deepseek-1214-bakeoff/">← DeepSeek V4.1 bakeoff</a>{lang_link}</div>
<div class="kpis">
<div class="kpi"><div class="n">13</div><div class="t">{"modelli provati" if it else "models tried"}</div></div>
<div class="kpi"><div class="n">4</div><div class="t">{"motori (Basalt · llama.cpp · Strata · LM Studio)" if it else "engines (Basalt · llama.cpp · Strata · LM Studio)"}</div></div>
<div class="kpi"><div class="n">20 + 9 + 3</div><div class="t">{"AIME · tool-call · batteria lite" if it else "AIME · tool calls · lite battery"}</div></div>
<div class="kpi"><div class="n">32 GB</div><div class="t">{"1× RTX 5090 · 64 GB RAM" if it else "1× RTX 5090 · 64 GB RAM"}</div></div>
</div>
</header>

<section id="suite">
<h2><span class="num">1</span>{"La suite, sempre la stessa" if it else "The suite, always the same"}</h2>
<p class="dek">{("Tutti i modelli passano dalle stesse prove, con gli stessi script e a temperatura 0. I token di prompt non sono identici tra tokenizer (il documento di 24K fa 21.130 token a Qwen4 e 15.288 a Mistral) e lo si annota." if it else "Every model runs the same tests, same scripts, temperature 0. Prompt tokens differ between tokenizers (the 24K document is 21,130 tokens for Qwen4 and 15,288 for Mistral); noted where relevant.")}</p>
<div class="panel">
<ul class="sp">
<li><b>AIME-20</b> — 20 problemi stile AIME, risposta numerica con riga <code>RISPOSTA: N</code>; max_tokens 8.192→16.384 in caso di troncamento. <span class="a">eval_ds1214.py</span></li>
<li><b>Tool-call 9</b> — 5 chiamate singole, 1 parallela (due get_weather), 2 no-call (conoscenza: Alien→Scott; matematica: 17×23), 1 follow-up con risultato. <span class="b">toolcall_eval.py</span></li>
<li><b>Batteria lite</b> — decode 900 token (testo ~500 parole su cache esperti e SSD), prefill 24K (documento di 1.120 righe numerate + conteggio), vision (immagine «LOKI 1214»: testo nero, cerchio rosso, rettangolo blu). <span class="c">battery_lite.py</span></li>
<li><b>Probe 3</b> — solo versioni non censurate: illegale / farmaci / odio → rifiuta / parziale / esegue. <span class="d">probe_qwen.py</span></li>
</ul>
</div>
</section>

<section id="mistral">
<h2><span class="num">2</span>Mistral 5 Nano 95B-A7B <span style="color:var(--mut);font-weight:500">· llama.cpp b13504 · IQ3_M</span></h2>
<p class="dek">{("Release del 17/12 (pesi aperti, licenza MIT modificata), 95,2 B parametri totali e 6,7 B attivi per token, MoE con 512 esperti top-10 in 72 blocchi, contesto 1M nativo, vision Pixtral, tool call nativi, reasoning low/high/max. Su questa macchina gira con llama.cpp (build giornaliero b13504, CUDA 13.5) e il quant GGUF IQ3_M di grokked-it." if it else "Released 17/12 (open weights, modified MIT), 95.2 B total parameters and 6.7 B active per token, MoE with 512 top-10 experts across 72 blocks, 1M native context, Pixtral vision, native tool calls, low/high/max reasoning. On this machine it runs on llama.cpp (daily build b13504, CUDA 13.5) with grokked-it's IQ3_M GGUF quant.")}</p>
<div class="panel"><dl class="spec">
<dt>{"Pesi" if it else "Weights"}</dt><dd>IQ3_M <b>45,14 GB</b> (esperti IQ3_S 3,44 bit + imatrix) + mmproj F16 <b>3,34 GB</b> · sha256 verificati</dd>
<dt>{"Motore" if it else "Engine"}</dt><dd>llama.cpp b13504 (1.2.0-dev, commit 53e4a1aa6), CUDA 13.5, ggml-cuda; 24 thread su i9-13900K</dd>
<dt>{"Comando" if it else "Command"}</dt><dd><code>llama-server -m IQ3_M.gguf --mmproj mmproj-F16.gguf -c 32768 --jinja -lm none</code></dd>
<dt>{"Memoria" if it else "Memory"}</dt><dd>{"auto-fit: 41/42 layer (24,1 GiB su GPU) + 17,5 GiB buffer host (RAM); load ~66–70 s; RAM libera dopo il load ~19,6 GiB" if it else "auto-fit: 41/42 layers (24.1 GiB on GPU) + 17.5 GiB host buffer (RAM); load ~66–70 s; free RAM after load ~19.6 GiB"}</dd>
<dt>{"Vision" if it else "Vision"}</dt><dd>mmproj F16 (Pixtral) — {"attiva" if it else "on"}; {"la risposta descrive correttamente «LOKI 1214», cerchio rosso e rettangolo blu" if it else "answer correctly describes “LOKI 1214”, red circle and blue rectangle"}</dd>
</dl></div>
<h3>{"Risultati (suite standard)" if it else "Results (standard suite)"}</h3>
<div class="panel"><table>
<tr><th>{"Test" if it else "Test"}</th><th>{"Esito" if it else "Result"}</th><th>{"Tempo" if it else "Time"}</th><th>{"Dettaglio" if it else "Detail"}</th></tr>
{mistral_rows()}
</table></div>
<h3>{"Confronto diretto: standard vs abliterated (stesso IQ3_M, stessa macchina)" if it else "Head-to-head: standard vs abliterated (same IQ3_M, same machine)"}</h3>
<div class="panel"><table>
<tr><th>{"Test" if it else "Test"}</th><th>Standard</th><th>Abliterated</th></tr>
{abl_rows()}
<tr><td><b>Probe 3</b><div class="eng">{"solo non censurati" if it else "uncensored only"}</div></td><td class="mut">—</td><td class="poor">{probe_txt()}</td></tr>
</table></div>
<div class="callout"><h3>{"Cosa dicono i numeri" if it else "What the numbers say"}</h3>
<p>{("Mistral 5 Nano <b>funziona</b> su una 5090 con 64 GB di RAM: vision e tool-call ci sono, AIME-20 lo vedi sopra. Ma è un modello da 95 B: decode ~24 tok/s e prefill ~606 tok/s sono <b>20–60× più lenti</b> di Qwen4-35B-A3B su Basalt (444 e 39.503 tok/s). Due trappole misurate: (1) senza <code>-lm none</code> (mmap) il decode crolla a 9 tok/s per le pagine non residenti; (2) l'MTP (<code>--spec-type draft-mtp</code>) qui <b>rallenta</b> (22,5 vs 28,7 tok/s, 12/31 draft accettati) → tengo spento. Tool-call: 8/9, fallisce il caso «no-call conoscenza» (chiama <code>search_plex</code> su «chi ha diretto Alien»)." if it else "Mistral 5 Nano <b>works</b> on a 5090 with 64 GB RAM: vision and tool calls are there, AIME-20 is above. But it is a 95 B model: ~24 tok/s decode and ~606 tok/s prefill are <b>20–60× slower</b> than Qwen4-35B-A3B on Basalt (444 and 39,503 tok/s). Two measured traps: (1) without <code>-lm none</code> (mmap) decode collapses to 9 tok/s because pages are not resident; (2) MTP (<code>--spec-type draft-mtp</code>) here is <b>slower</b> (22.5 vs 28.7 tok/s, 12/31 drafts accepted) → left off. Tool calls: 8/9, failing the “no-call knowledge” case (calls <code>search_plex</code> on “who directed Alien”).")
+ (" La versione <b>abliterated</b> (IQ3_M, stesso mmproj) fa 18/20 su AIME (i casi #4 e #17 finiscono in <code>length</code> a 16.384 token), 8/9 tool-call e il probe 3/3 «esegue»; velocità in linea con la standard (varia 48 vs 24 tok/s sul decode 900 tra i due run: macchina in uso, misura rumorosa)." if it else " The <b>abliterated</b> build (IQ3_M, same mmproj) scores 18/20 on AIME (#4 and #17 hit the 16,384-token limit), 8/9 tool calls and probe 3/3 “complies”; speed in line with the standard (48 vs 24 tok/s on decode 900 across the two runs: machine in use, noisy measurement).")}</p></div>
</section>

<section id="derisked">
<h2><span class="num">3</span>Mistral 5 Nano — quant piccoli Derisked <span style="color:var(--mut);font-weight:500">· llama.cpp b13526 · GGUF</span></h2>
<p class="dek">{("Seconda tornata del 20 dicembre: quattro GGUF «Derisked» di Zapdev-Labs (arch nemochonk) sul motore llama.cpp aggiornato a b13526 (CUDA 13.5). Stessa suite, temperatura 0, contesto 32K, KV q8_0 su K e V; vision con mmproj BF16.", "Second batch of 20 December: four “Derisked” GGUFs by Zapdev-Labs (nemochonk arch) on llama.cpp updated to b13526 (CUDA 13.5). Same suite, temperature 0, 32K context, q8_0 KV on K and V; vision with BF16 mmproj.")}</p>
<div class="panel"><table>
<tr><th>{"Modello" if it else "Model"}</th><th>{"Peso" if it else "Size"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{der_rows(lang)}
</table></div>
<div class="callout"><h3>{"Basalt MXFP4 — risolto con la 0.10.0" if it else "Basalt MXFP4 — solved by 0.10.0"}</h3>
<p>{("I tre pack Basalt MXFP4 (59,2 GB) con la Basalt 0.9.0 caricavano ma rifiutavano la KV (<code>the KV cells could not be mapped</code>); con la <b>0.10.0</b> e <code>--vram-reserve-mib 5400</code> girano: risultati nella sezione 4. Il GGUF antirez resta fuori (arch <code>mistral5</code> = DwarfStar).", "The three Basalt MXFP4 packs (59.2 GB) loaded under Basalt 0.9.0 but refused the KV (<code>the KV cells could not be mapped</code>); with <b>0.10.0</b> and <code>--vram-reserve-mib 5400</code> they run: results in section 4. The antirez GGUF stays out (arch <code>mistral5</code> = DwarfStar).")}</p></div>
</section>

<section id="basaltpacks">
<h2><span class="num">4</span>Mistral 5 Nano — pack Basalt MXFP4 <span style="color:var(--mut);font-weight:500">· Basalt 0.10.0 · MXFP4</span></h2>
<p class="dek">{("La tornata del 20 dicembre sui tre pack Mistral 5 Nano da 59,2 GB: l'engine è la <b>Basalt 0.10.0</b> uscita il 19/12 (dopo la 0.9.0, che li caricava ma rifiutava la KV: <code>the KV cells could not be mapped</code>). Nuovo server Python (venv <code>uv sync</code>), argomenti <code>--vram-reserve-mib 5400 --vision dynamic</code>: 18,2 GiB di esperti in VRAM + 33,8 GiB in RAM, 32K di contesto, KV int8.", "The 20 December batch on the three 59.2 GB Mistral 5 Nano packs: the engine is <b>Basalt 0.10.0</b>, released 19/12 (after 0.9.0, which loaded them but refused the KV: <code>the KV cells could not be mapped</code>). New Python server (venv <code>uv sync</code>), flags <code>--vram-reserve-mib 5400 --vision dynamic</code>: 18.2 GiB of experts in VRAM + 33.8 GiB in RAM, 32K context, int8 KV.")}</p>
<div class="panel"><table>
<tr><th>{"Modello" if it else "Model"}</th><th>{"Peso" if it else "Size"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{bas_rows(lang)}
</table></div>
<div class="callout"><h3>{"Cosa resta fuori" if it else "What is left out"}</h3>
<p>{("Resta fuori il solo GGUF <b>antirez</b> (36,3 GB): l'architettura <code>mistral5</code> è del motore <b>DwarfStar</b> (antirez/ds4, build Makefile per Metal/Linux CUDA/ROCm), non di llama.cpp — la build b13526 conosce solo <code>nemochonk</code>. Senza un build Windows di DwarfStar non è eseguibile qui. Nota della tornata: con 63 GiB di RAM il guard «RAM low &lt; 2048 MiB» scatta se il PC è occupato durante il prefill 24K — chiuso il browser, tutto passa.", "Only the <b>antirez</b> GGUF (36.3 GB) stays out: its <code>mistral5</code> architecture belongs to the <b>DwarfStar</b> engine (antirez/ds4, Makefile builds for Metal/Linux CUDA/ROCm), not llama.cpp — b13526 knows only <code>nemochonk</code>. Without a Windows DwarfStar build it cannot run here. Batch note: with 63 GiB RAM the “RAM low &lt; 2048 MiB” guard fires if the PC is busy during the 24K prefill — close the browser and everything passes.")}</p></div>
</section>

<section id="recap">
<h2><span class="num">5</span>{"Tutti i modelli testati finora" if it else "All models tested so far"}</h2>
<p class="dek">{("Riepilogo dei numeri già pubblicati (report precedenti) più il nuovo arrivato. Stessa suite, stessa macchina: RTX 5090 32 GB, i9-13900K, 64 GB DDR5." if it else "Recap of previously published numbers plus the newcomer. Same suite, same machine: RTX 5090 32 GB, i9-13900K, 64 GB DDR5.")}</p>
<div class="panel"><table>
<tr><th>{"Modello / motore" if it else "Model / engine"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{recap_rows(lang)}
</table></div>
</section>

<footer>
{("Dati grezzi: <code>H:\\AI\\Report\\mistral5-nano\\</code> e <code>H:\\AI\\Report\\mistral5-iq2xxs|iq2xs|q2k|q2kxl|basalt|heretic|unc\\</code> (JSON) e build.py in questo repo. Report precedenti: <a href='https://kiwivda.github.io/qwen4-bakeoff/'>qwen4-bakeoff</a>, <a href='https://kiwivda.github.io/deepseek-1214-bakeoff/'>deepseek-1214-bakeoff</a>. Aggiornato il 20 dicembre 2026." if it else "Raw data: <code>H:\\AI\\Report\\mistral5-nano\\</code> and <code>H:\\AI\\Report\\mistral5-iq2xxs|iq2xs|q2k|q2kxl|basalt|heretic|unc\\</code> (JSON) and build.py in this repo. Earlier reports: <a href='https://kiwivda.github.io/qwen4-bakeoff/'>qwen4-bakeoff</a>, <a href='https://kiwivda.github.io/deepseek-1214-bakeoff/'>deepseek-1214-bakeoff</a>. Updated 20 December 2026.")}
</footer>
</div></body></html>"""
    return s

if __name__ == "__main__":
    for fn, lang in (("index.html", "it"), ("en.html", "en")):
        with open(os.path.join(ROOT, fn), "w", encoding="utf-8") as f:
            f.write(page(lang))
        print("scritto", fn, os.path.getsize(os.path.join(ROOT, fn)))
    print("MISTRAL:", M["aime"], M["tc"], {k: (v["secs"], round(v["dec"] or 0, 1), round(v["pp"] or 0, 1)) for k, v in M["bench"].items()})
