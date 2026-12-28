# Reading parish register scans

Match the task. For transcription of one page or entry, give a locator and legibility qualifications. For a register search, report findings and actual coverage. Use existing case materials where relevant.

## Locating a book and resolving gaps

Reuse case citations, saved indexes and actual coverage. Select catalogue searches by the event, approximate period, settlement, denomination and parish where known. Use period evidence and relevant place-name variants to distinguish namesakes and parish affiliation; a village may lack its own church or change parish. Keep unresolved alternatives. For event-specific routes, including the bride's parish, see `field-lessons.md` §8.

For useful candidate books retain the catalogue link and known archival or collection, film/DGS and item identifiers. Compare place, parish, denomination, years, event sections and copy against the question. Distinguish mismatch from unknown. A catalogue range does not establish that every year, section or village is present. Resolve description/content conflicts under `search-result-validation.md`, including items within composite films. Catalogue presence, access and contents actually read remain separate.

Describe a suspected gap in the particular copy: filename-number gap, unloaded or omitted viewer image, damage, illegibility, discontinuous folios/act numbers, or missing section. Record available anchors on either side with their locators and visible year, section, folio and act numbers. Numbering, filming order, blank pages or volume boundaries may explain a jump. Continuous frame numbers do not establish completeness; a missing digital image does not establish loss of the original.

When resolving the gap matters, choose a promising alternative digitization or surviving copy under `field-lessons.md` §8. Check its own headings, neighboring content and provenance. Map filenames, frames and folios by verified anchors rather than a fixed offset; establish changed call numbers from a catalogue or concordance. Save the alternative locator, actual coverage, access limits and next useful check. Copies of one record do not independently corroborate it (`evidence-protocol.md`).

For a permitted local, nonrecursive image series whose filename numbering and expected bounds are known, optionally run `python3 "/path/to/installed-skill/scripts/scan_montage.py" "/path/to/frames" --audit-only --first N --last M`. This reports missing *filename numbers*, duplicate numbers and unnumbered images as JSON without requiring Pillow or opening images. It does not check image contents, download completeness or the original book. Confirm any suspected gap in the viewer or actual pages using the anchors above; filenames can follow another numbering scheme or intentionally omit numbers.

If the event still lacks a usable entry, follow the incident, household or legal consequences to another office under `source-strategy.md` §2. Keep the gap in the original series open.

## Reading a page or entry

