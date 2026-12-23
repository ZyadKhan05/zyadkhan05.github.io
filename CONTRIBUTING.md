# Suggesting a tie

1. Open a school on the map and press **Suggest a tie**, or open a new issue with the "Suggest a tie" form.
2. Fill in the category, evidence tier, a short title, the detail and at least one public source link.
3. A maintainer reviews the issue. Adding the `approved` label makes a GitHub Action add the tie to `schools.json` and open a pull request.
4. The tie goes live once that pull request is merged.

# Requesting a correction

A listing means we found a public source for a tie, not that the school or anyone named did anything wrong. If a listing is wrong, out of date or not backed by its source:

1. Open the school on the map and press **Request a correction**, or open a new issue with the "Request a correction" form. To ask privately, email divest.usm@proton.me.
2. A maintainer checks the claim against its source and fixes, downgrades or removes the listing. Corrections are never applied automatically.

# Removing a tie or a school (repository owner only)

1. Go to **Actions**, pick **Remove a tie or school** and press **Run workflow**.
2. Enter the school and leave the rest blank. The run's summary lists its ties with numbers.
3. Run it again with the tie number, or tick **Remove the whole school**.
4. Merge the pull request it opens. The removal goes live then.
