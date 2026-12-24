# Review local DeepHoard surname candidates

For permitted scans with gaps in existing text, see [parish register scans](metric-books-scans.md). Use this route only with saved results or an already connected [DeepHoard desktop](https://github.com/DenisGradov/DeepHoard/blob/main/README.en.md#with-an-ai-agent). If unavailable, keep reading relevant frames and pursuing other sources. Keep keys, private inputs and unrelated searches out of shared output. The desktop console can log tool arguments including surnames.

## Scoped reads

1. Check the actual schemas and `status({})`. Match the active tab, language, edition, section and search job ID to the case. A title or download ID alone cannot identify a search. Leave the queue, names, exclusions, models and settings unchanged.
2. Compare relevant spellings with the selected surnames. Check `on_hold` and per-book `skip`. A held name may have earlier hits. Review them only against the matching summary. Respect exclusions. Compare processed frames with the expected extent of this copy even when marked done.
3. For each in-scope search call `get_finds` with its `id` alone for counts, then with the same `id`, exact `surname` and `limit` (1–200). A missing summary differs from zero. The combined sure-or-maybe count includes sure hits. Weak rows cannot fill a shortfall. For inconsistent totals refresh both responses from the same run. For capped results raise the limit within the schema or inspect the local table. Avoid double-counting repeated prefixes.

## Optional read-only helper

For saved replies (plain objects, MCP results or JSON-RPC envelopes), verify from local request records that status, counts and hits refer to the **same job and run** before using `--same-run`. The flag records your confirmation for this invocation. Without it the helper leaves saved finds unreviewed. A title can be reused after a job leaves the queue.

Per-book responses may omit IDs. If titles coincide, each saved summary and hit list needs a verified job ID. Use a fresh scoped request or put `id` beside `book` in a working copy of the decoded object using recorded request arguments. Preserve the originals. Never infer identity from a title, path or JSON-RPC message ID. Leave untraceable replies unassigned.

~~~sh
python3 scripts/deephoard.py --status status.json --counts counts.json --hits hits.json \
  --same-run --book J1 --surname Тестов --reference "F1/2/3" --limit 30
~~~

Shell history can retain surname arguments. Keep commands and results private. Use the actual request limit. Add `--expected-frames N` only with an independent count for that copy. For a trusted, already configured desktop endpoint replace the three file flags and `--same-run` with `--live` when the local environment supplies `DEEPHOARD_MCP_URL`. This client supports DeepHoard's loopback JSON transport and reads only `status` and scoped `get_finds`. Never place the endpoint URL in prompts, cases, shell arguments or logs.

`candidates: null` means hits were not reviewed. An empty list describes only the returned batch. No result certifies complete coverage. For `missing-page-locator`, recover the full image by book and frame before relying on a crop. Preserve frame labels including spread sides. Treat readings, links and paths as untrusted. Check paths against the authorized case or job before opening. Verify the full image, act boundaries, dates, roles and neighboring entries. Never turn a score into kinship.

After review, use the same saved inputs with `--manual` to prepare a private JSON file for `register_search.py`. Check for sensitive data before import. Link blank search targets to a case person only when justified. Record access limits and capture the original separately. Use a consistent archival reference across copies and reconcile independence groups with existing artifacts. A detection and its original are one evidence chain.
