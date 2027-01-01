#!/usr/bin/env python3
"""Run and score a repeated AI-search prompt panel through provider APIs.

  prompt-panel.py run PROMPTS.json OUT.jsonl [--engines openai,claude,gemini] [--runs 5] [--country US]
  prompt-panel.py score PROMPTS.json OUT.jsonl

PROMPTS.json: {"brand": "Acorn", "match": "acorn",
               "owned": ["acorn.test"], "owned_off_domain": ["profiles.test/acorn"],
               "prompts": [{"kind": "category" | "recall", "q": "..."}]}

Every series is an API series ("OpenAI API", not "ChatGPT"); never trend it with app or SERP data.
Keys come from the environment only: OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY.
Each provider is called directly, because a model gateway can drop citations. Perplexity is not
supported: Sonar Chat Completions ended on 2026-09-27 and its replacement is not ported.
Scoring is offline. Gemini redirects have unknown ownership. Older Gemini and Perplexity
rows lack citation evidence, so only their answer text counts.
"""
import argparse, collections, json, os, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlparse


MIN_RUNS = 5
# Saved with every row and part of each scored series, so changing one starts a new series.
OPENAI_MODEL = "gpt-5.5"
CLAUDE_MODEL = "claude-sonnet-5-6"
GEMINI_MODEL = "gemini-flash-latest"


