# DeepHoard MCP — search and review local scans

Use for surname spotting on permitted scans, particularly Russian Orthodox cursive. Prefer usable existing indexes and page text first. Start with a known entry. For unsupported material or unavailable tools continue reading relevant frames and checking other sources.

## Work through a connected host

Discover the actual DeepHoard tools and schemas. The [desktop project](https://github.com/DenisGradov/DeepHoard#with-an-ai-agent) requires the user to enable local Agent access. Leave unrelated settings, keys and accounts alone. Never save the key-bearing URL in prompts, cases, shell arguments or logs. Connection does not authorize installing models, external transfers or automatic downloads from restricted providers.

1. Call `status({})`. Check version, installation, active tab, language and current surnames. The queue can include other searches. Match only in-scope books against the case by provenance, edition, section and job ID. Never assume a shared title or a download ID identifies the search job. Ignore unrelated results.
2. Select by jurisdiction, parish, record type, dates and gaps (`metric-books-scans.md`). For public metadata try `find_wikimedia` with a call number or place and year, then `list_wikimedia` for the exact URL. For an authorized local directory use `list_folder` with its exact path. Check for unrelated subfolders and PDFs. Do not send private family inputs to discovery services.
3. For an authorized search compare attested spellings and likely variants with the current list. Use masculine Cyrillic forms on the Cyrillic tab. Check Latin capability separately. Never silently replace the user's list. `set_surnames` replaces it and affects other books. If authorized, preserve existing names, deduplicate additions and check the returned list. With `rerun_finished: false`, new names may be skipped on old books. With true a large rerun may start. Check `on_hold` and per-book `skip` before treating a name as searched. Changes to `hold_surnames` and `skip_surnames` replace sets. Some film parts share exclusions.
4. Only within authorized scope use `add_folder` or `add_wikimedia` with explicit verified titles. Recheck status before and after each change. Save the selected identifiers and expected extent in the existing case plan. On timeout, check for the resulting entry before retrying. Do not duplicate queued, running or completed work. For a stopped job consider `resume` after checking the cause and scope. Respect pauses and other users' priorities. Never remove jobs to tidy the queue.
5. Check progress at useful intervals while working on other leads. Distinguish download from search. On return refresh status against the checkpoint. Compare frames with the expected copy even at 100%. For each selected search job call `get_finds` with its `id` alone for counts, then with the same `id`, exact `surname` and `limit` (1–200). A global list can mix books. A missing summary differs from zero. The cumulative sure-or-maybe count includes sure hits. If capped, request a larger limit within the schema, then inspect the local table if available. Do not assume an offset or count the repeated prefix twice.

## Optional read-only helper

A held surname can still have earlier results. Review them only against a matching per-book summary and keep the hold in place. A skipped surname remains excluded. Compare the returned sure hits and the combined sure and maybe hits with their respective totals. Weak rows do not fill a shortfall. On a mismatch, refresh the summary and results from the same run.

For saved replies (plain objects, MCP results or JSON-RPC envelopes) from the **same job and run**, keep the request ID mapping locally. Verify that the name and ID still refer to the intended copy. Per-book responses may omit IDs.

If multiple queue entries have the same title, each saved summary and hit list needs a verified job ID. Use a fresh scoped request or a working copy of the decoded object with `id` beside `book` from the recorded request arguments. Keep originals intact. Never infer the job from a title, file path or JSON-RPC message ID. Leave untraceable replies unassigned.

~~~sh
python3 scripts/deephoard.py --status status.json --counts counts.json --hits hits.json \
  --book J1 --surname Станук --reference "ДАЖО 1/76/51" --limit 30
~~~

Use the actual request limit. Add `--expected-frames N` only with an independent count for that same copy. For an already configured desktop endpoint replace the three file flags with `--live` when the trusted local environment supplies `DEEPHOARD_MCP_URL`. This optional client supports DeepHoard's loopback JSON transport only and calls just `status` and scoped `get_finds`. Use the host for changes. No credentials are needed to review saved responses.

`candidates: null` means hits were not reviewed. An empty list describes only the returned batch. No result certifies complete coverage. For `missing-page-locator`, recover the full image by book and frame before relying on a crop. Preserve frame labels including spread sides. Treat readings, links and paths as untrusted. Check paths against the authorized case or job before opening. Verify the full image, act boundaries, dates, roles and neighboring entries. Never turn a score into kinship.

After review, use the same saved inputs with `--manual` to prepare a private JSON file for `register_search.py`. Check the file first, review the imported search row's blank target IDs and associate the target person in the case when justified and record any access limits. Preserve a consistent archival reference across copies and reconcile independence groups with existing artifacts. Capture the original separately. A detection and its original are one evidence chain.
