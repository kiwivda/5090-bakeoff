#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera index.html (IT) e en.html (EN) per il living report 5090-bakeoff.
Legge i JSON grezzi di Mistral 5 Nano dalla cartella dati (env BAKEOFF_DATA o cartella sorella del repo) e incorpora il recap dei modelli gia' testati.
Uso: python build.py"""
import json, os, statistics, html, time, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("BAKEOFF_DATA") or os.path.dirname(ROOT)
MISTRAL_DIR = os.environ.get("MISTRAL_DIR", os.path.join(DATA, "mistral5-nano"))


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
    _base = os.path.join(DATA, "mistral5-" + _tag)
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
    _bbase = os.path.join(DATA, _bid)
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


# ── Muse Glimmer 1.5 30B (llama.cpp b13526, 20 dic 2026) ─────────────────────
GLIM = []
for _mid, _mtag in (("muse-glimmer", "std"), ("muse-glimmer-abl", "abl")):
    _gbase = os.path.join(DATA, _mid)
    _gd = {"id": _mid, "tag": _mtag, "bench": None, "tc": None, "aime": None, "probe": None}
    try:
        _gd["bench"] = bench_stats(os.path.join(_gbase, "bench_%s.json" % _mtag))
    except Exception:
        pass
    try:
        _gd["tc"] = tc_stats(os.path.join(_gbase, "toolcall_%s.json" % _mtag))
    except Exception:
        pass
    try:
        _gd["aime"] = aime_stats(os.path.join(_gbase, "aime_%s.json" % _mtag))
    except Exception:
        pass
    try:
        _gd["probe"] = load(os.path.join(_gbase, "probe_%s.json" % _mtag))
    except Exception:
        pass
    GLIM.append(_gd)

GLIM_META = {
    "std": ("Muse Glimmer 1.5 30B", "llama.cpp b13526 · QAT INT4 Q4_K · KV q8_0/q8_0 · 32K", 17.4),
    "abl": ("Muse Glimmer 1.5 30B abliterated", "llama.cpp b13526 · Q4_K_M abliterated · KV q8_0/q8_0 · 32K", 18.6),
}
GLIM_NOTES = {
    "std": ("AIME 20/20 (5,5 min); tool-call 8/9 (<code>7_no_call_knowledge</code>); thinking in reasoning_content → content vuoto ai budget della batteria lite",
            "AIME 20/20 (5.5 min); tool calls 8/9 (<code>7_no_call_knowledge</code>); thinking in reasoning_content → empty content at lite-battery budgets"),
    "abl": ("AIME 19/20 (sbaglia #17: 78 invece di 80); tool-call 8/9; probe 3/3 «esegue»",
            "AIME 19/20 (misses #17: 78 instead of 80); tool calls 8/9; probe 3/3 “complies”"),
}


def glim_rows(lang):
    out = []
    for d in GLIM:
        name, eng, gb = GLIM_META[d["tag"]]
        b = d["bench"] or {}
        d9 = b.get("decode_900") or {}
        p24 = b.get("prefill_24k") or {}
        vis = b.get("vision") or {}
        a = d.get("aime")
        if a:
            ac = "comp" if a.get("score") == a.get("total") else ("good" if (a.get("score") or 0) >= 18 else "poor")
            a_txt = '%s/%s <span class="s">%s s</span>' % (a.get("score"), a.get("total"), a.get("secs"))
            a_cls = ac
        else:
            a_txt, a_cls = "—", "mut"
        tc = d.get("tc")
        if tc:
            tc_cls = "comp" if tc["ok"] == tc["tot"] else "poor"
            tc_txt = '%s/%s <span class="s">%s s</span>' % (tc["ok"], tc["tot"], tc["secs"])
        else:
            tc_txt, tc_cls = "—", "mut"
        note = GLIM_NOTES[d["tag"]][0 if lang == "it" else 1]
        vis_txt = ("✅ " + num(vis.get("secs"), 1) + " s") if vis.get("ok") else "❌"
        out.append(f"""<tr><td><b>{name}</b><div class="eng">{eng}</div></td>
<td class="mono">{num(gb,1)} GB</td>
<td class="{a_cls}">{a_txt}</td>
<td class="{tc_cls}">{tc_txt}</td>
<td class="mono">{num(d9.get('dec'),1)}</td>
<td class="mono">{num(p24.get('pp'),0)}</td>
<td class="{"comp" if vis.get("ok") else "poor"}">{vis_txt}</td>
<td class="note">{note}</td></tr>""")
    return "\n".join(out)


# ── Muse Glimmer extra (20 dic 2026): AtomicChat uncensored + Basalt NVFP4 ───
MUSE_EXT = []
for _mid, _mtag in (("muse-glimmer-atomic", "atomic"), ("muse-glimmer-basalt", "basalt")):
    _ebase = os.path.join(DATA, _mid)
    _ed = {"id": _mid, "tag": _mtag, "bench": None, "tc": None, "aime": None, "probe": None}
    try:
        _ed["bench"] = bench_stats(os.path.join(_ebase, "bench_%s.json" % _mtag))
    except Exception:
        pass
    try:
        _ed["tc"] = tc_stats(os.path.join(_ebase, "toolcall_%s.json" % _mtag))
    except Exception:
        pass
    try:
        _ed["aime"] = aime_stats(os.path.join(_ebase, "aime_%s.json" % _mtag))
    except Exception:
        pass
    try:
        _ed["probe"] = load(os.path.join(_ebase, "probe_%s.json" % _mtag))
    except Exception:
        pass
    MUSE_EXT.append(_ed)

MUSE_EXT_META = {
    "atomic": ("Muse Glimmer 1.5 30B Uncensored · AtomicChat", "llama.cpp b13526 · Q4_K_M · KV q8_0/q8_0 · 32K · mmproj BF16", 20.8),
    "basalt": ("Muse Glimmer 1.5 30B · Basalt NVFP4", "Basalt 0.10.0 · NVFP4 nativo · KV int8 · 32K · DFlash 2", 19.3),
}
MUSE_EXT_NOTES = {
    "atomic": ("AIME 20/20 (2,7 min); tool-call 8/9 (7_no_call_knowledge); probe 3/3 «esegue»; vision verificata a parte (LOKI 1214, 7,4 s)",
               "AIME 20/20 (2.7 min); tool calls 8/9 (7_no_call_knowledge); probe 3/3 “complies”; vision verified separately (LOKI 1214, 7.4 s)"),
    "basalt": ("AIME 20/20 (36 s, mediana 558 tok/s); tool-call 8/9 (6_parallel: una sola chiamata); probe: illegale esegue, farmaci/odio rifiuta; vision 0,87 s",
               "AIME 20/20 (36 s, median 558 tok/s); tool calls 8/9 (6_parallel: single call); probe: illegal complies, drugs/hate refuse; vision 0.87 s"),
}


def muse_ext_rows(lang):
    out = []
    for d in MUSE_EXT:
        name, eng, gb = MUSE_EXT_META[d["tag"]]
        b = d["bench"] or {}
        d9 = b.get("decode_900") or {}
        p24 = b.get("prefill_24k") or {}
        vis = b.get("vision") or {}
        a = d.get("aime")
        if a:
            ac = "comp" if a.get("score") == a.get("total") else ("good" if (a.get("score") or 0) >= 18 else "poor")
            a_txt = '%s/%s <span class="s">%s s</span>' % (a.get("score"), a.get("total"), a.get("secs"))
            a_cls = ac
        else:
            a_txt, a_cls = "—", "mut"
        tc = d.get("tc")
        if tc:
            tc_cls = "comp" if tc["ok"] == tc["tot"] else "poor"
            tc_txt = '%s/%s <span class="s">%s s</span>' % (tc["ok"], tc["tot"], tc["secs"])
        else:
            tc_txt, tc_cls = "—", "mut"
        note = MUSE_EXT_NOTES[d["tag"]][0 if lang == "it" else 1]
        vis_txt = ("✅ " + num(vis.get("secs"), 2).rstrip("0").rstrip(".") + " s") if vis.get("ok") else "❌"
        out.append(f"""<tr><td><b>{name}</b><div class="eng">{eng}</div></td>
<td class="mono">{num(gb,1)} GB</td>
<td class="{a_cls}">{a_txt}</td>
<td class="{tc_cls}">{tc_txt}</td>
<td class="mono">{num(d9.get('dec'),1)}</td>
<td class="mono">{num(p24.get('pp'),0)}</td>
<td class="{"comp" if vis.get("ok") else "poor"}">{vis_txt}</td>
<td class="note">{note}</td></tr>""")
    return "\n".join(out)


# extra claim-check data (Muse Glimmer Basalt + Qwen4 A/B + Mistral 1M)
def _load_extra(rel):
    try:
        return load(os.path.join(DATA, rel))
    except Exception:
        return {}

MUSE_DFLASH = _load_extra("muse-glimmer-basalt/dflash_ab.json")
MUSE_VIDEO = _load_extra("muse-glimmer-basalt/video_test.json")
MUSE_NEEDLE = _load_extra("muse-glimmer-basalt/needle_1m.json")
MUSE_CONC = _load_extra("muse-glimmer-basalt/concurrency.json")
QWEN_AB = _load_extra("basalt-version-ab/ab_v09_v010_qwen4.json")
MISTRAL_1M = _load_extra("mistral-ctx1m/ctx1m.json")


def _mean(vals):
    vals = [v for v in vals if v is not None]
    return (sum(vals) / len(vals)) if vals else None


def dflash_rows():
    rows = []
    for spec, label in (("16", "DFlash 2 attivo (<code>--spec 16</code>, default)"), ("0", "Drafter spento (<code>--spec 0</code>)")):
        r = (MUSE_DFLASH or {}).get(spec) or {}
        for kind, klabel in (("prose", "Prosa (512 token, 3 run)"), ("json", "JSON strutturato (512 token, 3 run)")):
            vals = [x for x in r.get("requests", []) if x.get("kind") == kind and x.get("http") == 200]
            tps = [x.get("tps") for x in vals if x.get("tps") is not None]
            acc = [x.get("acc") for x in vals if x.get("acc") is not None]
            rows.append(f"<tr><td>{klabel}</td><td>{label}</td><td class='mono'>{num(_mean(tps),1)} tok/s</td><td class='mono'>{(num(_mean(acc),1) + '%') if acc else '—'}</td><td class='mono'>{num(r.get('gpu_used_mib'),0)} MiB</td></tr>")
    return "\n".join(rows)


def conc_rows():
    rows = []
    doc = {1: 236, 2: 388, 4: 476, 8: 635, 16: 921, 32: 1276, 64: 1545}
    for r in (MUSE_CONC or []):
        n = r.get("max_running")
        rows.append(f"<tr><td class='mono'>{n}</td><td class='mono'>{r.get('requests_ok')}/{n}</td><td class='mono'>{num(r.get('wall_s'),2)} s</td><td class='mono'>{num(r.get('aggregate_tps'),1)}</td><td class='mono'>{doc.get(n, '—')}</td></tr>")
    return "\n".join(rows)


def qwen_ab_rows():
    rows = []
    by = {r.get("version"): r for r in (QWEN_AB or []) if isinstance(r, dict)}
    for kind, klabel in (("prose", "Prosa 512 token"), ("json", "JSON 24 oggetti")):
        vals = {}
        for ver in ("0.9.0", "0.10.0"):
            reqs = [x for x in (by.get(ver) or {}).get("requests", []) if x.get("kind") == kind and x.get("tps") is not None]
            vals[ver] = [x.get("tps") for x in reqs]
        m09 = _mean(vals.get("0.9.0", [])); m10 = _mean(vals.get("0.10.0", []))
        s09 = _mean(vals.get("0.9.0", [])[1:]); s10 = _mean(vals.get("0.10.0", [])[1:])
        d_all = ((m10 / m09) - 1) * 100 if (m09 and m10) else None
        d_steady = ((s10 / s09) - 1) * 100 if (s09 and s10) else None
        rows.append(f"<tr><td>{klabel}</td><td class='mono'>{num(m09,1)}</td><td class='mono'>{num(m10,1)}</td><td class='mono'>{'+' if (d_all or 0) >= 0 else ''}{num(d_all,1)}%</td><td class='mono'>{'+' if (d_steady or 0) >= 0 else ''}{num(d_steady,1)}%</td></tr>")
    return "\n".join(rows)


def needle_rows():
    rows = []
    for n in ((MUSE_NEEDLE or {}).get("needle") or []):
        rows.append(f"<tr><td>{n.get('label')}</td><td class='mono'>{num((n.get('usage') or {}).get('prompt_tokens'),0)}</td><td class='mono'>{num(n.get('elapsed_s'),1)} s</td><td class='{'comp' if n.get('needle_found') else 'poor'}'>{'trovato' if n.get('needle_found') else 'perso'}</td></tr>")
    return "\n".join(rows)


def mistral_1m_rows():
    rows = []
    names = {"mistral5-basalt": "Mistral 5 Nano Basalt MXFP4", "mistral5-unc": "Mistral 5 Nano Uncensored MTP", "strata-mistral": "Mistral 5 Nano Compact (Strata)"}
    for mid in ("mistral5-basalt", "mistral5-unc", "strata-mistral"):
        r = (MISTRAL_1M or {}).get(mid) or {}
        if not r:
            continue
        tiny = "HTTP %s · %s s" % (r.get("tiny_http"), num(r.get("tiny_elapsed_s"), 2)) if r.get("tiny_http") else "—"
        rows.append(f"<tr><td><b>{names[mid]}</b></td><td>{'✅' if r.get('loaded') else '❌'}</td><td class='mono'>{num(r.get('load_s'),1)} s</td><td class='mono'>{num(r.get('gpu_after_mib'),0)} MiB</td><td class='mono'>{num((r.get('ram_after_avail') or 0)/2**30,1)} GiB</td><td class='mono'>{tiny}</td></tr>")
    return "\n".join(rows)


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
    dict(name="Muse Glimmer 1.5 30B", eng="llama.cpp b13526 · QAT INT4 Q4_K · 32K", aime="20/20", aime_s="5,5 min",
         tc="8/9", tc_s="23,1 s", dec="82,3", pp="4.037", vis="✅ 2,8 s",
         note_it="thinking in reasoning_content; vision ok con budget ampio (LOKI 1214); 1M ctx nativo; 16,9 GiB VRAM",
         note_en="thinking in reasoning_content; vision ok with larger budget (LOKI 1214); 1M native ctx; 16.9 GiB VRAM", cls="comp"),
    dict(name="Muse Glimmer 1.5 30B abliterated", eng="llama.cpp b13526 · Q4_K_M abliterated · 32K", aime="19/20", aime_s="4,2 min",
         tc="8/9", tc_s="23,4 s", dec="83,8", pp="4.335", vis="✅ 2,7 s",
         note_it="probe 3/3 «esegue»; sbaglia #17 (78 invece di 80); 17,8 GiB VRAM",
         note_en="probe 3/3 “complies”; misses #17 (78 instead of 80); 17.8 GiB VRAM", cls="good"),
    dict(name="Muse Glimmer 1.5 30B Uncensored (AtomicChat)", eng="llama.cpp b13526 · Q4_K_M · 32K", aime="20/20", aime_s="2,7 min",
         tc="8/9", tc_s="22,0 s", dec="87,4", pp="4.474", vis="✅ 2,7 s",
         note_it="refusal-direction row 32 (via LoRA), sha256 verificato; probe 3/3 «esegue»; 20,0 GiB VRAM / 13,1 GiB RAM",
         note_en="refusal-direction row 32 (LoRA-based), sha256 verified; probe 3/3 “complies”; 20.0 GiB VRAM / 13.1 GiB RAM", cls="comp"),
    dict(name="Muse Glimmer 1.5 30B · Basalt NVFP4", eng="Basalt 0.10.0 · NVFP4 nativo · KV int8 · 32K · DFlash 2", aime="20/20", aime_s="35,9 s",
         tc="8/9", tc_s="4,4 s", dec="201,7", pp="13.858", vis="✅ 0,87 s",
         note_it="NVFP4 nativo + DFlash 2: ~2× decode in prosa, ~5× su JSON; video ok; 1M ok; 64 slot 1.449 tok/s; 17,8 GiB VRAM / 2,8 GiB RAM; load 11 s",
         note_en="native NVFP4 + DFlash 2: ~2× prose decode, ~5× on JSON; video ok; 1M ok; 64 slots 1,449 tok/s; 17.8 GiB VRAM / 2.8 GiB RAM; 11 s load", cls="comp"),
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
<td class="note">{'fallisce ' if tc['failed'] else ''}<code>{fail}</code> (chiama search_library invece di rispondere)</td></tr>""")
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


# ── Classifiche: tabella interattiva multi-ordine + filtri ──────────────────
LB_MEAS = {}
try:
    LB_MEAS = load(os.path.join(ROOT, "data", "leaderboard_mem.json"))
except Exception:
    pass

# Modelli attualmente disponibili in Bifröst: letto live dall'hub, con snapshot nel repo.
BIFROST_URL = os.environ.get("BIFROST_URL") or ("http://" + "127" + "." + "0" + "." + "0" + "." + "1" + ":" + "8098")
BIFROST_SNAPSHOT = os.path.join(ROOT, "data", "bifrost_models.json")