- Survey columns, numbers and entry boundaries. Zoom small text with enough context to attach each name and role to the correct row. For a whole-page reading, compare the list of acts against the image to catch omissions.
- **Facing pages in separate frames.** For an act continuing onto another frame, match headings and act numbers. For a verso and the facing recto, check the folios as well. In a printed Orthodox register, names may be on the left and sponsors or sureties on the right. Compare wide strips that include neighboring rows. Trace the ruling across the gutter on the originals before assigning a role. Skew or different margins can shift a row even at the same crop height. Leave the link open if the row is unclear.
  - On permitted local copies, save crops outside the input folder. For two uniquely numbered frames, adapt the `scan_montage.py` example in `field-lessons.md` §1 with `--per-sheet 2 --half none` and a shared `--box` if it fits both pages. Otherwise crop each page separately. If already using [verso](https://github.com/verso-genealogy/verso/blob/v0.1.81/docs/scans.md#subcommands), `spread` can stack the bands for a verified folio pair. Check preset columns against the actual form. Record both frame locators and crop bounds.
- When a word may continue on the next line, compare both ends, even without a hyphen. For a disputed letter, especially a capital, compare visible strokes with clear same-hand examples for each plausible reading. Retain alternatives if examples are scarce. Known family readings may bias new transcriptions. Read each material entry from its own strokes and note any influence of a familiar variant. Distinguish given name, patronymic and surname from the full entry and columns. Keep original spelling, normalization and reconstruction from another document separate.
- Transcribe visible portions and mark doubtful reading, illegibility or an absent field. Test user-suggested readings against visible strokes and preserve uncertainty where insufficient. See `field-lessons.md` §1 on verifying visual readings.
- Give the supplied or visible locator: filename, PDF page, folio or frame, act number. Distinguish birth, baptism, death and burial dates. Check the section heading on the image when needed. For a short question extract relevant fields. For a verbatim transcript retain structure and original spelling as far as legibility permits.
- In Catholic and Uniate registers a surname column may be at the side or written vertically. Match it to the correct row. For language formulas see `field-lessons.md` §2.

## Searching a register

Before starting a new batch, identify the exact copy, section and dates. Check saved page text, tables and earlier downloads, then relevant shared indexes or transcriptions (for Ukraine see `regional-source-routes.md`, including Супряга). Search by call number and locality as well as title. Distinguish a catalogue search from a search **inside** a book. Check the provider's access, retention and training terms before sending queries. Keep private family data local unless authorized.

Compare processed pages with the needed section. A provider's count can include covers or duplicate frames and says nothing about name retrieval. Check known entries by eye and try their observed spelling variants. If retrieval fails, inspect the transcription, layout and image before changing search terms or reprocessing. Prioritize missing or unreliable pages and their neighbors. Preserve the earlier text and the link to the original. Two readings of one scan are one source.

Reuse a suitable transcription or index when available, applying relevant name, role and date variants. For permitted local page text, `scripts/htr_search.py` can shortlist pages from a transcription using the formats below. When a hit matches several names, check act boundaries and each person’s role before combining them into a family. Verify material details on the image when accessible and preserve the locator and actual search coverage under `search-result-validation.md`.

If usable text is missing for Russian-language Orthodox cursive (roughly 1780s–1920s), consider [DeepHoard](https://deephoard.org/about/) for **surname candidates** on permitted local scans. The [project](https://github.com/DenisGradov/DeepHoard) describes WebGPU and JPEG/PNG/WebP input. Check hardware, model download size and local retention first. Ask before installing or downloading models. Do not automate restricted downloads. Try a short run with known entries, masculine Cyrillic surnames and observed spelling variants. Check each highlighted line in the full act for role, name versus patronymic, date and parish. Record the original frame and search settings. A miss cannot exclude a person. Keep candidate exports separate from page transcripts and `htr_search.py` inputs. For saved replies or an existing local connection, see [read-only review](deephoard-mcp.md).

Use the title page, reference frames and book structure to choose sections, years and fields relevant to the question. Retain material candidates in scope, including as-yet unresolved namesakes. A contact sheet or OCR can identify frames for checking. Verify significant finds on the full image with relevant context. For preserving images and using overview strips see `field-lessons.md` §1.

For a composite volume worth revisiting, save a map in the plan or beside the scans. Tie it to the exact copy and call number. Record frame spans, parish, dates and section, separating inspected frames from inferred ranges. Sample headings and narrow a change by checking intermediate frames, then verify both sides. Mark unsampled gaps even between matching headings. A short section can intervene or recur elsewhere. A map guides reading and does not establish search coverage.

In consistory copies the parish may be in another archival unit for the same year. Additional acts may follow the certification entry, and filming may switch from single pages to double-page openings. When indicated, establish boundaries from the particular volume under `field-lessons.md`, “Order within a composite volume”.

When registers for the same parish overlap, compare the relevant entries by event type, date, place, participants and roles before skipping a volume or combining counts. Different couples or families can share a date and entry number. One copied entry does not establish that the whole volume is a copy. When entries document the same event, count it once and retain all relevant locators and discrepancies. Flag unresolved matches and explain their effect on the total, giving a range where possible. Assess source independence separately under `evidence-protocol.md`.

If thumbnails, contact sheets or OCR miss a narrow, well-supported window, consider where the first pass could have missed an entry. Zoom pale rows and unfamiliar parental formulas such as a mother named only as someone’s wife. Check section boundaries from the book’s structure. Births may appear in the next section by baptism date (`field-lessons.md` §1 on separating dates). If other children’s births anchor the window, check the relevant entries under `field-lessons.md` §8, “Event missing from the expected parish”. Choose between close reading and widening the search by likely benefit and access.

**Use register totals to locate missed entries.** A birth section may count receptions into the church separately (see `field-lessons.md` §2). If a monthly total differs from your count, check the heading, counting unit (people or acts) and period first. Compare the verified frames for that month in this copy with the reading log. Separate unlogged frames from partial readings, including rows checked only for infant names. Revisit those gaps before widening the search. Record any unexplained difference. Even matching counts cannot establish completeness or independently confirm an identity.

Read the full wording of a possible reception. The earlier name may appear only in the narrative, while the name column gives the new one. Search both forms and allow for an unchanged name. Distinguish the church keeping the register from the officiant’s stated affiliation. Attribute a change of faith only to the person and date documented.

Distinguish quick selection, close reading and gaps. Give actual sections, frames, fields and illegible areas. For extended searches save the next section in the existing plan. For coverage and negative results see `research-coordination.md`, “Extended scan reading”, and `evidence-protocol.md`, “Negative findings”.

## Coverage of a book read page by page

For a series of books read whole, keep one row per book in a `book-coverage.csv` inside the case, copied from the [blank CSV](../assets/book-coverage.csv). It replaces the per-book prose about coverage in the plan. The plan keeps the next step and the resumption point (`research-coordination.md`, “Extended scan reading”). Names found, with their frames, stay in the case registers.

- `reference`, `copy_or_link`: archival reference and the exact copy read. Coverage of one copy does not carry over to another.
- `office_or_title`, `years`, `record_types`: as the book gives them.
- `entries_range`, `entries_read`: first and last entry number, and how many entries were read.
- `frames_total`, `frames_read`: frames or PDF pages in the copy, and how many were opened.
- `illegible`, `to_recheck`: entries that could not be read, and entries to read again.
- `missing_face_count`, `missing_face_list`: entries whose front side, the one naming the people, is absent from the copy while the back or a neighbor shows that it existed.
- `missing_entries`: numbers absent from the copy altogether.
- `certification`: the closing certificate and the number of sheets or entries it states.
- `status`: `not-started`, `partial` or `read`. `notes`: what remains and anything unusual.

Reconcile the counts before setting `read`: `entries_read` against `entries_range`, and both against the certificate. In one civil marriage series a book held 322 entries under a numbered range of 1-320, another had December entries bound at the front, and a third had grey placeholder frames in place of entries, which a frame count alone would have hidden. Record a gap where it is and do not lower the total. If a book is read in several sittings, update its row.

## Machine recognition of a series

When a series lacks usable machine text, recognition of selected pages can shortlist frames. Choose a tool for the material and environment. For example, the [achimrabus/crnn-ctc-russian model card](https://huggingface.co/achimrabus/crnn-ctc-russian) describes an Apache-2.0 line model for eighteenth- to twentieth-century Russian handwriting, print and typescript, including pre-reform spelling. It requires separate line images. Segmentation affects quality. The skill does not bundle its code or weights. Alternatives are in the [Transkribus catalog](https://www.transkribus.org/models). Apply source and `privacy-and-safety.md` rules before external upload. Published metrics describe the model’s evaluation set. Assess usefulness on the target series against already-read entries.

Evaluate website AI readings the same way. To assess a tool or suspected error, compare significant names, places and dates against an entry already read visually, preferably from the same book or hand. If a conclusion depends on a machine-search miss, test the search against known entries in the relevant material. Record how many expected matches it recovers and what the sample covers. A control on one page, script or hand cannot establish completeness across unread pages. Preserve machine reading, correction and basis under `field-lessons.md` §1 on verifying visual readings. The author of [#370](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/370) reported that on 21 November 2026 MyHeritage Scribe AI gave different surnames for both parents and a different village in one nineteenth-century entry. This independently unreplicated example does not rate all service results.

Compare unusual spelling with the image. A scribe may have retained older forms. If a reading adds `ѣ`, `ѳ` or final `ъ` absent from a later Soviet form, check the names against the image or another reading.

A damaged surname root alone cannot exclude a candidate. Check the image or lower its priority. Context may show that a hit is a place or a given name instead. Record the basis for consequential exclusions.

When the user asks to share a machine-read index, label the recognition method and describe the checks actually performed, such as verified rows or page coverage. Note unresolved recognition errors and preserve the source locator. Describe manual transcription or review only for the portion checked.

Before sharing, consider a random sample when images are accessible and the volume justifies it. Pick pages by chance and compare every row on them with the image, including rows without an uncertainty mark, since a confident misreading carries none. When possible, have someone read the sample before seeing the index (`field-lessons.md` §1). Report pages, rows compared, errors found and rows that could not be read. If errors appear, check neighboring rows and the same hand or section before correcting only the sampled rows. A clean small sample does not show that the rest is free of errors.

When the user authorizes sharing with an indexing group, use its visible coordination notes to check for overlapping work. If someone is transcribing the same material, identify the machine-read index as a draft for comparison and respect the group's coordination rules.

`scripts/htr_search.py` searches existing local PAGE XML, ALTO, JSON or UTF-8 TXT recognition. Each file represents one page. Directory input is nonrecursive. JSON accepts a string array or `{"lines": [...]}` with strings or objects containing `text`. For other fields use `--json-field`.

```bash
python3 "/path/to/installed-skill/scripts/htr_search.py" "/path/to/case/sources/recognized" --term "Фамилия|Вариант" --term "Имя" --json
```

For one local series with matching filenames, add `--compare-images /path/to/frames` to that command. The optional JSON `image_comparison` compares exact, case-sensitive stems (e.g. `p007.jpg` and `p007.xml`) in a single nonrecursive JPG/PNG/TIFF/WebP folder against **all** supplied text files. Check `missing`, `empty`, `failed`, ambiguous groups and unpaired texts. For a unique pair, `conflicts` flags a different stem in PAGE `imageFilename` or ALTO `sourceImageInformation/fileName`. Renaming can explain a discrepancy. Keep books separate even when filenames agree. Resolve duplicate stems and check neighboring headings before aligning copies. The comparison reads no pixels, cannot detect frames missing from both sets and does not filter hits. Check input errors before interpreting any gaps.

Latin-script terms (Polish, German, Lithuanian) match a Latin representation without diacritics, Cyrillic terms a Cyrillic one. Latin searches retain other scripts embedded in the line and account for compatible Unicode forms and decomposed accents. Mixed Cyrillic terms with known Latin lookalikes retain the Cyrillic path. When either script is plausible, supply both, e.g. `--term "Визе|Wiese"`.

- Several expected words can rank pages when recognition misses a rare surname. The helper uses error-tolerant normalized stems. By default stems of up to four letters require exact matches. `--max-edits` sets tolerance, `--min-terms` the number of matching terms, and `--top` the number shown. These are selection heuristics. Words on a page can belong to different people or acts. Verify the actual entry on the image.
- Output records input path, matching line variants, effective tolerances and number of hits shown. Empty pages and read errors are separate. Useful results survive input/read errors with exit code 1, including a supplied directory containing no recognition files. Map inputs to original frames in the case. A file supplied through several paths counts once.
- For the control above, repeat `--known-page FILE` for pages read by eye. Supply the text path, filename or stem (e.g. `01.txt` or `01`). A control hit can still have an ambiguous image match. The count measures retrieval by the whole query with its `--min-terms` setting. To test a single term, use one `--term` with its variants. Distinguish hits below `--top` from misses and gaps in the input or recognition. Without a searchable control page, recall is unknown.
- A machine-search miss is limited by recognition quality and coverage. Choose images, alternative spellings or another source for the next useful check. Distinguish machine selection from visual reading under `research-coordination.md`, “Extended scan reading”, and original pages, OCR versions and actually checked areas under `field-lessons.md` §7 on OCR coverage and reprocessing. Retain known tool, version and material settings with results. Assess negative results and dependence of copies under `evidence-protocol.md`.

## Loading frames and indexes

Check viewer readiness and failures under `browser-and-captcha.md` §2, “Loading frames and indexes”. Count only viewed areas and record gaps as above. Respect an index-only mandate and mark unloaded cards unchecked.

An index link for an act may land on the annual title leaf or a repeated exposure. Once the image has loaded, check the volume, parish, year and act number on nearby frames. Cite the frame with the act. Never apply a fixed offset or treat a wrong landing page as a missing record.

### Resolution and image association

If strokes are indistinct, check zoom and available downloads for the chosen frame. Select a version where needed details are visible. Viewer size, pixel dimensions and variant labels help choose a copy. Inspect the fragment itself for quality. A legible screenshot or crop is usable within source copying rules. Record its bounds.

For image URLs from the viewer or its network log, associate URL, thumbnail and frame by available attributes, number and contents. Compare heading, pagination, act number or other visible markers. Network request order alone does not establish frame order. Apply the same check to alternate-resolution URLs. Save the archival unit link, frame locator and actual URL for the copy obtained. Verify URL pattern, availability and provenance on this material. Hash the bytes of the saved file with SHA-256.

### One frame from a large remote archive

If the source permits partial downloads, a trusted ZIP reader with HTTP range support can retrieve one image. Confirm the server returns 206 and the requested byte range. Use the central directory to select a regular image, limit compressed and expanded sizes, and save to a fresh local name. Reject links and unsafe paths. Check the size and CRC-32 against the directory to detect transfer errors. Preserve the original and convert a copy of JPEG XL frames if needed. Record the archive URL, member name and access date.

## Faded pages

Preserve the original separately. If zoom is insufficient, try gentle contrast adjustment or one color channel on a copy of the needed fragment. Compare with the original. Excessive sharpening, binarization and generative processing can erase faint strokes or introduce false detail. If marks remain insufficient, flag a gap or use a better available copy. Match tool and extent of processing to legibility and task.