def post(url, body, headers, timeout=180):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (429, 500, 502, 503, 529) and attempt < 3:
                time.sleep(10 * (attempt + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except urllib.error.URLError:
            if attempt < 3: time.sleep(5); continue
            raise


def openai(q, country):
    d = post("https://api.openai.com/v1/responses",
             {"model": OPENAI_MODEL, "input": q, "reasoning": {"effort": "low"},
              "tools": [{"type": "web_search", "user_location": {"type": "approximate", "country": country}}]},
             {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
    if d.get("status", "completed") != "completed":
        raise RuntimeError(f"incomplete answer: status {d['status']}")
    text, urls = "", []
    for item in d.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                text += c.get("text", "")
                urls += [a["url"] for a in c.get("annotations", []) if a.get("type") == "url_citation"]
    return f"OpenAI API {OPENAI_MODEL} + web_search", text, urls


def claude(q, country):
    d = post("https://api.anthropic.com/v1/messages",
             # Thinking is always on and spends max_tokens before the answer does.
             {"model": CLAUDE_MODEL, "max_tokens": 16000, "output_config": {"effort": "medium"},
              "messages": [{"role": "user", "content": q}],
              "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3,
                         "user_location": {"type": "approximate", "country": country}}]},
             {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}, timeout=600)
    if d.get("stop_reason") != "end_turn":
        raise RuntimeError(f"incomplete answer: stop_reason {d.get('stop_reason')}")
    text, urls = "", []
    for b in d.get("content", []):
        if b.get("type") == "text":
            text += b.get("text", "")
            urls += [c["url"] for c in b.get("citations") or [] if c.get("url")]
    return f"Anthropic API {CLAUDE_MODEL} + web_search", text, urls


def gemini(q, country):
    d = post(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
             {"contents": [{"parts": [{"text": q}]}], "tools": [{"google_search": {}}]},
             {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    c = d["candidates"][0]
    if c.get("finishReason", "STOP") != "STOP":
        raise RuntimeError(f"incomplete answer: finishReason {c['finishReason']}")
    text = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
    metadata = c.get("groundingMetadata") or {}
    chunks = metadata.get("groundingChunks") or []
    urls = []
    for support in metadata.get("groundingSupports") or []:
        for i in support.get("groundingChunkIndices") or []:
            if type(i) is not int or not 0 <= i < len(chunks):
                continue
            uri = (chunks[i].get("web") or {}).get("uri")
            if isinstance(uri, str) and uri.strip():
                urls.append(uri)
    # GEMINI_MODEL is a moving alias; the served version keeps two models out of one series.
    return f"Gemini API {d.get('modelVersion') or GEMINI_MODEL} + Google Search grounding (no locale control)", text, list(dict.fromkeys(urls))


ENGINES = {"openai": (openai, "OPENAI_API_KEY"), "claude": (claude, "ANTHROPIC_API_KEY"),
           "gemini": (gemini, "GEMINI_API_KEY")}


def run(a):
    with open(a.prompts) as f:
        spec = json.load(f)
    engines = a.engines.split(",")
    missing = [e for e in engines if e not in ENGINES or not os.environ.get(ENGINES[e][1])]
    if missing:
        sys.exit(f"no key in the environment (or unknown engine) for: {', '.join(missing)}")
    jobs = [(p, e, r) for p in spec["prompts"] for e in engines for r in range(a.runs)]
    print(f"{len(jobs)} calls: {len(spec['prompts'])} prompts x {len(engines)} engines x {a.runs} runs", flush=True)
    lock = threading.Lock()

    def job(j):
        p, e, r = j
        rec = {"brand": spec["brand"], "kind": p["kind"], "prompt": p["q"], "engine": e, "run": r,
               "country": a.country, "method": "api", "ts": datetime.now(timezone.utc).isoformat()}
        try:
            rec["model"], rec["text"], rec["urls"] = ENGINES[e][0](p["q"], a.country)
            if not rec["text"].strip():
                raise RuntimeError("empty answer")
            if e == "gemini":
                rec["citation_source"] = "groundingSupports"
        except Exception as ex:
            rec["error"] = str(ex)
        with lock, open(a.out, "a") as f:
            f.write(json.dumps(rec) + "\n")
        return "error" not in rec

    with ThreadPoolExecutor(8) as ex:
        ok = sum(ex.map(job, jobs))
    print(f"{ok}/{len(jobs)} calls succeeded", file=sys.stderr)
    if ok < len(jobs):
        sys.exit(1)


def source(url, owned, off):
    try:
        p = urlparse(url)
        host = (p.hostname or "").removeprefix("www.")
    except ValueError:
        return None, "unknown"
    if (p.scheme not in ("http", "https") or not host or any(ch.isspace() for ch in url)
            or host == "vertexaisearch.cloud.google.com" or p.path.startswith("/grounding-api-redirect/")
            or (host == "google.com" and p.path == "/url")):
        return None, "unknown"
    if any(host == o or host.endswith("." + o) for o in owned):
        return host, "owned"
    path = (host + p.path.lower()).rstrip("/")
    if any(path == o or path.startswith(o + "/") for o in off):
        return host, "owned_off_domain"
    return host, "other"


def api_panels(path):
    panels = collections.defaultdict(list)
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            if r.get("method", "api") != "api":
                continue
            day = r.get("ts", "")[:10] or "undated"
            engine = (r.get("engine") or r["model"].split()[0]).lower()
            panels[day, r.get("country", "unset"), engine, r["kind"], r["prompt"]].append(r)
    return panels


def score(a):
    with open(a.prompts) as f:
        spec = json.load(f)
    match = re.compile(spec["match"], re.I)
    owned = tuple(o.lower() for o in spec.get("owned", []))
    off = tuple(o.lower().rstrip("/") for o in spec.get("owned_off_domain", []))
    agg = collections.defaultdict(collections.Counter)
    cited = collections.defaultdict(collections.Counter)
    for (day, country, engine, kind, prompt), rows in api_panels(a.out).items():
        models = {r["model"] for r in rows if r.get("model")}
        fallback = next(iter(models)) if len(models) == 1 else f"{engine} API (model unknown)"
        for r in rows:
            series = (day, country, r.get("model") or fallback)
            c = agg[kind, series, prompt]
            if "error" in r or not r.get("text", "").strip():
                c["failed"] += 1
                continue
            c["runs"] += 1
            if kind == "category":
                c["named"] += bool(match.search(r["text"]))
            if engine == "perplexity" or (engine == "gemini" and r.get("citation_source") != "groundingSupports"):
                c["unverified"] += 1
                continue
            sources = [source(url, owned, off) for url in dict.fromkeys(r["urls"])]
            kinds = {source_kind for _, source_kind in sources}
            c["unknown"] += "unknown" in kinds
            for key in ("owned", "owned_off_domain"):
                c[key] += key in kinds
                c[key + "_known"] += key in kinds or "unknown" not in kinds
            if kind == "category":
                cited[series].update(host for host, _ in sources if host)

    def rate(count, total):
        return f"{count}/{total}" if total else "n/a"

    print(f"errors {sum(c['failed'] for c in agg.values())}")
    for (kind, series, prompt), c in sorted(agg.items()):
        valid, failed = c["runs"], c["failed"]
        status = "incomplete" if valid < MIN_RUNS else "complete"
        named = f"named {rate(c['named'], valid)}" if kind == "category" else "correctness: review text by hand"
        print(f"[{kind}] {' '.join(series)} | valid {valid}/{valid + failed}  failed {failed}  {status} | "
              f"{named}  cited owned {rate(c['owned'], c['owned_known'])}  "
              f"off-domain {rate(c['owned_off_domain'], c['owned_off_domain_known'])}  "
              f"unknown {rate(c['unknown'], valid - c['unverified'])}  unverified {c['unverified']} | {prompt}")
    for series, doms in sorted(cited.items()):
        print(f"\n{' '.join(series)} top cited domains (category prompts): {doms.most_common(10)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); s = sub.add_parser("score")
    for p in (r, s):
        p.add_argument("prompts"); p.add_argument("out")
    r.add_argument("--engines", default="openai,claude,gemini")
    r.add_argument("--runs", type=int, default=MIN_RUNS)
    r.add_argument("--country", default="US")
    a = ap.parse_args()
    if a.cmd == "run" and a.runs < MIN_RUNS:
        sys.exit(f"--runs must be at least {MIN_RUNS}; cut prompts instead of runs")
    (run if a.cmd == "run" else score)(a)
