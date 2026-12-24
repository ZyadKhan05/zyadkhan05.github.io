# Palestine Divestment Map

An interactive map of US four-year colleges and their ties to the occupation: weapons research, military and police contracts, israeli institutions, endowments, tech, lobbying and their boards. Every tie links to a public source.

**[zyadkhan05.github.io](https://zyadkhan05.github.io)**

## Evidence

- **Documented:** a primary source, such as a contract, filing or the school's own page.
- **Reported:** credible reporting.
- **Lead:** worth checking, not confirmed yet.

## Suggesting a tie

1. Open a school on the map and press **Suggest a tie**, or open a new issue with the "Suggest a tie" form.
2. Fill in the category, evidence tier, a short title, the detail and at least one public source link.
3. A maintainer reviews it. Adding the `approved` label makes a GitHub Action add the tie to `schools.json` and open a pull request.
4. The tie goes live once that pull request is merged.

Something wrong or does not take a submission, please open an issue.

## Files

- `index.html`: the map
- `schools.json`: one school per line
- `map.json`: `schools.json` without the long text, so the map loads fast. Don't edit it; a GitHub Action rebuilds it when `schools.json` changes (or run `python3 scripts/build_map.py`)
- `states.json`: state shapes
