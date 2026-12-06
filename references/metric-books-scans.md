# Reading parish register scans

Match the task. For transcription of one page or entry, give a locator and legibility qualifications. For a register search, report findings and actual coverage. Use existing case materials where relevant.

## Locating a book and resolving gaps

Start with the event, estimated year or interval, settlement as recorded, denomination and known parish. Check source citations, saved indexes and previous coverage in the case before searching again. Search historical and variant place and parish names, administrative jurisdictions and relevant catalogues. A village need not have its own church; a parish or jurisdiction may change over time. Use evidence from the relevant period to distinguish same-named places and select plausible parishes. Keep uncertain alternatives open. For marriages consider the bride's parish when supported by the situation. See `field-lessons.md` §8 and `source-strategy.md` for other routes.

For each useful candidate, retain the catalogue link and precise archive, fond, inventory and file, or collection, film/DGS and item identifiers where known. Compare the stated settlement, parish, denomination, years, event sections and copy or volume against the target; distinguish mismatch from unknown, and a catalogue description from the contents actually checked. A range of years on a title does not guarantee every year, event section or village. Inspect title pages, headings, inventories and section boundaries when accessible, including items within composite films. Prefer the best-supported accessible match, but retain plausible alternatives and specific next checks. Report access separately from existence: a catalogue hit, restricted viewer, unavailable image and absent catalogue entry mean different things.

When the relevant part may be incomplete, identify the exact gap in the individual copy: missing filename, image that will not load, frame omitted from a viewer, damaged or illegible page, discontinuity in visible folios or act numbers, or missing section. Record the last and next verified anchors (viewer/frame URL and number, folio, year, event section and entry number if visible), plus what was actually inspected. A jump can also reflect numbering, filming order, blank or unnumbered pages, or a volume boundary. Do not equate viewer frames, downloaded filenames and archival folios, or extrapolate a fixed offset without checking anchors. A missing digital image does not establish that the paper original is lost, and continuous frame numbers do not establish completeness.

Search for the particular gap, not just another catalogue title: check the official archive and other catalogues/viewers for another digitization, film, item or surviving parish, deanery or consistory copy when applicable. Cross-reference current and historical call numbers only when supported by the catalogue or an archival concordance. Confirm location, years and event section from the alternative copy's own headings and compare its neighboring content and original provenance. Do not assume two digitizations are independent copies, or that frames and folios map one-to-one. Save the alternative locator, what it actually covers, restrictions and remaining uncertainties. If no accessible match is found, retain the exact gap and the next archive or catalogue to check; do not infer the record was absent or the original destroyed.

For a permitted local, nonrecursive image series whose filename numbering and expected bounds are known, optionally run `python scripts/scan_montage.py <folder> --audit-only --first N --last M`. This reports missing *filename numbers*, duplicate numbers and unnumbered images as JSON without requiring Pillow or opening images. It does not check image contents, download completeness or the original book. Confirm any suspected gap in the viewer or actual pages using the anchors above; filenames can follow another numbering scheme or intentionally omit numbers.

## Reading a page or entry

- Survey columns, numbers and entry boundaries. For an act continuing across an opening or adjacent frame, match headings and number. Zoom small text with enough context to attach each name and role to the correct row. For a whole-page reading, compare the list of acts against the image to catch omissions.
- When a word may continue on the next line, compare both ends, even without a hyphen. For a disputed letter, especially a capital, compare visible strokes with clear same-hand examples for each plausible reading. Retain alternatives if examples are scarce. Known family readings may bias new transcriptions. Read each material entry from its own strokes and note any influence of a familiar variant. Distinguish given name, patronymic and surname from the full entry and columns. Keep original spelling, normalization and reconstruction from another document separate.
- Transcribe visible portions and mark doubtful reading, illegibility or an absent field. Test user-suggested readings against visible strokes and preserve uncertainty where insufficient. See `field-lessons.md` §1 on verifying visual readings.
- Give the supplied or visible locator: filename, PDF page, folio or frame, act number. Distinguish birth, baptism, death and burial dates. Check the section heading on the image when needed. For a short question extract relevant fields. For a verbatim transcript retain structure and original spelling as far as legibility permits.
- In Catholic and Uniate registers a surname column may be at the side or written vertically. Match it to the correct row. For language formulas see `field-lessons.md` §2.

## Searching a register

Use the title page, reference frames and book structure to choose sections, years and fields relevant to the question. Retain material candidates in scope, including as-yet unresolved namesakes. A contact sheet or OCR can identify frames for checking. Verify significant finds on the full image with relevant context. For preserving images and using overview strips see `field-lessons.md` §1.

In consistory copies the parish may be in another archival unit for the same year. Additional acts may follow the certification entry, and filming may switch from single pages to double-page openings. When indicated, establish boundaries from the particular volume under `field-lessons.md`, “Order of parts in a composite volume”.

