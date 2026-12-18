#!/usr/bin/env python3
"""Second pass on links with no archived copy: retry and search the full archive index."""
import json, time, threading, urllib.request, urllib.parse, urllib.error, ssl
from concurrent.futures import ThreadPoolExecutor
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15"
H = {"User-Agent": UA, "Accept": "*/*"}
r = json.load(open("linkcheck.json"))
todo = [u for u, v in r.items() if v["state"] in ("dead", "home") and not (v.get("wb") or {}).get("url")]
print(len(todo), flush=True)

def get(u, t=30):
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=t) as x:
        return x.status, x.geturl(), x.read(400000)

def recheck(u):
    try:
        c, f, _ = get(u); return {"code": c, "final": f}
    except urllib.error.HTTPError as e:
        return {"code": e.code}
    except Exception as e:
        return {"err": type(e).__name__}

def variants(u):
    p = urllib.parse.urlsplit(u)
    hostpath = p.netloc + p.path
    vs = [u, hostpath + ("?" + p.query if p.query else "")]
    if p.netloc.startswith("www."): vs.append(p.netloc[4:] + p.path)
    else: vs.append("www." + p.netloc + p.path)
    if p.path.endswith("/"): vs.append(p.netloc + p.path.rstrip("/"))
    else: vs.append(p.netloc + p.path + "/")
    return list(dict.fromkeys(vs))[:3]

def cdx(u):
    for v in variants(u):
        q = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(
            {"url": v, "output": "json", "filter": "statuscode:200", "limit": "-3", "fl": "timestamp,original"})
        for a in range(2):
            if time.time() > DEADLINE: return None
            try:
                _, _, b = get(q, 25)
                rows = json.loads(b or b"[]")
                if len(rows) > 1:
                    ts, orig = rows[-1]
                    return {"url": "https://web.archive.org/web/%s/%s" % (ts, orig), "ts": ts}
                break
            except Exception:
                time.sleep(4)
        time.sleep(0.5)
    return None

DEADLINE = time.time() + 25 * 60
out = {}
def run(u):
    rc = recheck(u)
    out[u] = {"recheck": rc, "cdx": None if str(rc.get("code","")).startswith("2") else cdx(u)}
    print(len(out), flush=True)
with ThreadPoolExecutor(8) as ex:
    list(ex.map(run, todo))
json.dump(out, open("linkcheck2.json", "w"), indent=0, sort_keys=True)
print(sum(1 for v in out.values() if v["cdx"]), "found in archive;",
      sum(1 for v in out.values() if str(v["recheck"].get("code", "")).startswith("2")), "load on retry")
