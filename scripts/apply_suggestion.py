"""Turn an approved 'Suggest a tie' issue into a new tie in the map data.
Reads the issue body from ISSUE_BODY and writes DATA_PATH in place."""
import difflib, json, math, os, re, sys

CATS = {"mil", "imod", "inst", "money", "fossil", "campus", "tech", "police", "board", "govgrants", "lobbying"}
TIERS = {"documented", "reported", "lead"}

def fields(body):
    out, key = {}, None
    for line in body.replace("\r", "").split("\n"):
        m = re.match(r"^### (.+)$", line)
        if m:
            key = m.group(1).strip(); out[key] = []
        elif key:
            out[key].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items() if "\n".join(v).strip() != "_No response_"}

def lc_israel(s):
    """Lowercase israel/israeli/israelis, keeping proper names that use the capital."""
    keep = ("Ner Israel", "Beth Israel")
    for i, k in enumerate(keep):
        s = s.replace(k, "\x00%d\x00" % i)
    s = re.sub(r"\bIsrael(i|is)?\b", lambda m: m.group(0).lower(), s)
    for i, k in enumerate(keep):
        s = s.replace("\x00%d\x00" % i, k)
    return s

# Short forms that the initials of the school name don't produce.
ALIASES = {
    "umd": ["163286", "174233"], "cal": ["110635"], "umich": ["170976"], "uva": ["234076"],
    "uiuc": ["145637"], "unc": ["199120"], "upenn": ["215062"], "penn": ["215062"],
    "penn state": ["214777"], "pitt": ["215293"], "ut austin": ["228778"],
    "georgia tech": ["139755"], "virginia tech": ["233921"], "caltech": ["110404"],
    "uconn": ["129020"], "umass": ["166629"], "ole miss": ["176017"], "gw": ["131469"],
    "uw": ["236948", "240444"],
}

def norm(s):
    """Name without case, punctuation, "the" or "at", for comparing."""
    s = s.lower().replace("&", " and ").replace("'", "").replace("\u2019", "")
    return " ".join(w for w in re.sub(r"[^a-z0-9]+", " ", s).split() if w not in ("the", "at"))

def initials(s):
    return "".join(w[0] for w in norm(s).split() if w not in ("of", "and", "for", "in"))

def suggest(query, data, limit=10):
    """Schools on the map closest to a name that didn't match."""
    q = norm(query[:200])
    if not q: return []
    words = q.split()[:12]
    if all(len(w) == 1 for w in words):   # "U.M.D." is the same as "UMD"
        words = ["".join(words)]
    elif words[0] in ("u", "univ"):
        words[0] = "university"
    short = " ".join(words)
    if short in ALIASES:
        return [d for i in ALIASES[short] for d in data if d["id"] == i]
    if len(words) == 1:
        hits = [d for d in data if initials(d["n"]) == short]
        if hits: return hits[:limit]
    names = [(d, norm(d["n"])) for d in data]
    count = {}
    for _, n in names:
        for w in set(n.split()):
            count[w] = count.get(w, 0) + 1
    weight = {w: math.log(len(names) / (1 + count.get(w, 0))) for w in words}
    total = sum(weight.values()) or 1
    scored = []
    for d, n in names:
        nw = set(n.split())
        # A misspelled word still counts if it starts with the same letter.
        found = sum(weight[w] for w in words
                    if w in nw or difflib.get_close_matches(w, [x for x in nw if x[0] == w[0]], 1, 0.75)) / total
        likeness = difflib.SequenceMatcher(None, " ".join(words), n).ratio()
        if 0.7 * found + 0.3 * likeness >= 0.5:
            # Most words matched first, then the most ties (usually the main campus).
            scored.append((-round(found, 2), -len(d["ties"]), -likeness, d["id"], d))
    return [x[-1] for x in sorted(scored)[:limit]]

def fail(msg, help_text="Fix that in this issue, then remove the `approved` label and add it again."):
    """Stop, leaving a comment for the workflow to post. Never put issue text in it."""
    print("ERROR:", msg)
    if os.environ.get("ERROR_FILE"):
        with open(os.environ["ERROR_FILE"], "w", encoding="utf-8") as fh:
            fh.write("This suggestion couldn't be added: %s\n\n%s\n" % (msg, help_text))
    sys.exit(1)

def no_school(name, data):
    exact = [d for d in data if norm(d["n"]) == norm(name)]
    hits = exact or suggest(name, data)
    missing = "If your school isn't listed, it may not be on the map yet. This form can only add ties to schools already on it."
    if not hits:
        fail("No school on the map is close to that ID or name.",
             "Check the spelling or try the full name, then remove the `approved` label and add it again. " + missing)
    fail("No single school matches that ID or name.",
         "Closest schools on the map:\n"
         + "".join("- %s (%s, %s), School ID `%s`\n" % (d["n"], d["c"], d["s"], d["id"]) for d in hits)
         + "\nTo fix it, edit this issue and put the right number under School ID, "
           "then remove the `approved` label and add it again.\n\n" + missing)

f = fields(os.environ["ISSUE_BODY"])
path = os.environ.get("DATA_PATH", "schools.json")
data = json.load(open(path, encoding="utf-8"))

sid, name = f.get("School ID", "").strip(), f.get("School name", "").strip()
rec = None
if sid:
    rec = next((d for d in data if d["id"] == sid), None)
if rec is None and name:
    hits = [d for d in data if norm(d["n"]) == norm(name)]
    rec = hits[0] if len(hits) == 1 else None
if rec is None:
    no_school(name, data)

m = re.search(r"\((\w+)\)\s*$", f.get("Category", ""))
cat = m.group(1) if m else ""
tier = f.get("Evidence level", "").split(" ")[0].lower()
title, detail = lc_israel(f.get("Short title", "").strip()), lc_israel(f.get("Details", "").strip())
if cat not in CATS: fail("Unknown category.")
if tier not in TIERS: fail("Unknown evidence level.")
if not title or not detail: fail("Title and details are required.")
if len(title) > 200 or len(detail) > 2000: fail("Title or details too long.")

src = []
for line in f.get("Source links", "").splitlines():
    line = line.strip()
    if not line: continue
    label, _, url = line.rpartition("|") if "|" in line else ("", "", line)
    url = url.strip(); label = label.strip()
    if not re.match(r"^https://[^\s<>\"']+$", url): fail("Every source must be an https link.")
    src.append({"label": lc_israel(label) or re.sub(r"^https://(www\.)?", "", url).split("/")[0], "url": url})
if not src: fail("At least one source link is required.")

if any(t["title"] == title for t in rec["ties"]):
    fail("This school already has a tie with that title.")
rec["ties"].append({"cat": cat, "tier": tier, "title": title, "detail": detail, "src": src})
cc = rec.setdefault("cc", [])
if cat not in cc:
    cc.append(cat)
if cat == "board":
    rec["bb"]["safe"] = False

with open(path, "w", encoding="utf-8") as fh:
    fh.write("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in data) + "\n]\n")
print("Added", cat, "tie to", rec["n"])
