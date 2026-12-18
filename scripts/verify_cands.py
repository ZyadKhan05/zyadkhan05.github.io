import json, urllib.request, urllib.error
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
c=json.load(open("cands.json")); out={}
for old,lst in c.items():
    for label,url,kws in lst:
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA,"Accept-Language":"en-US"}),timeout=30) as r:
                b=r.read(3000000).decode("utf-8","ignore").lower(); code=r.status; fin=r.geturl()
        except urllib.error.HTTPError as e: code=e.code; b=""; fin=""
        except Exception as e: code=type(e).__name__; b=""; fin=""
        out[url]={"code":code,"final":fin,"kw":{k:(k.lower() in b) for k in kws}}
        print(code,url,out[url]["kw"],flush=True)
json.dump(out,open("cands_check.json","w"),indent=0)
