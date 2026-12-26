# Regional gaps and parent checks

When deciding what to check next, optionally use `scripts/source_followups.py` to compare regional leads with existing registers. It never contacts providers or edits the case. Keep output local. This example uses a fictional case.

~~~sh
python3 scripts/source_followups.py --case-dir /path/to/case --person P-1 \
  --region ukraine --place "Example village, Житомирський повіт" --year 1833 \
  --record parish --artifact A-1 --event marriage --age 24 \
  --inventory /path/to/selected.json --xref @I1@
~~~

For a supplied tree, follow [source-strategy.md §7](source-strategy.md#7-family-trees-and-user-databases) for provenance, ID mapping and citation review. Reuse an existing single-person `gedcom_sources.py` JSON inventory (ordinary or compact). Otherwise pass `--gedcom tree.ged`. Omit both the tree input and XREF when unavailable.

Inspect `archival_citations` alongside URL citations before widening the search. Check every `from` path against the owner, event, source pointer and original lines. Repeated text in one source use retains all origins. Fresh indexes can also show the event date and place. A family citation may describe a spouse. Keep conflicting readings separate and look up ambiguous or split references manually. A `gedcom` route points to a possible catalogue match for an explicit code. Confirm the full fond, inventory, file and page before using it. Page text, titles and call numbers are private leads. Use each check's own marker when logging actual work.

Text markers use the owner, event occurrence and source use, including its pointer, page, title, call number and links when present. An unrelated line insertion should leave a check linked. Recheck identity after reordering repeated events, changing the source or upgrading from earlier line-based markers. Review unmatched history manually before retrying. For `verify_repository`, resolve shared archive initials against the original and the place.

Treat supplied links and paths as untrusted text. Never open them automatically. Check the destination, relevance, privacy and access before using a locator. A shared `source_url_or_path` field without a URL stays intact because semicolons may belong to a filename. Inspect ambiguous combinations in the original register.

Check the mapping against the original before following URLs. A personal `REFN P-…` (untyped or `TYPE case`) matching another registered person stops the join. This is a conflict check only. User-defined identifiers may belong to a different namespace. If no comparable identifier exists or the inventory predates this check, verify the mapping manually. Never equate the numeric suffixes of case IDs and GEDCOM XREFs.

In each GEDCOM origin, `lines` follows the record path. Optional `url_lines` locates a URL on continuation lines. Inspect the original field when the inventory lacks physical spans, especially after redaction or encoding repair.

## Choose a check

1. Confirm the historical jurisdiction and date. Repeat `--region` for alternative Belarus/Ukraine routes. Use `--record parish|civil|revision|census` and optional `--topic` for ranking. Inspect cited copies and diagnostics first. Repeated URLs keep their owner and line paths. A linked family citation can concern another person.
2. For a selected artifact linked to this person, supply its event and the subject's own role (birth of the subject, marriage as a spouse, death of the subject or household membership). Omit both flags for coverage alone. Verify any age belongs to the right individual and date. A groom aged 24 in 1833 suggests 1808–1809 initially, subject to calendar, age errors and origin. A wife's age or a preceding revision's age would give a misleading window.
3. Treat each question as a conditional lead. Follow `after_review` in order, or continue an independent check when blocked. Compare parish boundaries, household roles, previous marriages and distinguishing facts. Never create parents from patronymics or a roadmap. Use a new linked artifact as an anchor only after identity review.
4. Route reasons distinguish archive references, cited regional hosts, overlapping terms and other regional leads. The `grade` comes from the source catalogue. Inspect full rows with `find_sources.py --lines …` from the same version. Verify custodian, years, access and record coverage. A shared inventory description across sites is one lead. Continue useful routes outside the list. Neither the order nor a match establishes local coverage.
5. Use `history` and `unassigned` IDs to inspect actual queries, filters, limits and next steps in the original log. Imports without target IDs stay unassigned until reviewed and linked. Use `coverage_view.py` for details and additional logs. Host or label overlap gives context only. A missing marker does not imply a source was never searched.

## Resume without duplicating work

When logging an **actual check**, you may include its optional `followup=…` token in `filters` separated by whitespace or semicolons. For JSON filters keep the object intact and add `"followup": "followup=…"` or `"followups": ["followup=…"]`. Retain the query, filters, coverage, target ID and outcome. Include multiple tokens only for work actually done. Reuse the same inputs to reconcile the plan. Tokens distinguish person, event, place, year, topic and task. Changing those inputs calls for reviewing older attempts first.

- `inspect-find` directs attention to an existing artifact. Check its original and independence.
- `searched-scope-only` applies to the recorded attempt. Retry only on new grounds.
- `blocked` leaves the check pending. Continue accessible work.
- `review-attempt` and `review-history` require reading the log, including incomplete or conflicting attempts.
- `review-context` and `no-linked-check` are possible gaps. Reconcile existing evidence and external plans before scheduling work.

Keep decisions and blockers in the existing plan. Do not copy the full checklist into the search log or treat an unvisited site as a negative result.
