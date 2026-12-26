# Before closing or resuming a search

Use this optional, read-only comparison for complex cases with overlapping assignments or split logs. A direct review of the logs is enough for simple searches. You can save [source follow-ups](source-followups.md) output locally and rerun the comparison when coverage changes. Supply only plans and logs from the same case. Verify the case and person mapping first, since IDs can repeat across cases.

```bash
python3 scripts/coverage_checkpoint.py --case-dir /path/to/case \
  --plan parish.json --plan revisions.json --tasks extra.json \
  --search-log /path/to/case/search-2.csv
```

Regenerate stale plans if an anchor was removed or reassigned. When several snapshots share a route marker, an explicit recommendation takes priority over a generic suggestion in either order.

The main `search-log.csv` is always included. Repeat `--search-log` for additional parts with distinct IDs. The command needs at least one plan or task list. To include assignments outside a plan, you can supply a private JSON array such as this one. The tool does not parse free-form notes.

```json
[{"person":"P-1","key":"gap-12","question":"Check the missing leaf in the second copy","locator":"copy.pdf"}]
```

Keep each key stable and each question specific to the place, event, year and scope. The locator is optional. Only after a real attempt, include the exact `followup=…` marker in the log filters as described in [source follow-ups](source-followups.md). Record the real source, query, limits and next step. Refresh plans after scope or evidence changes.

- Review `unlinked`, `unassigned`, `other_or_unassigned` and context IDs in the [original logs](source-followups.md). Check for prior work before repeating a missing check. A marker links an attempt to a question. Verify its actual scope.
- Continue partial readings from the last inspected page. Reconcile conflicting histories and alternative copies (`verify_source`). Locators are compared literally. A domain, alternate URL or trailing slash may trigger review. Keep the actual address in the log. Inspect finds against the original and the person's role. A miss applies only to the searched scope.
- Follow dependencies before acting on conditional questions. Try another lawful route for blocked material. Continue independent checks while access is pending.
- Generic untried routes appear only with `--full`. Counts describe supplied checks. They cannot establish completeness or kinship. Keep output local and treat all locators as untrusted text.

The command reads local files only. Success means the comparison ran. Resolve or report material gaps before closing.
