"""Writes map.json: schools.json without the long text, so the map can draw before the full records arrive."""
import json
import re

# Only shown once a school is opened, so the page reads these from schools.json.
FULL_ONLY = ("sub", "rec", "cc", "bb", "ties")


def scope(bb):
    if bb.get("scope"):
        return bb["scope"]
    note = bb.get("note") or ""
    if not bb.get("src") and not note.strip():
        return "none"
    return "partial" if re.search(r"^\s*partial|names only|not screened", note, re.I) else "full"


def slim(school):
    out = {k: v for k, v in school.items() if k not in FULL_ONLY}
    if school.get("ties"):
        out["ties"] = [{"cat": t["cat"], "tier": t["tier"]} for t in school["ties"]]
    if school.get("bb"):
        out["bb"] = {"scope": scope(school["bb"])}
    return out


with open("schools.json", encoding="utf-8") as f:
    schools = json.load(f)
lines = [json.dumps(slim(s), ensure_ascii=False, separators=(",", ":")) for s in schools]
with open("map.json", "w", encoding="utf-8") as f:
    f.write("[\n" + ",\n".join(lines) + "\n]\n")
