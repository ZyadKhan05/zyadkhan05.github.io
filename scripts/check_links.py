#!/usr/bin/env python3
"""Check every source link in schools.json. Writes linkcheck.json."""
import json, socket, ssl, time, threading, urllib.request, urllib.error, urllib.parse, collections, sys
from concurrent.futures import ThreadPoolExecutor
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HDR = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
       "Accept-Language": "en-US,en;q=0.9"}
data = json.load(open("schools.json", encoding="utf-8"))
urls = set()
for s in data:
    for t in s.get("ties") or []:
        for r in t.get("src") or []:
            if r.get("url"): urls.add(r["url"].strip())
    bb = s.get("bb") or {}
    if bb.get("src"): urls.add(bb["src"].strip())
urls = sorted(u for u in urls if u.startswith("http"))
print(len(urls), "urls", flush=True)
host_sem = collections.defaultdict(lambda: threading.Semaphore(2))
ctx = ssl.create_default_context()

def fetch(u, timeout=25):
    req = urllib.request.Request(u, headers=HDR)
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        r.read(65536)
        return r.status, r.geturl()

def dns_ok(host):
    try:
        socket.getaddrinfo(host, 443); return True
    except socket.gaierror:
        return False

def check(u):
    p = urllib.parse.urlsplit(u); host = p.hostname or ""
    res = {"state": "unverified"}
    if not host or not dns_ok(host):
        return {"state": "dead", "err": "dns"}
    for attempt in range(3):
        try:
            with host_sem[host]:
                code, final = fetch(u)
            fp = urllib.parse.urlsplit(final)
            moved_home = (p.path.strip("/") != "" and fp.path.strip("/") == "" and not fp.query)
            return {"state": "home" if moved_home else "ok", "code": code, "final": final}
        except urllib.error.HTTPError as e:
            c = e.code
            if c in (404, 410):
                return {"state": "dead", "code": c}
            if c in (429, 500, 502, 503, 504) and attempt < 2:
                ra = e.headers.get("Retry-After") if e.headers else None
                time.sleep(min(30, int(ra)) if ra and ra.isdigit() else 5 * (attempt + 1)); continue
            return {"state": "unverified", "code": c}
        except Exception as e:
            res = {"state": "unverified", "err": type(e).__name__ + ": " + str(e)[:120]}
            if attempt < 2: time.sleep(3 * (attempt + 1)); continue
    return res

def wayback(u):
    q = "https://archive.org/wayback/available?url=" + urllib.parse.quote(u, safe="")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers=HDR), timeout=30) as r:
                j = json.load(r)
            snap = (j.get("archived_snapshots") or {}).get("closest") or {}
            if snap.get("available") and str(snap.get("status", "200")).startswith("2"):
                return {"url": snap["url"], "ts": snap.get("timestamp")}
            return None
        except Exception:
            time.sleep(5 * (attempt + 1))
    return {"err": "lookup failed"}

out = {}
done = [0]
lock = threading.Lock()
def run(u):
    r = check(u)
    if r["state"] in ("dead", "home"):
        r["wb"] = wayback(u)
    with lock:
        out[u] = r; done[0] += 1
        if done[0] % 250 == 0: print(done[0], flush=True)

with ThreadPoolExecutor(32) as ex:
    list(ex.map(run, urls))
json.dump(out, open("linkcheck.json", "w"), indent=0, sort_keys=True)
print(collections.Counter(v["state"] for v in out.values()))