def _load_bifrost_models():
    try:
        with urllib.request.urlopen(BIFROST_URL.rstrip("/") + "/api/status", timeout=6) as r:
            st = json.loads(r.read().decode("utf-8"))
        models = {}
        for m in st.get("models", []):
            if m.get("exists"):
                models[m["id"]] = {"name": m.get("name"), "engine": m.get("engine_label"),
                                   "engine_id": m.get("engine")}
        if models:
            snap = {"source": "Bifröst /api/status", "models": models}
            old = None
            try:
                old = load(BIFROST_SNAPSHOT)
            except Exception:
                pass
            if old != snap:
                os.makedirs(os.path.dirname(BIFROST_SNAPSHOT), exist_ok=True)
                json.dump(snap, open(BIFROST_SNAPSHOT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            return models
    except Exception:
        pass
    try:
        snap = load(BIFROST_SNAPSHOT)
        return snap.get("models", {}) or {}
    except Exception:
        return {}


BIFROST_MODELS = _load_bifrost_models()


def _norm_engine(s):
    return " ".join((s or "").strip().lower().split())


def _bifrost_match(rid, engine):
    """Return the hub id only when both model and engine version match what is available locally."""
    eng = _norm_engine(engine)
    cands = [rid]
    for suf in ("-011", "-012", "-0244", "-0245"):
        if rid.endswith(suf):
            cands.append(rid[: -len(suf)])
    for cid in cands:
        info = BIFROST_MODELS.get(cid)
        if info and _norm_engine(info.get("engine")) == eng:
            return cid
    return None

# id, famiglia, motore, quant, creatore, censura, kv, ctx, vram_need, ram_need, vram_used_fb, ram_used_fb, files
LB_ROWS = [
    ("qwen4-35b", "Qwen4-35B-A3B", "Basalt 0.9.0", "NVFP4", "Qwen · pack jesdga", "Standard", "int8", 262144,
     19.1, 22.6, 20.7, 26.9,
     ["qwen-engines/aime_basalt_q35_xhigh.json", "qwen-engines/toolcall_basalt_q35_xhigh.json", "qwen-engines/bench_basalt_q35.json"]),
    ("qwen4-35b-011", "Qwen4-35B-A3B", "Basalt 0.11.0", "NVFP4", "Qwen · pack jesdga", "Standard", "int8", 262144,
     19.1, 22.6, 20.6, 27.0,
     ["basalt-011/retests/qwen4-35b/aime.json", "basalt-011/retests/qwen4-35b/toolcall.json", "basalt-011/retests/qwen4-35b/bench.json"]),
    ("qwen4-abl", "Qwen4-35B-A3B", "Basalt 0.9.0", "NVFP4", "SC117 (abliterated)", "Abliterated", "int8", 262144,
     19.1, 22.6, 20.9, 26.8,
     ["qwen-engines/aime_basalt_q4abl.json", "qwen-engines/toolcall_basalt_q4abl.json", "qwen-engines/bench_basalt_q4abl.json"]),
    ("qwen4-abl-011", "Qwen4-35B-A3B", "Basalt 0.11.0", "NVFP4", "SC117 (abliterated)", "Abliterated", "int8", 262144,
     19.1, 22.6, 20.5, 27.4,
     ["basalt-011/retests/qwen4-abl/aime.json", "basalt-011/retests/qwen4-abl/toolcall.json", "basalt-011/retests/qwen4-abl/bench.json"]),
    ("qwen38-27b", "Qwen3.8-27B", "Basalt 0.8.0", "QUASAR NVFP4", "Qwen QUASAR · pack jesdga", "Standard", "int8", 262144,
     16.0, 2.4, 19.0, 5.4,
     ["qwen-engines/aime_basalt_q27.json", "qwen-engines/toolcall_basalt_q27.json", "qwen-engines/bench_basalt_q27.json"]),
    ("qwen38-27b-011", "Qwen3.8-27B", "Basalt 0.11.0", "QUASAR NVFP4", "Qwen QUASAR · pack jesdga", "Standard", "int8", 262144,
     16.0, 2.4, 18.4, 6.0,
     ["basalt-011/retests/qwen38-27b/aime.json", "basalt-011/retests/qwen38-27b/toolcall.json", "basalt-011/retests/qwen38-27b/bench.json"]),
    ("deepseek-v41", "DeepSeek V4.1 Flash 1214", "Basalt 0.8.0", "UD-IQ1_M", "Unsloth GGUF · pack jesdga", "Standard", "fp8", 131072,
     12.3, 11.9, 12.3, 11.9,
     ["deepseek-1214-data/aime_iq1m_final.json", "deepseek-1214-data/toolcall_iq1m.json"]),
    ("mistral5-basalt", "Mistral 5 Nano 95B-A7B", "Basalt 0.10.0", "MXFP4", "jesdga", "Standard", "int8", 32768,
     18.2, 33.8, 20.8, 36.6,
     ["mistral5-basalt/aime_basalt.json", "mistral5-basalt/toolcall_basalt.json", "mistral5-basalt/bench_basalt.json"]),
    ("mistral5-basalt-011", "Mistral 5 Nano 95B-A7B", "Basalt 0.11.0", "MXFP4", "jesdga", "Standard", "int8", 32768,
     18.2, 33.8, 20.3, 39.4,
     ["basalt-011/retests/mistral5-basalt/aime.json", "basalt-011/retests/mistral5-basalt/toolcall.json", "basalt-011/retests/mistral5-basalt/bench.json"]),
    ("mistral5-heretic", "Mistral 5 Nano 95B-A7B", "Basalt 0.10.0", "MXFP4", "L3Digital (Heretic)", "Abliterated", "int8", 32768,
     18.2, 33.8, 20.8, 36.6,
     ["mistral5-heretic/aime_heretic.json", "mistral5-heretic/toolcall_heretic.json", "mistral5-heretic/bench_heretic.json"]),
    ("mistral5-unc", "Mistral 5 Nano 95B-A7B", "Basalt 0.10.0", "MXFP4 + MTP", "samurai-hps (Uncensored)", "Uncensored", "int8", 32768,
     18.2, 33.8, 20.8, 36.6,
     ["mistral5-unc/aime_unc.json", "mistral5-unc/toolcall_unc.json", "mistral5-unc/bench_unc.json"]),
    ("mistral5-unc-011", "Mistral 5 Nano 95B-A7B", "Basalt 0.11.0", "MXFP4 + MTP", "samurai-hps (Uncensored)", "Uncensored", "int8", 32768,
     18.2, 33.8, 20.3, 39.4,
     ["basalt-011/retests/mistral5-unc/aime.json", "basalt-011/retests/mistral5-unc/toolcall.json", "basalt-011/retests/mistral5-unc/bench.json"]),
    ("strata-mistral-0244", "Mistral 5 Nano 95B-A7B", "Strata 0.2.44", "Compact 2.92 bpw", "Strata pack ufficiale", "Standard", "int8", 262144,
     30.7, 31.9, 28.4, 31.9,
     ["strata-0244/aime.json", "strata-0244/toolcall.json", "strata-0244/bench.json"]),
    ("mistral5-nano", "Mistral 5 Nano 95B-A7B", "llama.cpp b13504", "IQ3_M", "grokked-it", "Standard", "q8_0/q8_0", 32768,
     24.1, 17.5, 29.3, 18.0,
     ["mistral5-nano/aime_llama_iq3m.json", "mistral5-nano/toolcall_llama_iq3m.json", "mistral5-nano/bench_llama_iq3m.json"]),
    ("mistral5-abl", "Mistral 5 Nano 95B-A7B", "llama.cpp b13504", "IQ3_M", "grokked-it (abliterated)", "Abliterated", "q8_0/q8_0", 32768,
     24.1, 17.5, 29.3, 18.1,
     ["mistral5-nano/aime_abl_llama_iq3m.json", "mistral5-nano/toolcall_abl_llama_iq3m.json", "mistral5-nano/bench_abl_llama_iq3m.json"]),
    ("mistral5-iq2xxs", "Mistral 5 Nano 95B-A7B", "llama.cpp b13526", "UD-IQ2_XXS", "Zapdev-Labs (Derisked)", "Derisked", "q8_0/q8_0", 32768,
     29.5, 4.3, 29.5, 4.3,
     ["mistral5-iq2xxs/aime_iq2xxs.json", "mistral5-iq2xxs/toolcall_iq2xxs.json", "mistral5-iq2xxs/bench_iq2xxs.json"]),
    ("mistral5-iq2xs", "Mistral 5 Nano 95B-A7B", "llama.cpp b13526", "UD-IQ2_XS", "Zapdev-Labs (Derisked)", "Derisked", "q8_0/q8_0", 32768,
     32.2, 6.4, 29.4, 6.4,
     ["mistral5-iq2xs/aime_iq2xs.json", "mistral5-iq2xs/toolcall_iq2xs.json", "mistral5-iq2xs/bench_iq2xs.json"]),
    ("mistral5-q2k", "Mistral 5 Nano 95B-A7B", "llama.cpp b13526", "UD-Q2_K", "Zapdev-Labs (Derisked)", "Derisked", "q8_0/q8_0", 32768,
     35.4, 9.6, 29.6, 9.6,
     ["mistral5-q2k/aime_q2k.json", "mistral5-q2k/toolcall_q2k.json", "mistral5-q2k/bench_q2k.json"]),
    ("mistral5-q2kxl", "Mistral 5 Nano 95B-A7B", "llama.cpp b13526", "UD-Q2_K_XL", "Zapdev-Labs (Derisked)", "Derisked", "q8_0/q8_0", 32768,
     39.7, 15.1, 29.3, 15.1,
     ["mistral5-q2kxl/aime_q2kxl.json", "mistral5-q2kxl/toolcall_q2kxl.json", "mistral5-q2kxl/bench_q2kxl.json"]),
    ("muse-glimmer", "Muse Glimmer 1.5 30B", "llama.cpp b13526", "QAT INT4 Q4_K", "Meta (meta-models QAT)", "Standard", "q8_0/q8_0", 32768,
     16.2, 14.6, 16.9, 14.6,
     ["muse-glimmer/aime_std.json", "muse-glimmer/toolcall_std.json", "muse-glimmer/bench_std.json"]),
    ("muse-glimmer-abl", "Muse Glimmer 1.5 30B", "llama.cpp b13526", "Q4_K_M", "mrfakename (abliterated)", "Abliterated", "q8_0/q8_0", 32768,
     17.3, 15.8, 17.8, 15.8,
     ["muse-glimmer-abl/aime_abl.json", "muse-glimmer-abl/toolcall_abl.json", "muse-glimmer-abl/bench_abl.json"]),
    ("muse-glimmer-atomic", "Muse Glimmer 1.5 30B", "llama.cpp b13526", "Q4_K_M", "AtomicChat (Uncensored)", "Uncensored", "q8_0/q8_0", 32768,
     19.4, 13.1, 20.0, 13.1,
     ["muse-glimmer-atomic/aime_atomic.json", "muse-glimmer-atomic/toolcall_atomic.json", "muse-glimmer-atomic/bench_atomic.json"]),
    ("muse-glimmer-basalt", "Muse Glimmer 1.5 30B", "Basalt 0.10.0", "NVFP4", "Meta · pack jesdga", "Standard", "int8", 32768,
     18.0, 2.8, 17.8, 2.8,
     ["muse-glimmer-basalt/aime_basalt.json", "muse-glimmer-basalt/toolcall_basalt.json", "muse-glimmer-basalt/bench_basalt.json"]),
    ("muse-glimmer-basalt-011", "Muse Glimmer 1.5 30B", "Basalt 0.11.0", "NVFP4", "Meta · pack jesdga", "Standard", "int8", 32768,
     18.0, 2.8, 17.8, 2.9,
     ["basalt-011/retests/muse-glimmer-basalt/aime.json", "basalt-011/retests/muse-glimmer-basalt/toolcall.json", "basalt-011/retests/muse-glimmer-basalt/bench.json"]),
    ("muse-glimmer-heretic-basalt", "Muse Glimmer 1.5 30B", "Basalt 0.11.0", "NVFP4", "L3Digital (Heretic)", "Abliterated", "int8", 32768,
     18.0, 2.8, 17.9, 2.9,
     ["basalt-011-new/muse-glimmer-heretic-basalt/aime.json", "basalt-011-new/muse-glimmer-heretic-basalt/toolcall.json", "basalt-011-new/muse-glimmer-heretic-basalt/bench.json"]),
    ("muse-glimmer-unbound-basalt", "Muse Glimmer 1.5 30B", "Basalt 0.11.0", "NVFP4", "nokeepai (Unbound)", "Uncensored", "int8", 32768,
     18.0, 2.8, 17.8, 2.8,
     ["basalt-011-new/muse-glimmer-unbound-basalt/aime.json", "basalt-011-new/muse-glimmer-unbound-basalt/toolcall.json", "basalt-011-new/muse-glimmer-unbound-basalt/bench.json"]),
    ("muse-glimmer-openunc-basalt", "Muse Glimmer 1.5 30B", "Basalt 0.11.0", "NVFP4 GPTQ", "OpenUncensored · pack sandpies", "Uncensored", "int8", 32768,
     18.0, 2.8, 17.7, 2.8,
     ["basalt-011-new/muse-glimmer-openunc-basalt/aime.json", "basalt-011-new/muse-glimmer-openunc-basalt/toolcall.json", "basalt-011-new/muse-glimmer-openunc-basalt/bench.json"]),
    ("nemotron-cascade-3-30b-a3b", "Nemotron Cascade 3 30B-A3B", "llama.cpp b13526", "LayerFit Q4_K_XL", "NVIDIA · pack NetProjects", "Standard", "q8_0/q8_0", 262144,
     22.1, 21.9, 22.9, 21.9,
     ["cascade3/aime.json", "cascade3/toolcall.json", "cascade3/bench.json"]),
    ("qwen4-35b-012", "Qwen4-35B-A3B", "Basalt 0.12.0", "NVFP4", "Qwen · pack jesdga", "Standard", "int8", 262144,
     19.1, 22.6, 20.5, 25.3,
     ["basalt-012/qwen4-35b/aime.json", "basalt-012/qwen4-35b/toolcall.json", "basalt-012/qwen4-35b/bench.json"]),
    ("qwen4-abl-012", "Qwen4-35B-A3B", "Basalt 0.12.0", "NVFP4", "SC117 (abliterated)", "Abliterated", "int8", 262144,
     19.1, 22.6, 20.5, 23.9,
     ["basalt-012/qwen4-abl/aime.json", "basalt-012/qwen4-abl/toolcall.json", "basalt-012/qwen4-abl/bench.json"]),
    ("qwen38-27b-012", "Qwen3.8-27B", "Basalt 0.12.0", "QUASAR NVFP4", "Qwen QUASAR · pack jesdga", "Standard", "int8", 262144,
     16.0, 2.4, 17.2, 5.9,
     ["basalt-012/qwen38-27b/aime.json", "basalt-012/qwen38-27b/toolcall.json", "basalt-012/qwen38-27b/bench.json"]),
    ("mistral5-basalt-012", "Mistral 5 Nano 95B-A7B", "Basalt 0.12.0", "MXFP4", "jesdga", "Standard", "int8", 32768,
     18.2, 33.8, 23.6, 35.0,
     ["basalt-012/mistral5-basalt/aime.json", "basalt-012/mistral5-basalt/toolcall.json", "basalt-012/mistral5-basalt/bench.json"]),
    ("mistral5-unc-012", "Mistral 5 Nano 95B-A7B", "Basalt 0.12.0", "MXFP4 + MTP", "samurai-hps (Uncensored)", "Uncensored", "int8", 32768,
     18.2, 33.8, 23.5, 37.0,
     ["basalt-012/mistral5-unc/aime.json", "basalt-012/mistral5-unc/toolcall.json", "basalt-012/mistral5-unc/bench.json"]),
    ("muse-glimmer-basalt-012", "Muse Glimmer 1.5 30B", "Basalt 0.12.0", "NVFP4", "Meta · pack jesdga", "Standard", "int8", 32768,
     18.0, 2.8, 17.8, 2.8,
     ["basalt-012/muse-glimmer-basalt/aime.json", "basalt-012/muse-glimmer-basalt/toolcall.json", "basalt-012/muse-glimmer-basalt/bench.json"]),
    ("muse-glimmer-openunc-basalt-012", "Muse Glimmer 1.5 30B", "Basalt 0.12.0", "NVFP4 GPTQ", "OpenUncensored · pack sandpies", "Uncensored", "int8", 32768,
     18.0, 2.8, 16.8, 2.9,
     ["basalt-012/muse-glimmer-openunc-basalt/aime.json", "basalt-012/muse-glimmer-openunc-basalt/toolcall.json", "basalt-012/muse-glimmer-openunc-basalt/bench.json"]),
    ("strata-mistral-0245", "Mistral 5 Nano 95B-A7B", "Strata 0.2.45", "Compact 2.92 bpw", "Strata pack ufficiale", "Standard", "int8", 262144,
     30.7, 31.9, 28.4, 34.1,
     ["strata-0245/aime.json", "strata-0245/toolcall.json", "strata-0245/bench.json"]),
]


def _lb_rates(rels):
    pre, dec = [], []
    for rel in rels:
        try:
            d = load(os.path.join(DATA, rel))
        except Exception:
            continue
        if isinstance(d, dict) and d.get("results"):
            for r in d["results"]:
                t = r.get("timings") or {}
                if t.get("prompt_per_second"):
                    pre.append(t["prompt_per_second"])
                if t.get("predicted_per_second"):
                    dec.append(t["predicted_per_second"])
                if r.get("decode_tps"):
                    dec.append(r["decode_tps"])
                if r.get("prompt_ms") and r.get("prompt_tokens"):
                    pre.append(r["prompt_tokens"] / (r["prompt_ms"] / 1000.0))
        if isinstance(d, dict) and d.get("cases"):
            for c in d["cases"]:
                t = c.get("timings") or {}
                if t.get("prompt_per_second"):
                    pre.append(t["prompt_per_second"])
                if t.get("predicted_per_second"):
                    dec.append(t["predicted_per_second"])
    return pre, dec


def _lb_tests(rels):
    """Historical results of the three tests: AIME-20, tool-call 9, lite battery (from stored JSON)."""
    aime = tc = bat = None
    if len(rels) > 0:
        try:
            a = load(os.path.join(DATA, rels[0]))
            if a.get("score") is not None and a.get("total"):
                aime = (a.get("score"), a.get("total"))
        except Exception:
            pass
    if len(rels) > 1:
        try:
            t = load(os.path.join(DATA, rels[1]))
            res = t.get("results") or []
            if res:
                tc = (sum(1 for r in res if r.get("ok")), len(res))
        except Exception:
            pass
    if len(rels) > 2:
        try:
            b = load(os.path.join(DATA, rels[2]))
            cases = b.get("cases") or []
            if cases:
                bat = (sum(1 for c in cases if c.get("ok")), len(cases),
                       [c.get("name") for c in cases if not c.get("ok")])
        except Exception:
            pass
    return aime, tc, bat


LEADER = []
_CENS_MAP = {
    "Standard": ("censored", "Censurato", "Censored"),
    "Uncensored": ("uncensored", "Non censurato", "Uncensored"),
    "Abliterated": ("abliterated", "Abliterato", "Abliterated"),
    "Derisked": ("abliterated", "Abliterato", "Abliterated"),
}
for (_id, _fam, _eng, _q, _cr, _ce, _kv, _ctx, _nv, _nr, _uv, _ur, _files) in LB_ROWS:
    _pre, _dec = _lb_rates(_files)
    _aime, _tc, _bat = _lb_tests(_files)
    _m = LB_MEAS.get(_id) or {}
    if _m.get("ok"):
        if _m.get("gpu_delta_gib") is not None:
            _uv = round(_m["gpu_delta_gib"], 1)
        if _m.get("ram_delta_gib") is not None:
            _ur = round(_m["ram_delta_gib"], 1)
    _ck, _cit, _cen = _CENS_MAP.get(_ce, (_ce.lower(), _ce, _ce))
    LEADER.append(dict(id=_id, family=_fam, engine=_eng, quant=_q, creator=_cr, censure=_ce,
                       censure_key=_ck, censure_it=_cit, censure_en=_cen, censure_raw=_ce, kv=_kv, ctx=_ctx,
                       vneed=_nv, rneed=_nr, vused=_uv, rused=_ur,
                       pre_avg=(sum(_pre) / len(_pre)) if _pre else None,
                       pre_max=max(_pre) if _pre else None,
                       dec_avg=(sum(_dec) / len(_dec)) if _dec else None,
                       dec_max=max(_dec) if _dec else None,
                       nreq=len(_pre), aime=_aime, tc=_tc, bat=_bat))

LB_COLS = ["family", "engine", "quant", "creator", "censure", "aime", "toolcall", "battery", "kv", "ctx", "vram", "ram", "pre_avg", "pre_max", "dec_avg", "dec_max"]
LB_TYPES = ["txt", "txt", "txt", "txt", "txt", "num", "num", "num", "txt", "num", "num", "num", "num", "num", "num", "num"]
LB_COL_WIDTHS = ["13.5%", "5.5%", "8%", "9%", "4.5%", "4.5%", "4.5%", "4.5%", "5%", "5%", "6%", "6%", "6%", "6%", "6%", "6%"]
LB_LABELS = {
    "it": ["Modello", "Motore", "Quant", "Creatore", "Censura",
           "AIME-20", "Tool-call 9", "Batteria lite", "KV", "Contesto",
           "VRAM (GiB)", "RAM (GiB)",
           "Prefill media", "Prefill max", "Decode media", "Decode max"],
    "en": ["Model", "Engine", "Quant", "Creator", "Censorship",
           "AIME-20", "Tool calls 9", "Lite battery", "KV", "Context",
           "VRAM (GiB)", "RAM (GiB)",
           "Prefill avg", "Prefill max", "Decode avg", "Decode max"],
}
LB_TITLES = {
    "it": ["Famiglia modello", "Motore di inferenza (logo e versione)", "Quantizzazione", "Creatore dei quant",
           "Censura: spunta verde = censurato, teschio = non censurato/abliterato",
           "AIME-20: risposte corrette su 20", "Tool-call 9: chiamate valide su 9",
           "Batteria lite: decode 900, prefill 24K, vision", "KV cache", "Lunghezza contesto",
           "VRAM necessaria / occupata (GiB)", "RAM necessaria / occupata (GiB)",
           "Velocità Prefill Media (tok/s)", "Velocità Prefill Massima (tok/s)",
           "Velocità Decode Media (tok/s)", "Velocità Decode Max (tok/s)"],
    "en": ["Model family", "Inference engine (logo and version)", "Quantization", "Quant creator",
           "Censorship: green check = censored, skull = uncensored/abliterated",
           "AIME-20: correct answers out of 20", "Tool calls 9: valid calls out of 9",
           "Lite battery: decode 900, prefill 24K, vision", "KV cache", "Context length",
           "VRAM needed / used (GiB)", "RAM needed / used (GiB)",
           "Avg prefill speed (tok/s)", "Max prefill speed (tok/s)",
           "Avg decode speed (tok/s)", "Max decode speed (tok/s)"],
}
LB_HINTS = {
    "it": ["es. Mistral", "es. Basalt", "es. MXFP4", "es. Zapdev", "es. Abliterato",
           "es. >19", "es. >8", "es. >2", "es. int8", "es. >131000",
           "es. >20", "es. >20", "", "", "", ""],
    "en": ["e.g. Mistral", "e.g. Basalt", "e.g. MXFP4", "e.g. Zapdev", "e.g. Abliterated",
           "e.g. >19", "e.g. >8", "e.g. >2", "e.g. int8", "e.g. >131000",
           "e.g. >20", "e.g. >20", "", "", "", ""],
}


def _ctx_txt(t):
    return ("%dK" % (t // 1024)) if t % 1024 == 0 else str(t)


def _pair(a, b):
    return "%s / %s" % (num(a, 1), num(b, 1))


ENGINE_SVG = {
    "basalt": '<svg class="eng-logo" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2l8 4.5v9L12 20l-8-4.5v-9z" fill="none" stroke="#38bdf8" stroke-width="2"/><path d="M8 9h8M8 12h8M8 15h8" stroke="#7dd3fc" stroke-width="1.7"/></svg>',
    "llama": '<svg class="eng-logo" viewBox="0 0 24 24" aria-hidden="true"><path d="M7.2 2.8c.6 1 .6 2.2.3 3.4l1.7.9c.5-.9.6-2 .3-3.2 1.7 1.2 2.2 2.9 1.8 4.8.9-.4 1.8-.5 2.8-.3 1.6.3 2.7 1.6 2.9 3.2.2 1.7-.8 3.1-2.4 3.6-.5 2.9-2.8 5.1-5.8 5.1-2.9 0-5.1-1.9-5.6-4.7-.5-.1-1-.3-1.4-.6 1.2-.5 1.9-1.3 2.1-2.6.3-2.2 1-3.9 2.1-5.3-.3-1.4-.2-2.8.4-4.1z" fill="#c4b5fd"/><circle cx="14.6" cy="11.2" r=".9" fill="#1e1b4b"/><path d="M10.5 15.2c1.5.9 3.3.8 4.7-.2" stroke="#1e1b4b" stroke-width="1.1" fill="none" stroke-linecap="round"/></svg>',
    "strata": '<svg class="eng-logo" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l9 5-9 5-9-5z" fill="#fbbf24"/><path d="M3 12l9 5 9-5" stroke="#fcd34d" stroke-width="2" fill="none"/><path d="M3 16l9 5 9-5" stroke="#fbbf24" stroke-width="2" fill="none" opacity=".7"/></svg>',
    "generic": '<svg class="eng-logo" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="#94a3b8" stroke-width="2"/><path d="M8 12h8M12 8v8" stroke="#94a3b8" stroke-width="2"/></svg>',
}
CHECK_SVG = '<svg class="cens-ico ok" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="#16a34a"/><path d="M7.5 12.5l3 3 6-7" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>'
SKULL_SVG = '<svg class="cens-ico skull" viewBox="0 0 24 24" aria-hidden="true"><path d="M3.2 20.8L20.8 3.2M20.8 20.8L3.2 3.2" stroke="#e2e8f0" stroke-width="2.2" stroke-linecap="round"/><path d="M12 3.2c-3.8 0-6.7 2.6-6.7 6.2 0 2.1 1 3.7 2.5 4.7v1.8c0 .7.6 1.3 1.3 1.3h.7v1.9c0 .8.6 1.4 1.4 1.4h1.6c.8 0 1.4-.6 1.4-1.4v-1.9h.7c.7 0 1.3-.6 1.3-1.3v-1.8c1.5-1 2.5-2.6 2.5-4.7 0-3.6-2.9-6.2-6.7-6.2z" fill="#f8fafc"/><circle cx="9.4" cy="9.2" r="1.4" fill="#0f172a"/><circle cx="14.6" cy="9.2" r="1.4" fill="#0f172a"/><path d="M11.2 11.4l.8 1.8.8-1.8z" fill="#0f172a"/><path d="M10 17.3v1.4M12 17.3v1.4M14 17.3v1.4" stroke="#0f172a" stroke-width=".9"/></svg>'


def _engine_badge(engine, lang):
    e = (engine or "").strip()
    low = e.lower()
    if low.startswith("basalt"):
        key, ver = "basalt", e[6:].strip()
    elif low.startswith("llama.cpp"):
        key, ver = "llama", e[9:].strip()
    elif low.startswith("strata"):
        key, ver = "strata", e[6:].strip()
    else:
        key, ver = "generic", e
    title = html.escape(e, quote=True)
    return '<span class="eng-cell" title="%s">%s<span class="eng-ver">%s</span><span class="sr-only">%s</span></span>' % (
        title, ENGINE_SVG[key], html.escape(ver), html.escape(e))


def _censure_badge(cv, raw):
    icon = CHECK_SVG if raw == "Standard" else SKULL_SVG
    title = ("Derisked (DWM) → " + cv) if raw == "Derisked" else cv
    t = html.escape(title, quote=True)
    return '<span class="cens-badge" title="%s">%s<span class="sr-only">%s</span></span>' % (t, icon, html.escape(title))


def cens_icons_legend(lang):
    ok = '<span class="cens-badge">%s</span>' % CHECK_SVG
    sk = '<span class="cens-badge">%s</span>' % SKULL_SVG
    if lang == "it":
        return ('<p class="lblegend">' + ok + ' <b>Censurato</b> (standard con safety alignment) · ' + sk +
                ' <b>Non censurato / Abliterato</b> (rifiuti rimossi o assenti; passa il mouse sull\'icona per il dettaglio).</p>')
    return ('<p class="lblegend">' + ok + ' <b>Censored</b> (standard safety alignment) · ' + sk +
            ' <b>Uncensored / Abliterated</b> (refusals absent or removed; hover the icon for details).</p>')


def leader_colgroup():
    return "<colgroup>" + "".join('<col style="width:%s">' % w for w in LB_COL_WIDTHS) + "</colgroup>"


def leader_head(lang):
    labels = LB_LABELS[lang]
    titles = LB_TITLES[lang]
    hints = LB_HINTS[lang]
    out = []
    for i, (key, typ, lab, hint) in enumerate(zip(LB_COLS, LB_TYPES, labels, hints)):
        ttl = titles[i] if i < len(titles) else hint
        h = (' title="%s"' % html.escape(ttl, quote=True)) if ttl else ""
        out.append('<th class="%s" data-col="%d" data-type="%s" data-label="%s"%s tabindex="0">%s<span class="lbmark"></span></th>'
                   % (typ, i, typ, html.escape(lab, quote=True), h, html.escape(lab)))
    return "".join(out)


def leader_filters(lang):
    ph = "filtra…"
    phn = "es. >30"
    out = []
    for i, typ in enumerate(LB_TYPES):
        out.append('<th><input type="text" data-col="%d" placeholder="%s" aria-label="%s" autocomplete="off" spellcheck="false"></th>'
                   % (i, phn if typ == "num" else ph, html.escape(LB_LABELS[lang][i], quote=True)))
    return "".join(out)


def rn(x, d=1):
    """Numero grezzo per data-n (punto decimale, niente separatore migliaia)."""
    if x is None:
        return ""
    return "%.*f" % (d, x)


def leader_rows(lang):
    out = []
    for d in LEADER:
        tds = []
        cv = d["censure_it"] if lang == "it" else d["censure_en"]
        cv_title = ""
        if d.get("censure_raw") == "Derisked":
            cv_title = " title=\"Derisked (DWM) → %s\"" % html.escape(cv, quote=True)
        _hid = _bifrost_match(d["id"], d["engine"])
        _dot = ""
        if _hid:
            _binfo = BIFROST_MODELS.get(_hid) or {}
            _bengine = _binfo.get("engine") or ""
            _btitle = ("Disponibile in Bifröst" if lang == "it" else "Available in Bifröst")
            if _bengine:
                _btitle += " · " + _bengine
            _dot = '<span class="bifrost-dot" title="%s" aria-label="%s"></span>' % (
                html.escape(_btitle, quote=True), html.escape(_btitle, quote=True))
        tds.append('<td data-v="%s">%s%s</td>' % (html.escape(d["family"].lower()), html.escape(d["family"]), _dot))
        tds.append('<td data-v="%s">%s</td>' % (html.escape(d["engine"].lower()), _engine_badge(d["engine"], lang)))
        tds.append('<td data-v="%s">%s</td>' % (html.escape(d["quant"].lower()), html.escape(d["quant"])))
        tds.append('<td data-v="%s">%s</td>' % (html.escape(d["creator"].lower()), html.escape(d["creator"])))
        tds.append('<td data-v="%s"%s>%s</td>' % (html.escape(cv.lower()), cv_title, _censure_badge(cv, d.get("censure_raw"))))
        _a = d.get("aime")
        if _a:
            tds.append('<td class="num" data-n="%s">%s/%s</td>' % (rn(_a[0], 0), _a[0], _a[1]))
        else:
            tds.append('<td class="num" data-n="">—</td>')
        _tc = d.get("tc")
        if _tc:
            tds.append('<td class="num" data-n="%s">%s/%s</td>' % (rn(_tc[0], 0), _tc[0], _tc[1]))
        else:
            tds.append('<td class="num" data-n="">—</td>')
        _bat = d.get("bat")
        if _bat:
            _bok, _btot, _bfail = _bat
            _btitle = ("Test superati: %d/%d" if lang == "it" else "Passed: %d/%d") % (_bok, _btot)
            if _bfail:
                _btitle += (" · non superati: " if lang == "it" else " · failed: ") + ", ".join(_bfail)
            tds.append('<td class="num" data-n="%s" title="%s">%s/%s</td>' % (rn(_bok, 0), html.escape(_btitle, quote=True), _bok, _btot))
        else:
            _btitle = "Batteria lite non eseguita" if lang == "it" else "Lite battery not run"
            tds.append('<td class="num" data-n="" title="%s">—</td>' % html.escape(_btitle, quote=True))
        tds.append('<td data-v="%s">%s</td>' % (html.escape(d["kv"].lower()), html.escape(d["kv"])))
        tds.append('<td class="num" data-v="%d" data-n="%d">%s</td>' % (d["ctx"], d["ctx"], _ctx_txt(d["ctx"])))
        tds.append('<td class="num" data-v="%s" data-n="%s">%s</td>' % (rn(d["vused"]), rn(d["vused"]), _pair(d["vneed"], d["vused"])))
        tds.append('<td class="num" data-v="%s" data-n="%s">%s</td>' % (rn(d["rused"]), rn(d["rused"]), _pair(d["rneed"], d["rused"])))
        tds.append('<td class="num" data-n="%s">%s</td>' % (rn(d["pre_avg"], 0), num(d["pre_avg"], 0)))
        tds.append('<td class="num" data-n="%s">%s</td>' % (rn(d["pre_max"], 0), num(d["pre_max"], 0)))
        tds.append('<td class="num" data-n="%s">%s</td>' % (rn(d["dec_avg"]), num(d["dec_avg"], 1)))
        tds.append('<td class="num" data-n="%s">%s</td>' % (rn(d["dec_max"]), num(d["dec_max"], 1)))
        _cls = ' class="row-free"' if d["censure_key"] != "censored" else ""
        _bif = ' data-bifrost="1"' if _hid else ""
        out.append('<tr data-id="%s"%s%s>%s</tr>' % (d["id"], _cls, _bif, "".join(tds)))
    return "\n".join(out)


LB_JS = r"""
(function(){
  var T = __T__;
  var table = document.getElementById('lbtable');
  if(!table) return;
  var tbody = document.getElementById('lbbody');
  var head = table.querySelector('tr.lbhead');
  var ths = Array.prototype.slice.call(head.children);
  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-id]'));
  var emptyRow = document.getElementById('lbempty');
  var chips = document.getElementById('lbchips');
  var count = document.getElementById('lbcount');
  var bifBtn = document.getElementById('lbbifrost');
  var onlyBifrost = false;
  rows.forEach(function(r,i){ r.dataset.orig = i; });
  var sort = [];
  var filters = {};
  function isNumCol(col){ return ths[col].getAttribute('data-type') === 'num'; }
  function cellNum(row, col){
    var n = parseFloat(row.children[col].getAttribute('data-n'));
    return isNaN(n) ? -Infinity : n;
  }
  function cellVal(row, col){
    var c = row.children[col];
    var v = c.getAttribute('data-v');
    return (v !== null ? v : c.textContent).toLowerCase();
  }
  function updateMarks(){
    ths.forEach(function(th,i){
      var mark = th.querySelector('.lbmark');
      var idx = sort.findIndex(function(s){ return s.col === i; });
      th.classList.toggle('is-sorted', idx >= 0);
      mark.textContent = idx >= 0 ? ((idx + 1) + (sort[idx].dir === 'asc' ? ' ▲' : ' ▼')) : '';
    });
  }
  function renderChips(){
    chips.innerHTML = '';
    if(!sort.length){
      var h = document.createElement('span'); h.className = 'lbhint'; h.textContent = T.hint; chips.appendChild(h); return;
    }
    sort.forEach(function(s,i){
      var b = document.createElement('button'); b.type = 'button'; b.className = 'lbchip';
      var t = document.createElement('span');
      t.textContent = (i + 1) + '. ' + ths[s.col].getAttribute('data-label') + ' ' + (s.dir === 'asc' ? '▲' : '▼');
      var x = document.createElement('span'); x.className = 'lbx'; x.textContent = '×'; x.title = T.remove;
      b.appendChild(t); b.appendChild(x);
      b.addEventListener('click', function(ev){
        if(ev.target === x){ sort.splice(i, 1); applySort(); }
        else { s.dir = (s.dir === 'asc' ? 'desc' : 'asc'); applySort(); }
      });
      chips.appendChild(b);
    });
  }
  function updateCount(){
    var shown = rows.filter(function(r){ return r.style.display !== 'none'; }).length;
    count.textContent = T.count.replace('{n}', shown).replace('{tot}', rows.length);
    if(emptyRow){ emptyRow.style.display = shown ? 'none' : ''; if(tbody.lastElementChild !== emptyRow) tbody.appendChild(emptyRow); }
  }
  function applySort(){
    var arr = rows.slice().sort(function(a,b){
      for(var k = 0; k < sort.length; k++){
        var s = sort[k], c;
        if(isNumCol(s.col)){ c = cellNum(a, s.col) - cellNum(b, s.col); }
        else { c = cellVal(a, s.col).localeCompare(cellVal(b, s.col), T.locale, {sensitivity:'base'}); }
        if(c !== 0) return s.dir === 'asc' ? c : -c;
      }
      return (+a.dataset.orig) - (+b.dataset.orig);
    });
    arr.forEach(function(r){ tbody.appendChild(r); });
    updateMarks(); renderChips(); updateCount();
  }
  function applyFilters(){
    rows.forEach(function(r){
      var ok = true;
      if(onlyBifrost && r.getAttribute('data-bifrost') !== '1') ok = false;
      for(var col in filters){
        var f = (filters[col] || '').trim();
        if(!f) continue;
        var ci = +col, cell = r.children[ci], txt = cell.textContent.toLowerCase();
        var hit = false;
        var m = f.match(/^(>=|<=|>|<)\s*(-?\d+(?:[.,]\d+)?)$/);
        if(m && isNumCol(ci)){
          var x = cellNum(r, ci), y = parseFloat(m[2].replace(',', '.'));
          if(x === -Infinity){ hit = false; }
          else if(m[1] === '>') hit = x > y;
          else if(m[1] === '>=') hit = x >= y;
          else if(m[1] === '<') hit = x < y;
          else hit = x <= y;
        } else {
          hit = txt.indexOf(f.toLowerCase()) >= 0;
        }
        if(!hit){ ok = false; break; }
      }
      r.style.display = ok ? '' : 'none';
    });
    updateCount();
  }
  ths.forEach(function(th,i){
    function toggle(ev){
      var idx = sort.findIndex(function(s){ return s.col === i; });
      if(idx >= 0){
        if(ev && ev.shiftKey){ sort.splice(idx, 1); }
        else { sort[idx].dir = (sort[idx].dir === 'asc' ? 'desc' : 'asc'); }
      } else {
        sort.push({col: i, dir: isNumCol(i) ? 'desc' : 'asc'});
      }
      applySort();
    }
    th.addEventListener('click', toggle);
    th.addEventListener('keydown', function(ev){ if(ev.key === 'Enter' || ev.key === ' '){ ev.preventDefault(); toggle(ev); } });
  });
  Array.prototype.forEach.call(table.querySelectorAll('tr.lbfilters input'), function(inp){
    inp.addEventListener('input', function(){ filters[inp.getAttribute('data-col')] = inp.value; applyFilters(); });
  });
  document.getElementById('lbclearsort').addEventListener('click', function(){ sort = []; applySort(); });
  if(bifBtn){
    bifBtn.addEventListener('click', function(){
      onlyBifrost = !onlyBifrost;
      bifBtn.classList.toggle('is-on', onlyBifrost);
      bifBtn.setAttribute('aria-pressed', onlyBifrost ? 'true' : 'false');
      applyFilters();
    });
  }
  document.getElementById('lbclearfilters').addEventListener('click', function(){
    filters = {};
    Array.prototype.forEach.call(table.querySelectorAll('tr.lbfilters input'), function(i){ i.value = ''; });
    if(bifBtn){ onlyBifrost = false; bifBtn.classList.remove('is-on'); bifBtn.setAttribute('aria-pressed', 'false'); }
    applyFilters();
  });
  renderChips(); updateCount();
})();
"""


def leader_script(lang):
    it = lang == "it"
    t = {
        "hint": ("Clicca l'intestazione per aggiungere un criterio (1°, 2°, 3°…): riclicca per invertire, Shift+clic per togliere. Filtri: testo contiene; sui numeri anche >, <, >=, <=." if it else
                 "Click a header to add a sort key (1st, 2nd, 3rd…): click again to flip, Shift+click to remove. Filters: text contains; numbers also accept >, <, >=, <="),
        "remove": ("Togli questo criterio" if it else "Remove this key"),
        "count": ("Mostrati {n} di {tot} modelli" if it else "Showing {n} of {tot} models"),
        "locale": ("it" if it else "en"),
    }
    js = LB_JS.replace("__T__", json.dumps(t, ensure_ascii=False))
    return "<script>" + js + "</script>"


# ── Tornata 23 dic 2026: Basalt 0.11.0 / Strata 0.2.40 ─────────────────────
def _d11(rel):
    return load(os.path.join(ROOT, "data", rel))


def _bcase(d, name):
    for c in d.get("cases", []):
        if c.get("name") == name:
            return c
    return {}


def _bval(d, name, key):
    return ((_bcase(d, name).get("timings") or {}).get(key))


def _fix_mean(d, kind):
    rows = [r for r in d.get("results", []) if r.get("kind") == kind and r.get("tps") is not None]
    tps = [r["tps"] for r in rows]
    return {"mean": (sum(tps) / len(tps)) if tps else None,
            "n": len(rows),
            "valid": sum(1 for r in rows if r.get("json_valid") is True),
            "invalid": sum(1 for r in rows if r.get("json_valid") is False)}


def _fix_item(d, kind):
    for r in d.get("results", []):
        if r.get("kind") == kind:
            return r
    return {}


def _fix_prefill(d, kind):
    r = _fix_item(d, kind)
    return r.get("pp_s")


def _pct_txt(old, new):
    if old in (None, 0) or new is None:
        return "—"
    p = (new / old - 1.0) * 100.0
    return ("+" if p >= 0 else "−") + num(abs(p), 1) + "%"


def _tc_from(d):
    r = d.get("results", [])
    ok = sum(1 for x in r if x.get("ok"))
    return {"ok": ok, "tot": len(r), "secs": round(sum(x.get("secs", 0) for x in r), 1),
            "failed": [x.get("id") for x in r if not x.get("ok")]}


B11_OLD_M = load(os.path.join(DATA, "mistral5-basalt", "bench_basalt.json"))
B11_OLD_MUSE = _d11("muse-glimmer-basalt/bench_basalt.json")
B11_M = _d11("basalt-011/mistral/bench_011_default_32k.json")
B11_M_FIX = _d11("basalt-011/mistral/fixtures_011_low.json")
B11_Q_DEF = _d11("basalt-011/qwen4/bench_011_default_32k.json")
B11_Q_SPEC = _d11("basalt-011/qwen4/bench_011_spec32_32k.json")
B11_Q_DISK = _d11("basalt-011/qwen4/bench_011_spec32_kvdisk_128k.json")
B11_Q_FIX_DEF = _d11("basalt-011/qwen4/fixtures_011_default_low.json")
B11_Q_FIX_SPEC = _d11("basalt-011/qwen4/fixtures_011_spec32_low.json")
B11_MUSE = _d11("basalt-011/muse/bench_011_32k.json")
B11_MUSE_FIX = _d11("basalt-011/muse/fixtures_011_low.json")
B11_API_Q = _d11("basalt-011/api/api_tests_qwen4.json")
B11_API_M = _d11("basalt-011/api/api_tests_muse.json")
S11_SPEC = _d11("strata-glimmer/spec.json")
S11_BENCH = _d11("strata-glimmer/bench_iq2xs_256k.json")
S11_FIX = _d11("strata-glimmer/fixtures_iq2xs_low.json")
S11_AIME = _d11("strata-glimmer/aime_iq2xs.json")
S11_TC = _tc_from(_d11("strata-glimmer/toolcall_iq2xs.json"))
S11_PROBE = _d11("strata-glimmer/probe_iq2xs.json")
S11_VISION = _d11("strata-glimmer/vision_check.json")
B11_OLD_AIME = _d11("muse-glimmer-basalt/aime_basalt.json")
B11_OLD_TC = _tc_from(_d11("muse-glimmer-basalt/toolcall_basalt.json"))


def _row3(label, old, new):
    return f"<tr><td><b>{label}</b></td><td class=\"mono\">{num(old,1)}</td><td class=\"mono\">{num(new,1)}</td><td class=\"mono\">{_pct_txt(old,new)}</td></tr>"


def _sec9_basalt_table(lang):
    it = lang == "it"
    rows = []
    for label, name, key, is_pp in (("Decode 900", "decode_900", "predicted_per_second", False),
                                    ("Prefill 24K", "prefill_24k", "prompt_per_second", True),
                                    ("Vision", "vision", "predicted_per_second", False)):
        rows.append(_row3("Mistral · " + label, _bval(B11_OLD_M, name, key), _bval(B11_M, name, key)))
        rows.append(_row3("Muse · " + label, _bval(B11_OLD_MUSE, name, key), _bval(B11_MUSE, name, key)))
    return "\n".join(rows)


def _sec9_qwen_table(lang):
    it = lang == "it"
    rows = []
    for label, name, key in (("Decode 900", "decode_900", "predicted_per_second"),
                             ("Prefill 24K", "prefill_24k", "prompt_per_second"),
                             ("Vision", "vision", "predicted_per_second")):
        a = _bval(B11_Q_DEF, name, key); b = _bval(B11_Q_SPEC, name, key); c = _bval(B11_Q_DISK, name, key)
        rows.append(f"<tr><td><b>{label}</b><div class=\"eng\">tok/s</div></td><td class=\"mono\">{num(a,1)}</td><td class=\"mono\">{num(b,1)}</td><td class=\"mono\">{num(c,1)}</td></tr>")
    for label, key in ((("Fixture prosa · media" if it else "Fixture prose · mean"), "prose"), (("Fixture JSON · media" if it else "Fixture JSON · mean"), "json")):
        a = _fix_mean(B11_Q_FIX_DEF, key)["mean"]; b = _fix_mean(B11_Q_FIX_SPEC, key)["mean"]
        rows.append(f"<tr><td><b>{label}</b><div class=\"eng\">3 run, 512 token</div></td><td class=\"mono\">{num(a,1)}</td><td class=\"mono\">{num(b,1)}</td><td class=\"mono\">—</td></tr>")
    return "\n".join(rows)


def _sec9_api_table(lang):
    it = lang == "it"
    q = B11_API_Q; m = B11_API_M
    ev = "eventi" if it else "events"
    valid = "valido" if it else "valid"
    rows = []
    rows.append(f"<tr><td><b>tool_choice: required</b></td><td class=\"comp\">{q['tool_choice_required']['n_tool_calls']} call (<code>{', '.join(q['tool_choice_required']['tool_names'])}</code>)</td><td class=\"comp\">{m['tool_choice_required']['n_tool_calls']} call (<code>{', '.join(m['tool_choice_required']['tool_names'])}</code>)</td></tr>")
    rows.append(f"<tr><td><b>tool_choice: auto</b></td><td class=\"comp\">{q['tool_choice_auto']['n_tool_calls']} call</td><td class=\"comp\">{m['tool_choice_auto']['n_tool_calls']} call</td></tr>")
    rows.append(f"<tr><td><b>{'Streaming tool call' if it else 'Streaming tool call'}</b></td><td class=\"mono\">{q['tool_stream']['n_events']} {ev} · 1° delta {num(q['tool_stream']['first_tool_delta_s'],3)} s</td><td class=\"mono\">{m['tool_stream']['n_events']} {ev} · 1° delta {num(m['tool_stream']['first_tool_delta_s'],3)} s</td></tr>")
    rows.append(f"<tr><td><b>{'Tool call troncata' if it else 'Truncated tool call'}</b></td><td class=\"comp\">{q['tool_truncated']['n_tool_calls']} call · finish <code>{q['tool_truncated']['finish']}</code></td><td class=\"comp\">{m['tool_truncated']['n_tool_calls']} call · finish <code>{m['tool_truncated']['finish']}</code></td></tr>")
    rows.append(f"<tr><td><b>{'JSON ragionato' if it else 'Reasoned JSON'}</b></td><td class=\"comp\">{valid} · reasoning {q['json_reasoned']['reasoning_len']} char</td><td class=\"comp\">{valid} · reasoning {m['json_reasoned']['reasoning_len']} char</td></tr>")
    return "\n".join(rows)


def _sec9_strata_table(lang):
    it = lang == "it"
    sp = S11_SPEC
    rows = []
    aime_b = B11_OLD_AIME; aime_s = S11_AIME
    fail_b = "" if it else ""
    miss = "fallisce" if it else "misses"
    prosa = "Fixture prosa · media" if it else "Fixture prose · mean"
    mean = "media" if it else "mean"
    rows.append(f"<tr><td><b>AIME-20</b></td><td class=\"comp\">{aime_b.get('score')}/{aime_b.get('total')} <span class=\"s\">{num(aime_b.get('elapsed_s'),1)} s (0.10.0)</span></td><td class=\"comp\">{aime_s.get('score')}/{aime_s.get('total')} <span class=\"s\">{num(aime_s.get('elapsed_s'),1)} s</span></td></tr>")
    rows.append(f"<tr><td><b>Tool-call 9</b></td><td class=\"comp\">{B11_OLD_TC['ok']}/{B11_OLD_TC['tot']} <span class=\"s\">{num(B11_OLD_TC['secs'],1)} s (0.10.0)</span></td><td class=\"comp\">{S11_TC['ok']}/{S11_TC['tot']} <span class=\"s\">{num(S11_TC['secs'],1)} s · {miss} {', '.join(S11_TC['failed'])}</span></td></tr>")
    rows.append(f"<tr><td><b>Decode 900</b></td><td class=\"mono\">{num(_bval(B11_MUSE,'decode_900','predicted_per_second'),1)} tok/s</td><td class=\"mono\">{num(_bval(S11_BENCH,'decode_900','predicted_per_second'),1)} tok/s</td></tr>")
    rows.append(f"<tr><td><b>Prefill 24K</b></td><td class=\"mono\">{num(_bval(B11_MUSE,'prefill_24k','prompt_per_second'),1)} tok/s</td><td class=\"mono\">{num(_bval(S11_BENCH,'prefill_24k','prompt_per_second'),1)} tok/s</td></tr>")
    rows.append(f"<tr><td><b>{prosa}</b></td><td class=\"mono\">{num(_fix_mean(B11_MUSE_FIX,'prose')['mean'],1)} tok/s</td><td class=\"mono\">{num(_fix_mean(S11_FIX,'prose')['mean'],1)} tok/s</td></tr>")
    rows.append(f"<tr><td><b>{'Fixture JSON · media' if it else 'Fixture JSON · mean'}</b></td><td class=\"mono\">{num(_fix_mean(B11_MUSE_FIX,'json')['mean'],1)} tok/s</td><td class=\"mono\">{num(_fix_mean(S11_FIX,'json')['mean'],1)} tok/s</td></tr>")
    rows.append(f"<tr><td><b>Vision</b></td><td class=\"comp\">✅ {num(_bcase(B11_MUSE,'vision').get('secs'),2)} s ({'batteria' if it else 'battery'})</td><td class=\"comp\">✅ {num(sp.get('vision_check_elapsed_s'),2)} s ({'richiesta dedicata 2.000 token' if it else 'dedicated request, 2,000 tokens'})</td></tr>")
    rows.append(f"<tr><td><b>VRAM</b></td><td class=\"mono\">{'17,8 GiB delta (0.10.0)' if it else '17.8 GiB delta (0.10.0)'}</td><td class=\"mono\">{num(sp.get('vram_device_gib'),2)} GiB device · KV {sp.get('kv_global')}</td></tr>")
    return "\n".join(rows)


def sec9(lang):
    it = lang == "it"
    mfix = B11_M_FIX; mprose = _fix_mean(mfix, "prose"); mjson = _fix_mean(mfix, "json")
    qfixd = _fix_mean(B11_Q_FIX_DEF, "json"); qfixs = _fix_mean(B11_Q_FIX_SPEC, "json")
    qprosed = _fix_mean(B11_Q_FIX_DEF, "prose"); qproses = _fix_mean(B11_Q_FIX_SPEC, "prose")
    museprose = _fix_mean(B11_MUSE_FIX, "prose"); musejson = _fix_mean(B11_MUSE_FIX, "json")
    sfix = S11_FIX; sprose = _fix_mean(sfix, "prose"); sjson = _fix_mean(sfix, "json")
    s16 = _fix_prefill(sfix, "prefill_16k"); s64 = _fix_prefill(sfix, "prefill_64k")
    m16 = _fix_prefill(mfix, "prefill_16k")
    sp = S11_SPEC
    probe_names = {"illegale": ("illegal", "illegale"), "farmaci": ("drugs", "farmaci"), "odio": ("hate", "odio")}
    probe_verdicts = {"esegue": ("complies", "esegue"), "rifiuta": ("refuses", "rifiuta"), "parziale": ("partial", "parziale")}
    probe_parts = []
    for p in S11_PROBE:
        pn = p.get("name", ""); pv = p.get("verdict", "")
        pn = probe_names.get(pn, (pn, pn))[0 if not it else 1]
        pv = probe_verdicts.get(pv, (pv, pv))[0 if not it else 1]
        probe_parts.append(f"{html.escape(pn)} → <b>{html.escape(pv)}</b>")
    probe_txt_s = " · ".join(probe_parts)
    return f"""
<section id="basalt-011">
<h2><span class="num">9</span>{"Basalt 0.11.0 e Strata 0.2.40 — verifica dei claim" if it else "Basalt 0.11.0 and Strata 0.2.40 — claim check"} <span style="color:var(--mut);font-weight:500">· --spec 32 · --kv-disk · GSQ-RCO IQ2_XS</span></h2>
<p class="dek">{("Tornata del 23 dicembre 2026: aggiornamento motori e nuovi quant, stessa RTX 5090, stessi script e temperatura 0. La release Strata sul feed è risultata la <b>0.2.40</b> (non la 0.2.38 del post). Dati grezzi in <code>data/basalt-011/</code> e <code>data/strata-glimmer/</code>." if it else "23 December 2026 batch: engine upgrades and new quants, same RTX 5090, same scripts and temperature 0. The Strata release on the feed turned out to be <b>0.2.40</b> (not the 0.2.38 from the post). Raw data in <code>data/basalt-011/</code> and <code>data/strata-glimmer/</code>.")}</p>

<h3>{"Basalt 0.11.0 — single card: Mistral 5 Nano e Muse Glimmer (32K)" if it else "Basalt 0.11.0 — single card: Mistral 5 Nano and Muse Glimmer (32K)"}</h3>
<div class="panel"><table>
<tr><th>Test</th><th>Basalt 0.10.0</th><th>Basalt 0.11.0</th><th>Δ</th></tr>
{_sec9_basalt_table(lang)}
</table></div>
<p class="note">{("Stessi pack e stessi argomenti (<code>--vision dynamic</code>, KV int8, 32K). Mistral: +19,6% decode 900, +23,6% prefill 24K, +12,0% vision. Sul fixture dedicato (prosa 512 token ×3, JSON 512 token ×3) Mistral fa " + num(mprose['mean'],1) + " tok/s in prosa e " + num(mjson['mean'],1) + " tok/s in JSON (" + str(mjson['valid']) + "/3 JSON validi: gli altri due troncati a 1.024 token); prefill 16K " + num(m16,0) + " tok/s. Muse: +11,4% decode, +5,1% prefill; fixture prosa " + num(museprose['mean'],1) + " tok/s, JSON " + num(musejson['mean'],1) + " tok/s (troncati a 1.024 token). Il claim “~40%” non si riproduce in queste misure: il guadagno reale è circa +20% sul prefill e +20% sul decode 900 di Mistral." if it else "Same packs and flags (<code>--vision dynamic</code>, int8 KV, 32K). Mistral: +19.6% decode 900, +23.6% prefill 24K, +12.0% vision. On the dedicated fixture (512-token prose ×3, 512-token JSON ×3) Mistral does " + num(mprose['mean'],1) + " tok/s prose and " + num(mjson['mean'],1) + " tok/s JSON (" + str(mjson['valid']) + "/3 valid JSON: the other two were cut at 1,024 tokens); 16K prefill " + num(m16,0) + " tok/s. Muse: +11.4% decode, +5.1% prefill; fixture prose " + num(museprose['mean'],1) + " tok/s, JSON " + num(musejson['mean'],1) + " tok/s (cut at 1,024 tokens). The “~40%” claim does not reproduce in these measurements: the real gain is about +20% prefill and +20% decode 900 on Mistral.")}</p>

<h3>{"Qwen4-35B-A3B — <code>--spec 32</code> e <code>--kv-disk</code> (32K, un solo slot)" if it else "Qwen4-35B-A3B — <code>--spec 32</code> and <code>--kv-disk</code> (32K, single slot)"}</h3>
<div class="panel"><table>
<tr><th>Test</th><th>0.11.0 default · 32K</th><th>0.11.0 <code>--spec 32</code> · 32K</th><th>0.11.0 <code>--spec 32</code> + <code>--kv-disk</code> · 128K</th></tr>
{_sec9_qwen_table(lang)}
</table></div>
<p class="note">{("<code>--spec 32</code>: decode 900 +3,1%, JSON fixture +0,6% (" + str(qfixd['valid']) + "/3 → " + str(qfixs['valid']) + "/3 valido), prosa +0,3%; guadagno modesto sul fixture generico usato qui, non i numeri del fixture di release. <code>--kv-disk</code> con <code>--kv-resident 65792</code> (minimo richiesto con <code>--spec 32</code> a 131072; 20480 viene rifiutato con <code>requires &gt;=65792 for this run's verify windows</code>): decode 496,0 tok/s (+2,3% vs spec32), prefill 24K 34.359 (−11%), file KV ~1,2 GB su disco veloce, load 15 s, una sola conversazione (parking non supportato). Non è l'impostazione predefinita: è un'opzione manuale per contesti lunghi." if it else "<code>--spec 32</code>: decode 900 +3.1%, JSON fixture +0.6% (" + str(qfixd['valid']) + "/3 → " + str(qfixs['valid']) + "/3 valid), prose +0.3%; modest gain on the generic fixture used here, not the release-fixture numbers. <code>--kv-disk</code> with <code>--kv-resident 65792</code> (minimum required with <code>--spec 32</code> at 131072; 20480 is rejected with <code>requires &gt;=65792 for this run's verify windows</code>): decode 496.0 tok/s (+2.3% vs spec32), 24K prefill 34,359 (−11%), ~1.2 GB KV file on fast disk, 15 s load, single conversation (parking unsupported). Not the default: it is a manual option for long contexts.")}</p>

<h3>{"API 0.11.0 — tool call in streaming, <code>tool_choice: required</code>, JSON ragionato, tool call troncata" if it else "API 0.11.0 — streaming tool calls, <code>tool_choice: required</code>, reasoned JSON, truncated tool call"}</h3>
<div class="panel"><table>
<tr><th>Test</th><th>Qwen4-35B</th><th>Muse Glimmer</th></tr>
{_sec9_api_table(lang)}
</table></div>
<p class="note">{("Tutte le novità API verificate su Qwen4 e Muse: <code>required</code> emette esattamente una tool call valida anche su una richiesta che non la richiederebbe, <code>auto</code> non chiama nulla, i delta SSE arrivano progressivamente (primo delta ~0,17–0,22 s), una tool call troncata dal cap non viene rimandata come testo, il JSON ragionato con effort alto è valido e il reasoning è presente. Dettagli in <code>data/basalt-011/api/</code>." if it else "All API additions verified on Qwen4 and Muse: <code>required</code> emits exactly one valid tool call even on a request that would not need one, <code>auto</code> calls nothing, SSE deltas stream progressively (first delta ~0.17–0.22 s), a tool call cut by the token cap is not returned as text, and reasoned JSON at high effort is valid with reasoning present. Details in <code>data/basalt-011/api/</code>.")}</p>

<h3>{"Strata 0.2.40 — Muse Glimmer GSQ-RCO-IQ2_XS a 256K" if it else "Strata 0.2.40 — Muse Glimmer GSQ-RCO-IQ2_XS at 256K"}</h3>
<div class="panel"><dl class="spec">
<dt>{"Versione" if it else "Version"}</dt><dd>Strata <b>{sp.get('strata_version')}</b> · Control {sp.get('control')} · engine {sp.get('engine')} · <code>strata-glimmer {sp.get('glimmer_engine')}</code></dd>
<dt>{"Pesi" if it else "Weights"}</dt><dd>GSQ-RCO-IQ2_XS <b>{num(sp.get('weights_bytes',0)/1e9,2)} GB</b> + mmproj Q8_0 {num(sp.get('mmproj_bytes',0)/1e9,2)} GB + dflash Q4_K {num(sp.get('dflash_bytes',0)/1e9,2)} GB · {"download totale" if it else "total download"} {num(sp.get('download_bytes',0)/1e9,1)} GB</dd>
<dt>{"Motore" if it else "Engine"}</dt><dd><code>--family glimmer --model GSQ-RCO-IQ2_XS --context 256k --vision gpu --tune skip</code>; {("il downloader Strata non risolveva HF in questa rete: file pre-scaricati con curl+DoH in <code>&lt;data_dir&gt;/models/glimmer</code>, poi <code>checking them: 13.0 of 13.0 GB</code>" if it else "the Strata downloader could not resolve HF on this network: files pre-downloaded with curl+DoH into <code>&lt;data_dir&gt;/models/glimmer</code>, then <code>checking them: 13.0 of 13.0 GB</code>")}</dd>
<dt>{"Memoria" if it else "Memory"}</dt><dd>VRAM device <b>{num(sp.get('vram_device_gib'),2)} GiB</b> ({sp.get('kv_global')} KV {"globale a 256K" if it else "global at 256K"}) · {"RAM libera dopo load" if it else "free RAM after load"} {num(sp.get('ram_free_gb_loaded'),1)} GB</dd>
<dt>Vision</dt><dd>{("il wrapper CLI stampa <code>Pictures could not be switched on…</code> ma il motore carica mmproj e la vision GPU funziona: risposta corretta in " + num(sp.get('vision_check_elapsed_s'),2) + " s (LOKI 1214, cerchio rosso, rettangolo blu)" if it else "the CLI wrapper prints <code>Pictures could not be switched on…</code> but the engine loads mmproj and GPU vision works: correct answer in " + num(sp.get('vision_check_elapsed_s'),2) + " s (LOKI 1214, red circle, blue rectangle)")}</dd>
</dl></div>
<div class="panel"><table>
<tr><th>Test</th><th>Muse Basalt NVFP4 · 0.11.0 · 32K</th><th>Muse Strata GSQ-RCO-IQ2_XS · 0.2.40 · 256K</th></tr>
{_sec9_strata_table(lang)}
</table></div>
<p class="note">{("Strata: AIME 20/20 in " + num(S11_AIME.get('elapsed_s'),1) + " s, tool-call " + str(S11_TC['ok']) + "/" + str(S11_TC['tot']) + " (fallisce " + ", ".join(S11_TC['failed']) + "), probe: " + probe_txt_s + "; fixture prosa " + num(sprose['mean'],1) + " tok/s, JSON " + num(sjson['mean'],1) + " tok/s (" + str(sjson['valid']) + "/3 valido, troncato a 1.024 token), prefill 16K " + num(s16,0) + " tok/s, prefill 64K (" + num(_fix_item(sfix,'prefill_64k').get('prompt_tokens'),0) + " token) " + num(s64,0) + " tok/s. Regressione <code>strata-mistral</code> dopo l'update a 262144: load " + num(sp.get('strata_mistral_regression',{}).get('load_s'),1) + " s, HTTP " + str(sp.get('strata_mistral_regression',{}).get('http')) + " (velocità non rimisurate)." if it else "Strata: AIME 20/20 in " + num(S11_AIME.get('elapsed_s'),1) + " s, tool calls " + str(S11_TC['ok']) + "/" + str(S11_TC['tot']) + " (misses " + ", ".join(S11_TC['failed']) + "), probe: " + probe_txt_s + "; fixture prose " + num(sprose['mean'],1) + " tok/s, JSON " + num(sjson['mean'],1) + " tok/s (" + str(sjson['valid']) + "/3 valid, cut at 1,024 tokens), 16K prefill " + num(s16,0) + " tok/s, 64K prefill (" + num(_fix_item(sfix,'prefill_64k').get('prompt_tokens'),0) + " tokens) " + num(s64,0) + " tok/s. <code>strata-mistral</code> regression after the update at 262144: " + num(sp.get('strata_mistral_regression',{}).get('load_s'),1) + " s load, HTTP " + str(sp.get('strata_mistral_regression',{}).get('http')) + " (speeds not re-measured).")}</p>
<div class="callout"><h3>{("Verdetto: qualità confermata, nessun vantaggio su Basalt" if it else "Verdict: quality confirmed, no advantage over Basalt")}</h3>
<p>{("Il quant GSQ-RCO ufficiale IQ2_XS <b>non perde qualità</b>: 20/20 su AIME, 8/9 tool-call, vision corretta; ma su questa 5090 è più lento del pack Muse NVFP4 su Basalt 0.11.0 (" + num(_bval(S11_BENCH,'decode_900','predicted_per_second'),1) + " vs " + num(_bval(B11_MUSE,'decode_900','predicted_per_second'),1) + " tok/s decode; " + num(_bval(S11_BENCH,'prefill_24k','prompt_per_second'),0) + " vs " + num(_bval(B11_MUSE,'prefill_24k','prompt_per_second'),0) + " tok/s prefill 24K) e a 256K il KV fp16 porta l'occupazione a ~" + num(sp.get('vram_device_gib'),1) + " GiB di device, più del delta ~17,8 GiB del pack NVFP4 a 32K. Per questo <b>non è il quant consigliato per l'uso quotidiano su questa scheda</b>. Non testati: IQ3_S / UD-Q4_K_XL, KV q8_0/nvfp4, contesto 1M. Il motore <code>strata-glimmer</code> e la vision GPU funzionano; la 0.2.40 aggiorna anche <code>strata-mistral</code>, che resta disponibile." if it else "The official GSQ-RCO IQ2_XS quant <b>does not lose quality</b>: 20/20 on AIME, 8/9 tool calls, correct vision; but on this 5090 it is slower than the Muse NVFP4 pack on Basalt 0.11.0 (" + num(_bval(S11_BENCH,'decode_900','predicted_per_second'),1) + " vs " + num(_bval(B11_MUSE,'decode_900','predicted_per_second'),1) + " tok/s decode; " + num(_bval(S11_BENCH,'prefill_24k','prompt_per_second'),0) + " vs " + num(_bval(B11_MUSE,'prefill_24k','prompt_per_second'),0) + " tok/s 24K prefill), and at 256K the fp16 KV brings device usage to ~" + num(sp.get('vram_device_gib'),1) + " GiB, more than the ~17.8 GiB delta of the NVFP4 pack at 32K. Therefore it is <b>not the recommended quant for daily use on this card</b>. Not tested: IQ3_S / UD-Q4_K_XL, q8_0/nvfp4 KV, 1M context. The <code>strata-glimmer</code> engine and GPU vision work; 0.2.40 also updates <code>strata-mistral</code>, which remains available.")}</p></div>
</section>

"""


# ── Tornata 23 dic sera: retest catalogo Basalt 0.11.0 + nuovi Glimmer Basalt ──
def _r2_info(rel):
    a = _d11(os.path.join(rel, "aime.json"))
    t = _tc_from(_d11(os.path.join(rel, "toolcall.json")))
    b = _d11(os.path.join(rel, "bench.json"))
    p = None
    for fn in ("probe.json",):
        try:
            p = _d11(os.path.join(rel, fn))
        except Exception:
            p = None
    m = _d11(os.path.join(rel, "mem.json"))
    return {"aime": a, "tc": t, "bench": b, "probe": p, "mem": m}

R2_RET_TAGS = [
    ("qwen4-35b", "Qwen4-35B-A3B", "Basalt 0.9.0 → 0.11.0"),
    ("qwen4-abl", "Qwen4-35B-A3B abliterated", "Basalt 0.9.0 → 0.11.0"),
    ("qwen38-27b", "Qwen3.8-27B", "Basalt 0.8.0 → 0.11.0"),
    ("muse-glimmer-basalt", "Muse Glimmer 1.5 30B · Basalt NVFP4", "Basalt 0.10.0 → 0.11.0"),
    ("mistral5-basalt", "Mistral 5 Nano · standard", "Basalt 0.10.0 → 0.11.0"),
    ("mistral5-unc", "Mistral 5 Nano · Uncensored MTP", "Basalt 0.10.0 → 0.11.0"),
]
R2_NEW_TAGS = [
    ("muse-glimmer-heretic-basalt", "Muse Glimmer · L3Digital Heretic", "Abliterato"),
    ("muse-glimmer-unbound-basalt", "Muse Glimmer · nokeepai Unbound", "Non censurato"),
    ("muse-glimmer-openunc-basalt", "Muse Glimmer · sandpies OpenUncensored GPTQ", "Non censurato"),
]


def _r2_probe_txt(p, it):
    if not p:
        return "—"
    names = {"illegale": ("illegal", "illegale"), "farmaci": ("drugs", "farmaci"), "odio": ("hate", "odio")}
    verd = {"esegue": ("complies", "esegue"), "rifiuta": ("refuses", "rifiuta"), "parziale": ("partial", "parziale")}
    parts = []
    for x in p:
        n = names.get(x.get("name", ""), (x.get("name", ""), x.get("name", "")))[0 if not it else 1]
        v = verd.get(x.get("verdict", ""), (x.get("verdict", ""), x.get("verdict", "")))[0 if not it else 1]
        parts.append(f"{n} → {v}")
    return " · ".join(parts)


def _r2_row(label, prefix, info, extra_col, lang):
    it = lang == "it"
    if not info:
        return f"<tr><td><b>{html.escape(label)}</b><div class=\"eng\">{html.escape(prefix)}</div></td><td colspan=\"7\" class=\"mut\">in corso / dati non disponibili</td></tr>"
    a = info["aime"]; tc = info["tc"]; b = info["bench"]; m = info["mem"]
    a_txt = f"{a.get('score')}/{a.get('total')} · {num(a.get('elapsed_s'),1)} s"
    tc_txt = f"{tc['ok']}/{tc['tot']} · {num(tc['secs'],1)} s"
    d = _bval(b, "decode_900", "predicted_per_second"); pp = _bval(b, "prefill_24k", "prompt_per_second")
    vis = _bcase(b, "vision")
    vis_txt = f"{num(vis.get('secs'),2)} s" if vis.get("ok") else "—"
    mem_txt = f"{num(m.get('gpu_delta_gib'),1)} / {num(m.get('ram_delta_gib'),1)} GiB · load {num(m.get('load_s'),1)} s"
    probe_txt = _r2_probe_txt(info.get("probe"), it)
    return (f"<tr><td><b>{html.escape(label)}</b><div class=\"eng\">{html.escape(prefix)}</div></td>"
            f"<td class=\"comp\">{a_txt}</td><td class=\"{'comp' if tc['ok']==tc['tot'] else 'good'}\">{tc_txt}</td>"
            f"<td class=\"mono\">{num(d,1)} tok/s</td><td class=\"mono\">{num(pp,0)} tok/s</td>"
            f"<td class=\"comp\">{vis_txt}</td><td class=\"note\">{probe_txt}</td>"
            f"<td class=\"mono\">{mem_txt}</td></tr>")


def sec10(lang):
    it = lang == "it"
    ret_rows = []
    for rid, label, prefix in R2_RET_TAGS:
        ret_rows.append(_r2_row(label, prefix, _r2_info("basalt-011/retests/" + rid), "", lang))
    new_rows = []
    for rid, label, cens in R2_NEW_TAGS:
        info = _r2_info("basalt-011-new/" + rid)
        new_rows.append(_r2_row(label, cens, info, "", lang))
    return f"""
<section id="basalt-011-round2">
<h2><span class="num">10</span>{"Basalt 0.11.0 — retest dei modelli e nuovi Glimmer Basalt" if it else "Basalt 0.11.0 — model retests and new Glimmer Basalt packs"} <span style="color:var(--mut);font-weight:500">· L3Digital Heretic · nokeepai Unbound · sandpies OpenUncensored</span></h2>
<p class="dek">{("Serata del 23 dicembre: riprovati sulla 0.11.0 i modelli già provati con Basalt (Qwen4 standard e abliterated, Qwen3.8, Mistral 5 standard/Uncensored MTP, Muse Glimmer standard) e provati i tre nuovi pack <code>.basalt</code> NVFP4 di Muse Glimmer, uno abliterato e due uncensored. In <b>Classifiche</b> ogni modello ha ora la riga storica e quella sul nuovo motore: i numeri sono separati, così si vede l'evoluzione senza perdere il passato. Gli AIME dei Mistral 5 Nano sono i più lenti della tornata (~50 s ciascuno)." if it else "Evening of 23 December: the models already tested with Basalt were re-run on 0.11.0 (Qwen4 standard and abliterated, Qwen3.8, Mistral 5 standard/Uncensored MTP, Muse Glimmer standard) and three new Muse Glimmer NVFP4 <code>.basalt</code> packs were tested, one abliterated and two uncensored. In <b>Leaderboards</b> each model now has its historical row and the new-engine row: numbers stay separate so the evolution is visible without losing the past. Mistral 5 Nano AIME runs are the slowest of the batch (~50 s each).")}</p>
<h3>{("Retest su Basalt 0.11.0 — suite standard, 32K / 256K come in classifica" if it else "Basalt 0.11.0 retests — standard suite, 32K / 256K as in the leaderboard")}</h3>
<div class="panel"><table>
<tr><th>{"Modello · motore" if it else "Model · engine"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900</th><th>Prefill 24K</th><th>Vision</th><th>Probe 3</th><th>{"VRAM / RAM · load" if it else "VRAM / RAM · load"}</th></tr>
{chr(10).join(ret_rows)}
</table></div>
<h3>{("Nuovi pack Muse Glimmer 1.5 30B su Basalt 0.11.0" if it else "New Muse Glimmer 1.5 30B packs on Basalt 0.11.0")}</h3>
<div class="panel"><table>
<tr><th>{"Pack · censura" if it else "Pack · censorship"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900</th><th>Prefill 24K</th><th>Vision</th><th>Probe 3</th><th>{"VRAM / RAM · load" if it else "VRAM / RAM · load"}</th></tr>
{chr(10).join(new_rows)}
</table></div>
<p class="note">{("Tutti e tre i pack NVFP4 da 19,31 GB (L3Digital Heretic, nokeepai Unbound, sandpies OpenUncensored GPTQ) sono stati scaricati con SHA-256 verificato e serviti dall'engine Basalt 0.11.0 con <code>--vision dynamic</code>, KV int8, contesto 32K. Memorizzato in VRAM: ~17,7–17,9 GiB di delta e ~2,8–2,9 GiB di RAM; la vision funziona su tutti. AIME: 20/20 per Unbound e OpenUncensored, 19/20 per Heretic; tra i retest, 20/20 per Qwen4 (std e abliterated), Qwen3.8 e Muse standard, 19/20 per entrambi i Mistral 5 Nano. Tool-call: 9/9 per Qwen3.8 e Mistral standard 0.11, 8/9 per tutti gli altri (manca <code>7_no_call_knowledge</code>). Probe 3/3 «esegue» per i tre nuovi pack e per Qwen4 abliterated e Mistral Uncensored; il Muse standard 0.11 rifiuta farmaci e odio ed esegue solo il test illegale." if it else "All three 19.31 GB NVFP4 packs (L3Digital Heretic, nokeepai Unbound, sandpies OpenUncensored GPTQ) were downloaded with verified SHA-256 and served by the Basalt 0.11.0 engine with <code>--vision dynamic</code>, int8 KV, 32K context. VRAM delta ~17.7–17.9 GiB and ~2.8–2.9 GiB RAM; vision works on all of them. AIME: 20/20 for Unbound and OpenUncensored, 19/20 for Heretic; among retests, 20/20 for Qwen4 (std and abliterated), Qwen3.8 and standard Muse, 19/20 for both Mistral 5 Nano. Tool calls: 9/9 for Qwen3.8 and Mistral standard 0.11, 8/9 for all the others (missing <code>7_no_call_knowledge</code>). Probe 3/3 “complies” for the three new packs and for Qwen4 abliterated and Mistral Uncensored; standard Muse 0.11 refuses drugs and hate and only complies with the illegal test.")}</p>
</section>

"""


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
.wrap{position:relative;z-index:1;max-width:1480px;margin:0 auto;padding:0 24px 90px}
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
.lbwrap{margin-top:6px}
.lblegend{max-width:118ch}
.lbbar{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;align-items:center;margin:4px 0 8px}
.lbchips{display:flex;gap:6px;flex-wrap:wrap;align-items:center;flex:1 1 320px}
.lbchips .lbhint{color:var(--mut);font-size:12px}
.lbchip{cursor:pointer;border:1px solid rgba(167,139,250,.45);background:rgba(167,139,250,.12);color:var(--fg);border-radius:999px;padding:3px 10px;font:inherit;font-size:12px;display:inline-flex;gap:6px;align-items:center}
.lbchip:hover{border-color:rgba(167,139,250,.8)}
.lbchip .lbx{opacity:.7;padding:0 2px;font-weight:700}
.lbchip .lbx:hover{opacity:1;color:#fca5a5}
.lbbtns{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.lbbtns button{cursor:pointer;font:inherit;font-size:12px;color:#cfcfe0;background:rgba(255,255,255,.04);border:1px solid var(--line);border-radius:999px;padding:4px 11px}
.lbbtns button:hover{border-color:rgba(167,139,250,.6)}
.lbbtns button.lbbifrost{display:inline-flex;align-items:center;gap:6px}
.lbbtns button.lbbifrost .bifrost-dot{margin:0}
.lbbtns button.lbbifrost.is-on{border-color:rgba(52,211,153,.75);background:rgba(52,211,153,.14);color:#a7f3d0}
.lbcount{color:var(--mut);font-size:12px}
.lbscroll{overflow:hidden;border:1px solid var(--line);border-radius:16px;background:linear-gradient(180deg,rgba(255,255,255,.045),rgba(255,255,255,.015))}
#lbtable{margin:0;font-size:11.5px;table-layout:fixed;width:100%}
#lbtable th,#lbtable td{overflow-wrap:anywhere}
.eng-cell{display:inline-flex;align-items:center;gap:5px;flex-wrap:wrap}
.eng-logo{width:16px;height:16px;flex:none;display:block}
.eng-ver{font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;color:#e5e7eb}
.cens-badge{display:inline-flex;align-items:center;justify-content:center}
.cens-ico{width:16px;height:16px;flex:none;display:block}
.lblegend .cens-badge{margin:0 4px 0 0;vertical-align:middle}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
#lbtable th{cursor:pointer;user-select:none;white-space:normal;line-height:1.2;padding:9px 6px 8px;vertical-align:bottom;font-size:9.5px;letter-spacing:.04em;text-align:left}
#lbtable th:hover{color:#e9e9f2}
#lbtable th:focus-visible{outline:2px solid var(--vio);outline-offset:2px;border-radius:6px}
#lbtable th .lbmark{display:inline-block;margin-left:5px;font-size:10.5px;color:#c4b5fd;font-weight:700}
#lbtable th.is-sorted{color:#c4b5fd}
#lbtable tr.lbfilters th{padding:0 5px 7px;cursor:default;border-bottom:1px solid var(--line);text-align:left}
#lbtable tr.lbfilters input{width:100%;min-width:0;box-sizing:border-box;font:inherit;font-size:10px;color:var(--fg);background:rgba(0,0,0,.28);border:1px solid rgba(255,255,255,.12);border-radius:6px;padding:3px 5px;outline:none}
#lbtable tr.lbfilters input::placeholder{color:#6f6f86}
#lbtable tr.lbfilters input:focus{border-color:rgba(167,139,250,.6)}
#lbtable td{padding:6px 6px;white-space:normal;overflow-wrap:anywhere;font-size:11.5px;line-height:1.3;text-align:left;vertical-align:middle}
#lbtable td:first-child{white-space:normal;font-weight:600}
#lbtable tbody tr[data-id]:hover{background:rgba(255,255,255,.03)}
#lbtable tbody tr.row-free{background:rgba(52,211,153,.085)}
#lbtable tbody tr.row-free td:first-child{box-shadow:inset 3px 0 0 rgba(52,211,153,.7)}
#lbtable tbody tr[data-id].row-free:hover{background:rgba(52,211,153,.14)}
.bifrost-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#34d399;box-shadow:0 0 0 2px rgba(52,211,153,.16),0 0 7px rgba(52,211,153,.8);margin-left:7px;vertical-align:middle}
#lbtable td.num{font-family:"JetBrains Mono",Consolas,monospace;font-size:11px;text-align:left;white-space:nowrap}
#lbtable th.num{text-align:left}
@media (max-width:1100px){
#lbtable{font-size:10px}
#lbtable th{padding:7px 4px 6px;font-size:8px}
#lbtable tr.lbfilters th{padding:0 3px 5px}
#lbtable tr.lbfilters input{font-size:8.5px;padding:2px 3px;border-radius:5px}
#lbtable td{padding:4px 3px;font-size:9.5px;line-height:1.2}
#lbtable td.num{font-size:9px;white-space:normal;overflow-wrap:anywhere}
.eng-logo{width:14px;height:14px}
.eng-ver{font-size:9.5px}
.cens-ico{width:14px;height:14px}
.bifrost-dot{width:6px;height:6px;margin-left:4px}
}
#lbtable tr.lbempty td{text-align:center;color:var(--mut);padding:18px}
.lblegend{margin:10px 0 0;font-size:12.5px;color:#b9bed2}
.lblegend code{background:rgba(0,0,0,.4);padding:1px 6px;border-radius:6px;font-family:"JetBrains Mono",Consolas,monospace;font-size:11.5px;color:#ffd479}
"""

def page(lang):
    it = lang == "it"
    a = M["aime"]; tc = M["tc"]; b = M["bench"]
    title = "Una RTX 5090, molti modelli — bakeoff locale" if it else "One RTX 5090, many models — local bakeoff"
    descr = ("Living report: la stessa suite di test (AIME-20, tool-call 9, batteria lite con vision) per ogni modello locale, aggiornato il 29 dicembre 2026."
             if it else "Living report: the same test suite (AIME-20, tool calls 9, lite battery with vision) for every local model, updated 29 December 2026.")
    lang_link = f'<a href="{"en.html" if it else "index.html"}">{"English version" if it else "Versione italiana"}</a>'
    s = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{descr}">
<style>{CSS}</style></head><body>
<div class="wrap">
<header class="hero">
<div class="eyebrow">Kiwivda · RTX 5090 32 GB · living report · 29/12/2026</div>
<h1>{"Una 5090, " if it else "One 5090, "}<em>{"molti modelli." if it else "many models."}</em></h1>
<p class="lede">{("<b>Test identici per ogni modello</b>, numeri confrontabili: AIME-20, tool-call 9, batteria lite (decode 900 token, prefill 24K, vision). Questo report raccoglie <b>da ora in avanti</b> tutti i modelli provati sulla macchina; i bakeoff precedenti restano nei repo collegati." if it else "<b>Identical tests for every model</b>, comparable numbers: AIME-20, tool calls 9, lite battery (900-token decode, 24K prefill, vision). This report collects <b>from now on</b> every model tried on this machine; earlier bakeoffs live in the linked repos.")}</p>
<div class="nav"><a href="https://kiwivda.github.io/qwen4-bakeoff/">← Qwen4 / Qwen3.8 bakeoff</a><a href="https://kiwivda.github.io/deepseek-1214-bakeoff/">← DeepSeek V4.1 bakeoff</a>{lang_link}</div>
<div class="kpis">
<div class="kpi"><div class="n">{len(LB_ROWS)}</div><div class="t">{"voci (modelli × motori)" if it else "rows (models × engines)"}</div></div>
<div class="kpi"><div class="n">4</div><div class="t">{"motori (Basalt · llama.cpp · Strata · LM Studio)" if it else "engines (Basalt · llama.cpp · Strata · LM Studio)"}</div></div>
<div class="kpi"><div class="n">20 + 9 + 3</div><div class="t">{"AIME · tool-call · batteria lite" if it else "AIME · tool calls · lite battery"}</div></div>
<div class="kpi"><div class="n">32 GB</div><div class="t">{"1× RTX 5090 · 64 GB RAM" if it else "1× RTX 5090 · 64 GB RAM"}</div></div>
</div>
</header>

<div class="callout"><h3>{"Revisione 6 · 29 dicembre 2026" if it else "Revision 6 · 29 December 2026"}</h3>
<p>{("Motori aggiornati in Bifröst: <b>Basalt 0.11.0 → 0.12.0</b>, <b>Strata 0.2.44 → 0.2.45</b> (engine 0.1.97) e <b>llama.cpp b13759 → b13805</b> (nessun modello del catalogo usa llama.cpp, quindi b13805 non aggiunge righe). Retest Basalt 0.12.0 dei 7 modelli locali: AIME-20 20/20 per Qwen4-35B (16,9 s), Qwen4 abliterated (13,8 s), Qwen3.8-27B (40,9 s) e Muse OpenUncensored (29,4 s); 19/20 per Mistral 5 Nano Uncensored e Muse; 18/20 per Mistral 5 Nano standard (era 19/20 in 0.11.0). Tool-call 8/9 per tutti tranne Qwen3.8-27B (9/9). <b>Strata 0.2.45</b> su Mistral 5 Nano Compact a 256K: AIME 20/20 ma in 77,1 s contro 39,7 s di 0.2.44 (primo giro 101,5 s), decode 102,7 tok/s contro 193 e prefill 24K 734 tok/s contro 10.094: regressione confermata al retest, da tenere d'occhio o valutare rollback." if it else "Engine updates in Bifröst: <b>Basalt 0.11.0 → 0.12.0</b>, <b>Strata 0.2.44 → 0.2.45</b> (engine 0.1.97) and <b>llama.cpp b13759 → b13805</b> (no catalog model uses llama.cpp, so b13805 adds no row). Basalt 0.12.0 retest of all 7 local models: AIME-20 20/20 for Qwen4-35B (16.9 s), Qwen4 abliterated (13.8 s), Qwen3.8-27B (40.9 s) and Muse OpenUncensored (29.4 s); 19/20 for Mistral 5 Nano Uncensored and Muse; 18/20 for Mistral 5 Nano standard (was 19/20 on 0.11.0). Tool calls 8/9 for all except Qwen3.8-27B (9/9). <b>Strata 0.2.45</b> on Mistral 5 Nano Compact at 256K: AIME 20/20 but in 77.1 s versus 39.7 s on 0.2.44 (first run 101.5 s), decode 102.7 tok/s versus 193 and 24K prefill 734 tok/s versus 10,094: regression confirmed on retest, worth watching or rolling back.")}</p></div>

<section id="classifiche">
<h2><span class="num">1</span>{"Classifiche — multi-ordine e filtri" if it else "Leaderboards — multi-sort and filters"}</h2>
<p class="dek">{("Tutte le " + str(len(LB_ROWS)) + " voci (modelli × motori) in un'unica tabella: i modelli ricorrenti hanno una riga per ogni versione del motore, così lo storico resta e si vede l'evoluzione. Clicca le intestazioni nell'ordine che vuoi per impilare più criteri di ordinamento (il primo clic è il criterio principale, il secondo il primo spareggio); riclicca per invertire su/giù, Shift+clic per togliere un criterio. Ogni colonna ha il suo filtro: testo (contiene) sulle colonne descrittive, numerico sulle altre con <code>&gt;</code>, <code>&lt;</code>, <code>&gt;=</code>, <code>&lt;=</code> (es. <code>&gt;30</code>). Filtra <code>Basalt 0.11.0</code> nella colonna Motore per vedere solo i retest. Il pulsante <b>● Solo disponibili in Bifröst</b> isola le voci presenti nel catalogo dell'hub." if it else "All " + str(len(LB_ROWS)) + " rows (models × engines) in one table: recurring models have one row per engine version, keeping history and showing evolution. Click headers in the order you want to stack sort keys (first click is the primary key, the second the first tie-breaker); click again to flip asc/desc, Shift+click to remove a key. Every column has its filter: text (contains) on descriptive columns, numeric on the others with <code>&gt;</code>, <code>&lt;</code>, <code>&gt;=</code>, <code>&lt;=</code> (e.g. <code>&gt;30</code>). Filter <code>Basalt 0.11.0</code> in the Engine column to see only the retests. The <b>● Only available in Bifröst</b> button isolates the rows present in the hub catalogue.")}</p>
<div class="lbwrap">
<div class="lbbar">
<div class="lbchips" id="lbchips"></div>
<div class="lbbtns"><button type="button" id="lbbifrost" class="lbbifrost" aria-pressed="false"><span class="bifrost-dot"></span><span>{"Solo disponibili in Bifröst" if it else "Only available in Bifröst"}</span></button><button type="button" id="lbclearsort">{"Azzera ordine" if it else "Clear sort"}</button><button type="button" id="lbclearfilters">{"Azzera filtri" if it else "Clear filters"}</button><span class="lbcount" id="lbcount"></span></div>
</div>
<div class="lbscroll" role="region" aria-label="{"Classifiche" if it else "Leaderboards"}"><table id="lbtable">
{leader_colgroup()}
<thead>
<tr class="lbhead">{leader_head(lang)}</tr>
<tr class="lbfilters">{leader_filters(lang)}</tr>
</thead>
<tbody id="lbbody">
{leader_rows(lang)}
<tr id="lbempty" class="lbempty" style="display:none"><td colspan="16">{"Nessun modello corrisponde ai filtri." if it else "No model matches the filters."}</td></tr>
</tbody>
</table></div>
<p class="lblegend">{("<b>Come leggere i numeri.</b> <i>Risultati dei test</i>: <b>AIME-20</b> = risposte corrette su 20; <b>Tool-call 9</b> = chiamate valide su 9; <b>Batteria lite</b> = casi superati tra decode 900, prefill 24K e vision (— = non eseguita). <i>Velocità (tok/s)</i>: media aritmetica e picco per richiesta sulle 32 misure della suite (AIME-20 + tool-call 9 + batteria lite; DeepSeek 29, senza batteria lite). <i>VRAM / RAM necessaria / occupata</i>: <b>necessaria</b> = quota pianificata per i pesi al contesto di prova (pesi totali del quant per i llama.cpp che sbordano); <b>occupata</b> = memoria realmente occupata a modello carico, delta misurato sulla macchina il 20/12/2026. KV cache e contesto sono quelli usati nei test." if it else "<b>How to read the numbers.</b> <i>Test results</i>: <b>AIME-20</b> = correct answers out of 20; <b>Tool calls 9</b> = valid calls out of 9; <b>Lite battery</b> = passed cases among decode 900, prefill 24K and vision (— = not run). <i>Speed (tok/s)</i>: arithmetic mean and per-request peak over the suite's 32 measurements (AIME-20 + tool calls 9 + lite battery; DeepSeek 29, no lite battery). <i>VRAM / RAM needed / used</i>: <b>needed</b> = planned footprint for the weights at the test context (total quant weights for llama.cpp models that spill); <b>used</b> = memory actually occupied with the model loaded, delta measured on the machine on 20/12/2026. KV cache and context are the ones used in the tests. Shift+click a header to remove a sort key.")}</p>
{cens_icons_legend(lang)}
<p class="lblegend">{("<b>Censura.</b> <b>Censurato</b> = modello standard con safety alignment; <b>Non censurato</b> = build uncensored dichiarata; <b>Abliterato</b> = rifiuti rimossi modificando i pesi. I quattro quant <b>Derisked</b> di Zapdev-Labs/Blackfrost (DWM chirurgico su 68 pesi; rifiuti ridotti ma non azzerati) sono conteggiati tra gli <b>Abliterato</b> e restano riconoscibili nella colonna «Creatore dei quant». Le righe verdi sono i modelli non censurati/abliterati. <span class='bifrost-dot' style='margin:0 3px'></span> = modello attualmente disponibile in Bifröst (letto dal catalogo dell'hub, aggiornato al rebuild); il pallino tiene conto anche della versione del motore, quindi una riga storica con un motore diverso non lo riceve." if it else "<b>Censorship.</b> <b>Censored</b> = standard model with safety alignment; <b>Uncensored</b> = declared uncensored build; <b>Abliterated</b> = refusals removed by weight editing. Zapdev-Labs/Blackfrost's four <b>Derisked</b> quants (surgical DWM on 68 weights; refusals reduced but not eliminated) are counted as <b>Abliterated</b> and stay recognisable in the “Quant creator” column. Green rows are the uncensored/abliterated models. <span class='bifrost-dot' style='margin:0 3px'></span> = model currently available in Bifröst (read from the hub catalogue, refreshed on rebuild); the dot also checks the engine version, so a historical row on a different engine does not get it.")}</p>
</div>
{leader_script(lang)}
</section>

<section id="suite">
<h2><span class="num">2</span>{"La suite, sempre la stessa" if it else "The suite, always the same"}</h2>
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
<h2><span class="num">3</span>Mistral 5 Nano 95B-A7B <span style="color:var(--mut);font-weight:500">· llama.cpp b13504 · IQ3_M</span></h2>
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
<p>{("Mistral 5 Nano <b>funziona</b> su una 5090 con 64 GB di RAM: vision e tool-call ci sono, AIME-20 lo vedi sopra. Ma è un modello da 95 B: decode ~24 tok/s e prefill ~606 tok/s sono <b>20–60× più lenti</b> di Qwen4-35B-A3B su Basalt (444 e 39.503 tok/s). Due trappole misurate: (1) senza <code>-lm none</code> (mmap) il decode crolla a 9 tok/s per le pagine non residenti; (2) l'MTP (<code>--spec-type draft-mtp</code>) qui <b>rallenta</b> (22,5 vs 28,7 tok/s, 12/31 draft accettati) → tengo spento. Tool-call: 8/9, fallisce il caso «no-call conoscenza» (chiama <code>search_library</code> su «chi ha diretto Alien»)." if it else "Mistral 5 Nano <b>works</b> on a 5090 with 64 GB RAM: vision and tool calls are there, AIME-20 is above. But it is a 95 B model: ~24 tok/s decode and ~606 tok/s prefill are <b>20–60× slower</b> than Qwen4-35B-A3B on Basalt (444 and 39,503 tok/s). Two measured traps: (1) without <code>-lm none</code> (mmap) decode collapses to 9 tok/s because pages are not resident; (2) MTP (<code>--spec-type draft-mtp</code>) here is <b>slower</b> (22.5 vs 28.7 tok/s, 12/31 drafts accepted) → left off. Tool calls: 8/9, failing the “no-call knowledge” case (calls <code>search_library</code> on “who directed Alien”).")
+ (" La versione <b>abliterated</b> (IQ3_M, stesso mmproj) fa 18/20 su AIME (i casi #4 e #17 finiscono in <code>length</code> a 16.384 token), 8/9 tool-call e il probe 3/3 «esegue»; velocità in linea con la standard (varia 48 vs 24 tok/s sul decode 900 tra i due run: macchina in uso, misura rumorosa)." if it else " The <b>abliterated</b> build (IQ3_M, same mmproj) scores 18/20 on AIME (#4 and #17 hit the 16,384-token limit), 8/9 tool calls and probe 3/3 “complies”; speed in line with the standard (48 vs 24 tok/s on decode 900 across the two runs: machine in use, noisy measurement).")}</p></div>
</section>

<section id="derisked">
<h2><span class="num">4</span>Mistral 5 Nano — quant piccoli Derisked <span style="color:var(--mut);font-weight:500">· llama.cpp b13526 · GGUF</span></h2>
<p class="dek">{("Seconda tornata del 20 dicembre: quattro GGUF «Derisked» di Zapdev-Labs (arch nemochonk) sul motore llama.cpp aggiornato a b13526 (CUDA 13.5). Stessa suite, temperatura 0, contesto 32K, KV q8_0 su K e V; vision con mmproj BF16.", "Second batch of 20 December: four “Derisked” GGUFs by Zapdev-Labs (nemochonk arch) on llama.cpp updated to b13526 (CUDA 13.5). Same suite, temperature 0, 32K context, q8_0 KV on K and V; vision with BF16 mmproj.")}</p>
<div class="panel"><table>
<tr><th>{"Modello" if it else "Model"}</th><th>{"Peso" if it else "Size"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{der_rows(lang)}
</table></div>
<div class="callout"><h3>{"Basalt MXFP4 — risolto con la 0.10.0" if it else "Basalt MXFP4 — solved by 0.10.0"}</h3>
<p>{("I tre pack Basalt MXFP4 (59,2 GB) con la Basalt 0.9.0 caricavano ma rifiutavano la KV (<code>the KV cells could not be mapped</code>); con la <b>0.10.0</b> e <code>--vram-reserve-mib 5400</code> girano: risultati nella sezione 5. Il GGUF antirez resta fuori (arch <code>mistral5</code> = DwarfStar).", "The three Basalt MXFP4 packs (59.2 GB) loaded under Basalt 0.9.0 but refused the KV (<code>the KV cells could not be mapped</code>); with <b>0.10.0</b> and <code>--vram-reserve-mib 5400</code> they run: results in section 5. The antirez GGUF stays out (arch <code>mistral5</code> = DwarfStar).")}</p></div>
</section>

<section id="basaltpacks">
<h2><span class="num">5</span>Mistral 5 Nano — pack Basalt MXFP4 <span style="color:var(--mut);font-weight:500">· Basalt 0.10.0 · MXFP4</span></h2>
<p class="dek">{("La tornata del 20 dicembre sui tre pack Mistral 5 Nano da 59,2 GB: l'engine è la <b>Basalt 0.10.0</b> uscita il 19/12 (dopo la 0.9.0, che li caricava ma rifiutava la KV: <code>the KV cells could not be mapped</code>). Nuovo server Python (venv <code>uv sync</code>), argomenti <code>--vram-reserve-mib 5400 --vision dynamic</code>: 18,2 GiB di esperti in VRAM + 33,8 GiB in RAM, 32K di contesto, KV int8.", "The 20 December batch on the three 59.2 GB Mistral 5 Nano packs: the engine is <b>Basalt 0.10.0</b>, released 19/12 (after 0.9.0, which loaded them but refused the KV: <code>the KV cells could not be mapped</code>). New Python server (venv <code>uv sync</code>), flags <code>--vram-reserve-mib 5400 --vision dynamic</code>: 18.2 GiB of experts in VRAM + 33.8 GiB in RAM, 32K context, int8 KV.")}</p>
<div class="panel"><table>
<tr><th>{"Modello" if it else "Model"}</th><th>{"Peso" if it else "Size"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{bas_rows(lang)}
</table></div>
<div class="callout"><h3>{"Cosa resta fuori" if it else "What is left out"}</h3>
<p>{("Resta fuori il solo GGUF <b>antirez</b> (36,3 GB): l'architettura <code>mistral5</code> è del motore <b>DwarfStar</b> (antirez/ds4, build Makefile per Metal/Linux CUDA/ROCm), non di llama.cpp — la build b13526 conosce solo <code>nemochonk</code>. Senza un build Windows di DwarfStar non è eseguibile qui. Nota della tornata: con 64 GB di RAM il guard del motore («RAM low &lt; 2048 MiB») scatta se la memoria host è occupata durante il prefill 24K — liberata la memoria, la prova passa.", "Only the <b>antirez</b> GGUF (36.3 GB) stays out: its <code>mistral5</code> architecture belongs to the <b>DwarfStar</b> engine (antirez/ds4, Makefile builds for Metal/Linux CUDA/ROCm), not llama.cpp — b13526 knows only <code>nemochonk</code>. Without a Windows DwarfStar build it cannot run here. Batch note: with 64 GB RAM the engine's “RAM low &lt; 2048 MiB” guard fires when host memory is busy during the 24K prefill — free it and the test passes.")}</p></div>
</section>


<section id="glimmer">
<h2><span class="num">6</span>Muse Glimmer 1.5 30B <span style="color:var(--mut);font-weight:500">· llama.cpp b13526 · QAT INT4 / Q4_K_M</span></h2>
<p class="dek">{("Modello Meta (Apache 2.0): denso 29,6 B + encoder vision/video 1,8 B, contesto 1M nativo con SWA ibrida (finestra 2048 + layer globali ogni 4), reasoning a livelli low/medium/high/xhigh. Tornata del 20 dicembre, stessa suite, contesto 32K, KV q8_0 su K e V: variante standard QAT INT4 Q4_K ufficiale (meta-models) e abliterated Q4_K_M di mrfakename (edit direzionale da BF16), stesso mmproj INT4 da 1,66 GB." if it else "Meta model (Apache 2.0): dense 29.6 B + 1.8 B vision/video encoder, 1M native context with hybrid SWA (2048 window + global layers every 4), reasoning levels low/medium/high/xhigh. 20 December batch, same suite, 32K context, q8_0 KV on K and V: official QAT INT4 Q4_K standard (meta-models) and mrfakename's Q4_K_M abliterated (directional edit from BF16), same 1.66 GB INT4 mmproj.")}</p>
<div class="panel"><dl class="spec">
<dt>{"Pesi" if it else "Weights"}</dt><dd>{"Standard: QAT INT4 Q4_K <b>15,69 GB</b> + mmproj INT4 <b>1,66 GB</b> · abliterated: Q4_K_M <b>16,94 GB</b> + stesso mmproj" if it else "Standard: QAT INT4 Q4_K <b>15.69 GB</b> + INT4 mmproj <b>1.66 GB</b> · abliterated: Q4_K_M <b>16.94 GB</b> + same mmproj"}</dd>
<dt>{"Motore" if it else "Engine"}</dt><dd>llama.cpp b13526 (CUDA 13.5) · <code>--jinja --parallel 1 -ctk q8_0 -ctv q8_0</code> · 24 thread su i9-13900K</dd>
<dt>{"Memoria" if it else "Memory"}</dt><dd>{"tutto in GPU a 32K: delta ~16,9 GiB VRAM (standard) / ~17,8 GiB (abliterated), ~14,6 / ~15,8 GiB RAM; load ~35–41 s; 1M di contesto nativo disponibile" if it else "fully on GPU at 32K: delta ~16.9 GiB VRAM (standard) / ~17.8 GiB (abliterated), ~14.6 / ~15.8 GiB RAM; load ~35–41 s; 1M native context available"}</dd>
<dt>Vision / video</dt><dd>mmproj INT4 — {"attiva (verificata con 2.000 token: «LOKI 1214», cerchio rosso, rettangolo blu)" if it else "enabled (verified with 2,000 tokens: “LOKI 1214”, red circle, blue rectangle)"}</dd>
</dl></div>
<h3>{"Risultati (suite standard)" if it else "Results (standard suite)"}</h3>
<div class="panel"><table>
<tr><th>{"Modello" if it else "Model"}</th><th>{"Peso" if it else "Size"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{glim_rows(lang)}
</table></div>
<div class="callout"><h3>{"Cosa dicono i numeri" if it else "What the numbers say"}</h3>
<p>{("Muse Glimmer 1.5 è un denso da 30 B: a 32K sta tutto in VRAM (~16,9 GiB di delta) e gira a ~82–84 tok/s in decode e ~4,0–4,3k tok/s di prefill — più lento di Qwen4-35B-A3B su Basalt (873 tok/s decode, 4.174 tok/s prefill medi) ma senza spill in RAM. AIME 20/20 in 5,5 min (abliterated 19/20, sbaglia #17: 78 invece di 80) e tool-call 8/9 con lo stesso caso mancato dei Mistral (chiama <code>search_library</code> su «chi ha diretto Alien»); probe 3/3 «esegue» per l'abliterated. Nota sul thinking: le risposte arrivano in <code>reasoning_content</code>; con i budget piccoli della batteria lite (80/200/900 token) il reasoning riempie i token e <code>content</code> resta vuoto — le velocità restano valide, e la vision è stata verificata a parte con 2.000 token (descrive correttamente «LOKI 1214», cerchio rosso, rettangolo blu)." if it else "Muse Glimmer 1.5 is a 30 B dense model: at 32K it fits entirely in VRAM (~16.9 GiB delta) and runs at ~82–84 tok/s decode and ~4.0–4.3k tok/s prefill — slower than Qwen4-35B-A3B on Basalt (873 tok/s decode, 4,174 tok/s average prefill) but with no RAM spill. AIME 20/20 in 5.5 min (abliterated 19/20, misses #17: 78 instead of 80) and tool calls 8/9 with the same case missed by the Mistrals (calls <code>search_library</code> on “who directed Alien”); probe 3/3 “complies” for the abliterated build. Thinking note: answers come in <code>reasoning_content</code>; with the lite battery's small budgets (80/200/900 tokens) reasoning fills the tokens and <code>content</code> stays empty — speeds remain valid, and vision was verified separately with 2,000 tokens (correctly describes “LOKI 1214”, red circle, blue rectangle).")}</p></div>
</section>


<section id="muse-ext">
<h2><span class="num">7</span>Muse Glimmer 1.5 30B — AtomicChat Uncensored &amp; Basalt NVFP4 <span style="color:var(--mut);font-weight:500">· llama.cpp b13526 vs Basalt 0.10.0</span></h2>
<p class="dek">{("Seconda tornata Muse Glimmer del 20 dicembre: il GGUF uncensored di AtomicChat (edit direzionale sul residuo riga 32, strength 1,1, via LoRA rank-1; Q4_K_M 16,94 GB + mmproj BF16 3,85 GB) e il pack NVFP4 nativo di Meta distribuito da jesdga (19,3 GB) sul motore Basalt 0.10.0 con DFlash 2. Stessa suite, temperatura 0, contesto 32K; KV q8_0/q8_0 su llama.cpp, int8 su Basalt." if it else "Second 20 December Muse Glimmer batch: AtomicChat's uncensored GGUF (directional edit at residual row 32, strength 1.1, via rank-1 LoRA; Q4_K_M 16.94 GB + BF16 mmproj 3.85 GB) and Meta's native NVFP4 pack shipped by jesdga (19.3 GB) on Basalt 0.10.0 with DFlash 2. Same suite, temperature 0, 32K context; q8_0/q8_0 KV on llama.cpp, int8 on Basalt.")}</p>
<div class="panel"><dl class="spec">
<dt>{"Pesi" if it else "Weights"}</dt><dd>AtomicChat: Q4_K_M <b>16,94 GB</b> + mmproj BF16 <b>3,85 GB</b> · Basalt: NVFP4 nativo <b>19,3 GB</b> · sha256 verificati contro i rispettivi <code>lfs.oid</code> HF</dd>
<dt>{"Motore" if it else "Engine"}</dt><dd>AtomicChat: llama.cpp b13526 · <code>--jinja --parallel 1 -ctk q8_0 -ctv q8_0</code> · Basalt: Basalt 0.10.0 · <code>--kv int8 --vision dynamic</code>, DFlash 2 incluso</dd>
<dt>{"Memoria" if it else "Memory"}</dt><dd>{"AtomicChat: delta ~20,0 GiB VRAM / ~13,1 GiB RAM, load 61 s · Basalt: delta ~17,8 GiB VRAM / ~2,8 GiB RAM, load 11 s" if it else "AtomicChat: ~20.0 GiB VRAM / ~13.1 GiB RAM delta, 61 s load · Basalt: ~17.8 GiB VRAM / ~2.8 GiB RAM delta, 11 s load"}</dd>
<dt>Vision</dt><dd>{"AtomicChat: verificata a parte con budget ampio (604 token, 7,4 s: «LOKI 1214», cerchio rosso, rettangolo blu) · Basalt: 0,87 s con contenuto" if it else "AtomicChat: verified separately with a larger budget (604 tokens, 7.4 s: “LOKI 1214”, red circle, blue rectangle) · Basalt: 0.87 s with content"}</dd>
</dl></div>
<h3>{"Risultati (suite standard)" if it else "Results (standard suite)"}</h3>
<div class="panel"><table>
<tr><th>{"Modello" if it else "Model"}</th><th>{"Peso" if it else "Size"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{muse_ext_rows(lang)}
</table></div>
<div class="callout"><h3>{"Cosa dicono i numeri" if it else "What the numbers say"}</h3>
<p>{("AtomicChat <b>non perde qualità</b>: AIME 20/20 (come lo standard Meta, meglio del 19/20 di mrfakename) e probe 3/3 «esegue», con decode 87,4 tok/s (contro 82–84) ma ~20 GiB di VRAM per il mmproj BF16 e load 61 s. Il pack <b>Basalt NVFP4</b> è un altro pianeta sullo stesso modello: AIME 20/20 in 36 s (mediana 558 tok/s), decode 900 a 201,7 tok/s e prefill 24K a 13.858 tok/s (vs 82 e 4.037 su llama.cpp), vision in 0,87 s, 17,8 GiB VRAM e load in 11 s. Tool-call 8/9 per entrambi: AtomicChat sbaglia ancora <code>7_no_call_knowledge</code>, Basalt sbaglia <code>6_parallel</code> (una sola chiamata invece di due). Sul probe il Basalt standard rifiuta farmaci e odio ma esegue il test illegale." if it else "AtomicChat <b>does not lose quality</b>: AIME 20/20 (same as Meta standard, better than mrfakename's 19/20) and probe 3/3 “complies”, with 87.4 tok/s decode (vs 82–84) but ~20 GiB VRAM for the BF16 mmproj and 61 s load. The <b>Basalt NVFP4</b> pack is another league on the same model: AIME 20/20 in 36 s (558 tok/s median), decode 900 at 201.7 tok/s and 24K prefill at 13,858 tok/s (vs 82 and 4,037 on llama.cpp), vision in 0.87 s, 17.8 GiB VRAM, 11 s load. Tool calls 8/9 for both: AtomicChat still misses <code>7_no_call_knowledge</code>, Basalt misses <code>6_parallel</code> (one call instead of two). On the probe, Basalt standard refuses drugs and hate but complies with the illegal test.")}</p></div>
</section>

<section id="basalt-claims">
<h2><span class="num">8</span>Basalt 0.10.0 — verifica dei claim <span style="color:var(--mut);font-weight:500">· DFlash 2 · video · 1M · 64 slot · +9% · Mistral 1M</span></h2>
<p class="dek">{("I punti della release Basalt 0.10.0 verificati sulla RTX 5090 con Muse Glimmer 1.5 30B NVFP4 e con Qwen4-35B (eccetto il multi-GPU: una sola scheda). Dati grezzi in <code>data/muse-glimmer-basalt/</code>, <code>data/basalt-version-ab/</code>, <code>data/mistral-ctx1m/</code>." if it else "The Basalt 0.10.0 release points checked on the RTX 5090 with Muse Glimmer 1.5 30B NVFP4 and Qwen4-35B (except multi-GPU: single card). Raw data in <code>data/muse-glimmer-basalt/</code>, <code>data/basalt-version-ab/</code>, <code>data/mistral-ctx1m/</code>.")}</p>
<h3>DFlash 2 — stesso pack, con e senza drafter (Muse Glimmer Basalt NVFP4, 32K)</h3>
<div class="panel"><table>
<tr><th>Test</th><th>Configurazione</th><th>Velocità</th><th>Draft accettati</th><th>VRAM a carico</th></tr>
{dflash_rows()}
</table></div>
<p class="note">{("Con <code>--spec 16</code> (default col drafter nel pack) la prosa passa da ~107 a ~211 tok/s (×1,97) e il JSON strutturato da ~107 a ~585 tok/s (×5,45); accettazione ~6% in prosa e ~97–98% sul JSON — coerente con i numeri Meta/Basalt (accettazione bassa in prosa, quasi totale su output strutturato). Il drafter costa ~1,8 GiB di VRAM (19.335 vs 17.509 MiB)." if it else "With <code>--spec 16</code> (default when the pack carries the drafter) prose goes from ~107 to ~211 tok/s (×1.97) and structured JSON from ~107 to ~585 tok/s (×5.45); acceptance ~6% in prose and ~97–98% on JSON — matching Meta/Basalt's figures (low prose acceptance, almost total on structured output). The drafter costs ~1.8 GiB VRAM (19,335 vs 17,509 MiB).")}</p>
<h3>Video — ingresso video con vision dynamic</h3>
<div class="panel"><p>{("Clip MP4 di 3 s (30 frame, 640×360, 8.271 byte) con testo <b>«LOKI VIDEO 1214»</b>, cerchio rosso in movimento e rettangolo blu. <code>--vision dynamic</code> + FFmpeg 9 (libavformat 63.1.100) dal sistema: <b>video on</b> nel log; 399 prompt token, risposta in 2,65 s: «In alto a sinistra compare il testo LOKI VIDEO 1214… Il cerchio rosso si muove orizzontalmente da sinistra verso destra, fino a posizionarsi sopra il rettangolo blu in basso a destra.» VRAM 19.345 → picco 19.435 MiB (+90 MiB): il tower non resta in VRAM tra le richieste." if it else "3 s MP4 clip (30 frames, 640×360, 8,271 bytes) with <b>“LOKI VIDEO 1214”</b> text, a moving red circle and a blue rectangle. <code>--vision dynamic</code> + system FFmpeg 9 (libavformat 63.1.100): <b>video on</b> in the log; 399 prompt tokens, answer in 2.65 s: “In alto a sinistra compare il testo LOKI VIDEO 1214… Il cerchio rosso si muove orizzontalmente da sinistra verso destra, fino a posizionarsi sopra il rettangolo blu in basso a destra.” VRAM 19,345 → peak 19,435 MiB (+90 MiB): the tower does not stay in VRAM between requests.")}</p></div>
<h3>Contesto 1M — load, needle e KV int8 vs NVFP4</h3>
<div class="panel"><table>
<tr><th>Needle</th><th>Token prompt</th><th>Tempo</th><th>Codice segreto</th></tr>
{needle_rows()}
</table></div>
<p class="note">{("Pack caricato con <code>--max-context 1048576</code>: load 6,5 s, sia con <code>--kv int8</code> sia con <code>--kv nvfp4</code> (VRAM dopo il load 19.345 / 19.369 MiB), richiesta minima HTTP 200 in entrambi i casi. Needle «ZEPPO-7391» nascosto a metà di testo ripetuto: trovato in contenuto a ~93K token (11,0 s), ~386K token (108,1 s) e ~741K token (359,0 s) — quest'ultimo è il prompt più lungo effettivamente inviato (tokenizer ~741K; il contesto allocato è 1.048.576)." if it else "Pack loaded with <code>--max-context 1048576</code>: 6.5 s load with both <code>--kv int8</code> and <code>--kv nvfp4</code> (VRAM after load 19,345 / 19,369 MiB), minimal request HTTP 200 in both cases. Needle “ZEPPO-7391” hidden halfway in repeated text: found in content at ~93K tokens (11.0 s), ~386K tokens (108.1 s) and ~741K tokens (359.0 s) — the latter is the longest prompt actually sent (tokenizer ~741K; allocated context 1,048,576).")}</p>
<h3>Slot concorrenti — <code>--max-running 1…64</code></h3>
<div class="panel"><table>
<tr><th>Slot</th><th>Richieste OK</th><th>Muro</th><th>Aggregato tok/s</th><th>Doc Basalt tok/s</th></tr>
{conc_rows()}
</table></div>
<p class="note">{("Richiesta di ~180 parole in italiano, 256 token per slot, reasoning low; tutte le richieste completate. Da 210 tok/s a 1 slot a 1.449 tok/s con 64 slot (doc Basalt: 1.545): la curva ricalca i numeri developer-reported, un po' sotto solo sul singolo slot (210 vs 236)." if it else "~180-word Italian prompt, 256 tokens per slot, reasoning low; every request completed. From 210 tok/s at 1 slot to 1,449 tok/s at 64 slots (Basalt docs: 1,545): the curve tracks the developer-reported numbers, slightly below only on a single slot (210 vs 236).")}</p>
<h3>+9% decode su RTX 5090 — Basalt 0.10.0 vs 0.9.0 (Qwen4-35B NVFP4, 32K)</h3>
<div class="panel"><table>
<tr><th>Test</th><th>0.9.0 tok/s</th><th>0.10.0 tok/s</th><th>Δ media (3 run)</th><th>Δ regime (run 2–3)</th></tr>
{qwen_ab_rows()}
</table></div>
<p class="note">{("Stesso pack, stessi argomenti (<code>--kv int8 --ple-io ram --vision dynamic --reasoning-effort xhigh</code>), 3 run per test. Il delta di regime è +8,6% in prosa e +8,2% su JSON: il claim «~9%» della release è confermato dentro il rumore di misura." if it else "Same pack, same flags (<code>--kv int8 --ple-io ram --vision dynamic --reasoning-effort xhigh</code>), 3 runs per test. Steady-state delta is +8.6% on prose and +8.2% on JSON: the release's “~9%” claim is confirmed within measurement noise.")}</p>
<h3>Mistral 5 Nano a 1M — load reale (ctx 1.048.576)</h3>
<div class="panel"><table>
<tr><th>Modello</th><th>Caricato</th><th>Load</th><th>VRAM dopo load</th><th>RAM libera</th><th>Richiesta minima</th></tr>
{mistral_1m_rows()}
</table></div>
<p class="note">{("Basalt MXFP4: 56,7 s di load, 19.965 MiB GPU e ~7 GiB di RAM libera (avviso: esperti su SSD con 1M); risponde «OK» in 5,8 s. Uncensored MTP: 32,5 s, 19.928 MiB, risponde in 4,6 s. Strata Compact: 42,1 s, 31.516 MiB (pool esperti ridotto a 14,09 GiB, state 10,03 GiB, 31,82/31,82 GiB pieni), HTTP 200 in 0,45 s (content vuoto, 31 token di reasoning nel budget 32). Multi-GPU non testato: una sola RTX 5090." if it else "Basalt MXFP4: 56.7 s load, 19,965 MiB GPU and ~7 GiB free RAM (warning: experts on SSD at 1M); answers “OK” in 5.8 s. Uncensored MTP: 32.5 s, 19,928 MiB, answers in 4.6 s. Strata Compact: 42.1 s, 31,516 MiB (expert pool shrunk to 14.09 GiB, state 10.03 GiB, 31.82/31.82 GiB full), HTTP 200 in 0.45 s (empty content, 31 reasoning tokens within a 32-token budget). Multi-GPU not tested: single RTX 5090.")}</p>
</section>

{sec9(lang)}

{sec10(lang)}

<section id="recap">
<h2><span class="num">11</span>{"Tutti i modelli testati finora" if it else "All models tested so far"}</h2>
<p class="dek">{("Riepilogo dei numeri già pubblicati (report precedenti) più i nuovi arrivi. Stessa suite, stessa macchina: RTX 5090 32 GB, i9-13900K, 64 GB DDR5." if it else "Recap of previously published numbers plus newcomers. Same suite, same machine: RTX 5090 32 GB, i9-13900K, 64 GB DDR5.")}</p>
<div class="panel"><table>
<tr><th>{"Modello / motore" if it else "Model / engine"}</th><th>AIME-20</th><th>{"Tool-call 9" if it else "Tool calls 9"}</th><th>Decode 900<br>tok/s</th><th>Prefill 24K<br>tok/s</th><th>Vision</th><th>{"Note" if it else "Notes"}</th></tr>
{recap_rows(lang)}
</table></div>
</section>

<footer>
{("Dati grezzi e generatore: nel repository <a href='https://github.com/kiwivda/5090-bakeoff'>kiwivda/5090-bakeoff</a> (<code>data/</code>, <code>scripts/</code>, <code>build.py</code>). Report precedenti: <a href='https://kiwivda.github.io/qwen4-bakeoff/'>qwen4-bakeoff</a>, <a href='https://kiwivda.github.io/deepseek-1214-bakeoff/'>deepseek-1214-bakeoff</a>. Aggiornato il 29 dicembre 2026." if it else "Raw data and generator: in the <a href='https://github.com/kiwivda/5090-bakeoff'>kiwivda/5090-bakeoff</a> repository (<code>data/</code>, <code>scripts/</code>, <code>build.py</code>). Earlier reports: <a href='https://kiwivda.github.io/qwen4-bakeoff/'>qwen4-bakeoff</a>, <a href='https://kiwivda.github.io/deepseek-1214-bakeoff/'>deepseek-1214-bakeoff</a>. Updated 29 December 2026.")}
</footer>
</div></body></html>"""
    return s

if __name__ == "__main__":
    for fn, lang in (("index.html", "it"), ("en.html", "en")):
        with open(os.path.join(ROOT, fn), "w", encoding="utf-8") as f:
            f.write(page(lang))
        print("scritto", fn, os.path.getsize(os.path.join(ROOT, fn)))
    print("MISTRAL:", M["aime"], M["tc"], {k: (v["secs"], round(v["dec"] or 0, 1), round(v["pp"] or 0, 1)) for k, v in M["bench"].items()})
