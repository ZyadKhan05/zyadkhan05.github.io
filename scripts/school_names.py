"""Match a typed school name to the schools on the map."""
import difflib, math, re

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