If thumbnails, contact sheets or OCR miss a narrow, well-supported window, consider where the first pass could have missed an entry. Zoom pale rows and unfamiliar parental formulas such as a mother named only as someone’s wife. Check section boundaries from the book’s structure. Births may appear in the next section by baptism date (`field-lessons.md` §1 on separating dates). If other children’s births anchor the window, check the relevant entries under §8. Choose between close reading and widening the search by likely benefit and access.

Distinguish quick selection, close reading and gaps. Give actual sections, frames, fields and illegible areas. For extended searches save the next section in the existing plan. For coverage and negative results see `research-coordination.md`, “Extended scan reading”, and `evidence-protocol.md`, “Negative findings”.

## Machine recognition of a series

When a series lacks usable machine text, recognition of selected pages can shortlist frames. Choose a tool for the material and environment. For example, the [achimrabus/crnn-ctc-russian model card](https://huggingface.co/achimrabus/crnn-ctc-russian) describes an Apache-2.0 line model for eighteenth- to twentieth-century Russian handwriting, print and typescript, including pre-reform spelling. It requires separate line images. Segmentation affects quality. The skill does not bundle its code or weights. Alternatives are in the [Transkribus catalog](https://www.transkribus.org/models). Apply source and `privacy-and-safety.md` rules before external upload. Published metrics describe the model’s evaluation set. Assess usefulness on the target series against already-read entries.

Evaluate website AI readings the same way. To assess a tool or suspected error, compare significant names, places and dates against an entry already read visually, preferably from the same book or hand. One success does not establish series-wide accuracy. Preserve machine reading, correction and basis under `field-lessons.md` §1 on verifying visual readings. The author of [#370](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/370) reported that on 21 November 2026 MyHeritage Scribe AI gave different surnames for both parents and a different village in one nineteenth-century entry. This independently unreplicated example does not rate all service results.

`scripts/htr_search.py` searches existing local PAGE XML, ALTO, JSON or UTF-8 TXT recognition. Each file represents one page. Directory input is nonrecursive. JSON accepts a string array or `{"lines": [...]}` with strings or objects containing `text`. For other fields use `--json-field`.

```bash
python scripts/htr_search.py <case>/sources/recognized --term "Фамилия|Вариант" --term "Имя" --json
```

Latin-script terms (Polish, German, Lithuanian) match a Latin representation without diacritics, Cyrillic terms a Cyrillic one. Latin searches retain other scripts embedded in the line and account for compatible Unicode forms and decomposed accents. Mixed Cyrillic terms with known Latin lookalikes retain the Cyrillic path. When either script is plausible, supply both, e.g. `--term "Визе|Wiese"`.

- Several expected words can rank pages when recognition misses a rare surname. The helper uses error-tolerant normalized stems. By default stems of up to four letters require exact matches. `--max-edits` sets tolerance, `--min-terms` the number of matching terms, and `--top` the number shown. These are selection heuristics. Words on a page can belong to different people or acts. Verify the actual entry on the image.
- Output records input path, matching line variants, effective tolerances and number of hits shown. Empty pages and read errors are separate. Useful results survive input/read errors with exit code 1, including a supplied directory containing no recognition files. Map inputs to original frames in the case. A file supplied through several paths counts once.
- A machine-search miss is limited by recognition quality and coverage. Choose images, alternative spellings or another source for the next useful check. Distinguish machine selection from visual reading under `research-coordination.md`, “Extended scan reading”, and original pages, OCR versions and actually checked areas under `field-lessons.md` §7 on OCR coverage and reprocessing. Retain known tool, version and material settings with results. Assess negative results and dependence of copies under `evidence-protocol.md`.

## Loading frames and indexes

Check viewer readiness and failures under `browser-and-captcha.md` §2, “Loading frames and indexes”. Count only viewed areas and record gaps as above. Respect an index-only mandate and mark unloaded cards unchecked.

### Resolution and image association

If strokes are indistinct, check zoom and available downloads for the chosen frame. Select a version where needed details are visible. Viewer size, pixel dimensions and variant labels help choose a copy. Inspect the fragment itself for quality. A legible screenshot or crop is usable within source copying rules. Record its bounds.

For image URLs from the viewer or its network log, associate URL, thumbnail and frame by available attributes, number and contents. Compare heading, pagination, act number or other visible markers. Network request order alone does not establish frame order. Apply the same check to alternate-resolution URLs. Save the archival unit link, frame locator and actual URL for the copy obtained. Verify URL pattern, availability and provenance on this material. Hash the bytes of the saved file with SHA-256.

## Faded pages

Preserve the original separately. If zoom is insufficient, try gentle contrast adjustment or one color channel on a copy of the needed fragment. Compare with the original. Excessive sharpening, binarization and generative processing can erase faint strokes or introduce false detail. If marks remain insufficient, flag a gap or use a better available copy. Match tool and extent of processing to legibility and task.
