"""Remove ties, or a whole school, from the map data.
Reads SCHOOL, TIE and WHOLE_SCHOOL from the environment and writes DATA_PATH in place.
With neither TIE nor WHOLE_SCHOOL it only lists the school's ties."""
import json, os, re, sys
from school_names import norm, suggest

def report(text, env="GITHUB_STEP_SUMMARY"):
    print(text)
    if os.environ.get(env):
        with open(os.environ[env], "a", encoding="utf-8") as fh:
            fh.write(text + "\n")

def stop(text):
    report("**Nothing was removed.** " + text)
    sys.exit(1)

def listing(rec):
    """The school's ties, one number per title even when it sits in several categories."""
    ties = {}
    for t in rec["ties"]:
        ties.setdefault(t["title"], []).append(t)
    return list(ties.items())

def numbered(rec):
    return "\n".join("%d. %s (%s)" % (i, title, ", ".join("%s, %s" % (t["cat"], t["tier"]) for t in same))
                     for i, (title, same) in enumerate(listing(rec), 1)) or "This school has no ties."

school = os.environ.get("SCHOOL", "").strip()
wanted = os.environ.get("TIE", "").strip()
whole = os.environ.get("WHOLE_SCHOOL", "") == "true"
path = os.environ.get("DATA_PATH", "schools.json")
data = json.load(open(path, encoding="utf-8"))

# Only an exact ID or full name picks a school; anything looser just gets suggestions.
hits = [d for d in data if d["id"] == school] or [d for d in data if norm(d["n"]) == norm(school)]
if len(hits) != 1:
    close = hits or suggest(school, data)
    stop("No single school matches. " + ("Run it again with one of these IDs:\n\n" + "\n".join(
        "- `%s`: %s (%s, %s)" % (d["id"], d["n"], d["c"], d["s"]) for d in close)
        if close else "Check the spelling or try the full name."))
rec = hits[0]
name = "%s (%s, %s)" % (rec["n"], rec["c"], rec["s"])

if whole and wanted:
    stop("Fill in the tie box or tick the whole school, not both.")

if whole:
    data.remove(rec)
    title = "Remove " + rec["n"]
    body = "Removes %s, ID %s, and its %d ties from the map." % (name, rec["id"], len(listing(rec)))
    body += "\n\n" + numbered(rec)
elif not wanted:
    report("### %s\n\n%s\n\nTo remove one, run this again with its number in the tie box." % (name, numbered(rec)))
    sys.exit(0)
else:
    ties = listing(rec)
    if re.match(r"^[\d\s,]+$", wanted):
        picks = sorted({int(n) for n in re.findall(r"\d+", wanted)})
        if not picks or not all(1 <= n <= len(ties) for n in picks):
            stop("There is no tie with that number.\n\n" + numbered(rec))
        gone = [ties[n - 1][0] for n in picks]
    else:
        gone = [t for t, _ in ties if wanted.lower() in t.lower()]
        if len(gone) != 1:
            stop("That text matches %d ties. Use the number instead.\n\n%s" % (len(gone), numbered(rec)))
    board_gone = any(t["cat"] == "board" and t["title"] in gone for t in rec["ties"])
    rec["ties"] = [t for t in rec["ties"] if t["title"] not in gone]
    title = "Remove %d %s from %s" % (len(gone), "tie" if len(gone) == 1 else "ties", rec["n"])
    body = "Removes from %s:\n\n%s" % (name, "\n".join("- " + t for t in gone))
    if board_gone:
        if not any(t["cat"] == "board" for t in rec["ties"]):
            rec["bb"]["safe"] = True
            body += "\n\nThis was the last board tie, so the board check now shows no ties."
        if rec["bb"].get("note"):
            body += ("\n\nThe school's board note is still on the map. Check that it doesn't mention what you removed:"
                     "\n\n> " + " ".join(rec["bb"]["note"].split()))

with open(path, "w", encoding="utf-8") as fh:
    fh.write("[\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in data) + "\n]\n")
if os.environ.get("BODY_FILE"):
    with open(os.environ["BODY_FILE"], "w", encoding="utf-8") as fh:
        fh.write(body + "\n")
report("title=" + title, "GITHUB_OUTPUT")
report(body)
