# Query case registers with SQLite

A person, a claim and its sources often occupy three CSVs. A SQL join can show both sides of a claim, keep copies from the same independence group visible, or recover the searches already made for a candidate. Use the snapshot for these questions when manual cross-referencing becomes cumbersome. Make research edits in the CSV registers and rerun the same command after saving them.

From the skill checkout, with two fictional case directories under an existing private research folder, run:

```sh
python3 scripts/build_register_db.py \
  --case-dir ~/kinship-cases/case-east --case-dir ~/kinship-cases/case-west \
  --output ~/kinship-cases/registers.sqlite
sqlite3 -readonly ~/kinship-cases/registers.sqlite
```

The builder uses Python's standard library. The second command is an optional way to run the queries below. Choose a trusted local output directory outside the skill. The snapshot contains the register text, including any private names, notes and source locators. Only the named register files are read. Scans, network resources and reports are never opened.

## Tables and joins

| Object | Contents |
| --- | --- |
| `persons`, `artifacts`, `claims`, `relationships`, `searches` | One row per CSV record. The key is `(case_id, register ID)`, for example `(case_id, claim_id)`. |
| `claim_artifacts`, `claim_persons` | Artifacts cited by a claim (roles `support` and `contra`) and persons it concerns. |
| `artifact_persons`, `artifact_claims`, `person_artifacts` | People mentioned on an artifact, claims listed on an artifact, and sources declared by a person. Each direction reflects its own CSV field. |
| `relationship_persons`, `relationship_claims`, `relationship_artifacts` | Both endpoints (roles `a` and `b`), cited claims and supporting or contradicting artifacts. |
| `search_persons`, `search_artifacts` | Search targets and artifacts returned. Searches with no result stay in `searches`. |
| `claim_history` | Optional `claims-history.csv` (template in `assets/`, rows appended by `register_edit.py`), keyed by `(case_id, claim_id, seq)`. Requires `claim_id`, integer `seq` and `text`. Accepts `date` and `moved`. |
| `v_claim_evidence`, `v_person_claims`, `v_person_artifacts` | Cited records with roles and independence groups, claims about a person, and records mentioning a person. |
| `v_dangling_refs` | Source row, CSV column and target ID for each reference missing in its own case. |
| `register_text` | One case-folded text per register row, keyed by `(case_id, register, id)`, with `ё` written as `е`. Use it to look for a reference, place or name in any column. |

Each bridge has `case_id`, `src_id`, `ref_id` and `role`. A repeated ID in one field gives one link. The original list remains in the register table. The directory's final name supplies `case_id`; supply each case explicitly and use distinct directory names. An identically named person or ID in a second case cannot resolve a link in the first.

The five bundled CSV headers define the standard columns. A partial case can contain any one or more of these registers. Absent registers yield empty tables. Columns absent from an older header read as SQL `NULL`; a present but empty CSV cell reads as an empty string. Additional named columns are carried through as text. `case_id` is reserved. The builder reads UTF-8 (including a BOM), preserves free text and trims whitespace around register IDs.

## Questions to try

Which records support or contradict this claim? Each result keeps the recorded independence group so a transcription and its source can be examined together.

```sql
SELECT role, artifact_id, source_title, independence_group, provenance_level, originality
FROM v_claim_evidence
WHERE case_id = 'case-east' AND claim_id = 'C-0001'
ORDER BY role, independence_group, artifact_id;
```

Which searches targeted this person, including attempts that produced no artifact?

```sql
SELECT s.search_id, s.query, s.source_or_domain, s.result_status, s.next_step
FROM searches AS s JOIN search_persons AS p
  ON p.case_id = s.case_id AND p.src_id = s.search_id
WHERE p.case_id = 'case-east' AND p.ref_id = 'P-0001'
ORDER BY s.timestamp, s.search_id;
```

Was this archive reference, place or name already searched or recorded? SQLite `LIKE` and `lower()` ignore letter case only for ASCII, so `Р-1234` and `р-1234` do not match in the register tables. Search `register_text` instead, typing the pattern in lowercase with `е` for `ё`. Each match names the register and row to open.

```sql
SELECT register, id
FROM register_text
WHERE case_id = 'case-east' AND instr(folded, 'р-1234') > 0
ORDER BY register, id;
```

Where does a reference need checking against its case files?

```sql
SELECT case_id, source_table, src_id, source_column, target_table, ref_id
FROM v_dangling_refs
ORDER BY case_id, source_table, src_id, source_column, ref_id;
```

A missing target can indicate a typo, an omitted register or an intentional reference to a different case. Inspect the cited row and run `scripts/audit_evidence.py` for the skill's evidence checks. Claim status and confidence come directly from the CSVs.

## Rebuilding

Finish saving the source registers before building. The command stages a complete snapshot before publishing it. A malformed CSV row or duplicate key aborts the build and preserves the previous snapshot. Reusing the output path replaces the contents of a snapshot made by this helper, including any manual SQL edits. An unrelated database is refused. Repeating the command with fewer cases exports just those cases.

Keep the output in a directory accessible only to the researcher. On POSIX a rebuild sets the snapshot and any existing WAL, shared-memory or rollback-journal files to mode `0600` before opening the database for writing. New journals inherit the private database permissions. On Windows, restrict access through the directory ACL. Choose another output name if a file appears during first publication, the database or a sidecar has multiple hard links, or only sidecars remain.
