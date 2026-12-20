# Reading parish register scans

Match the task. For transcription of one page or entry, give a locator and legibility qualifications. For a register search, report findings and actual coverage. Use existing case materials where relevant.

## Locating a book and resolving gaps

Reuse case citations, saved indexes and actual coverage. Select catalogue searches by the event, approximate period, settlement, denomination and parish where known. Use period evidence and relevant place-name variants to distinguish namesakes and parish affiliation; a village may lack its own church or change parish. Keep unresolved alternatives. For event-specific routes, including the bride's parish, see `field-lessons.md` §8.

For useful candidate books retain the catalogue link and known archival or collection, film/DGS and item identifiers. Compare place, parish, denomination, years, event sections and copy against the question. Distinguish mismatch from unknown. A catalogue range does not establish that every year, section or village is present. Resolve description/content conflicts under `search-result-validation.md`, including items within composite films. Catalogue presence, access and contents actually read remain separate.

Describe a suspected gap in the particular copy: filename-number gap, unloaded or omitted viewer image, damage, illegibility, discontinuous folios/act numbers, or missing section. Record available anchors on either side with their locators and visible year, section, folio and act numbers. Numbering, filming order, blank pages or volume boundaries may explain a jump. Continuous frame numbers do not establish completeness; a missing digital image does not establish loss of the original.

When resolving the gap matters, choose a promising alternative digitization or surviving copy under `field-lessons.md` §8. Check its own headings, neighboring content and provenance. Map filenames, frames and folios by verified anchors rather than a fixed offset; establish changed call numbers from a catalogue or concordance. Save the alternative locator, actual coverage, access limits and next useful check. Copies of one record do not independently corroborate it (`evidence-protocol.md`).

For a permitted local, nonrecursive image series whose filename numbering and expected bounds are known, optionally run `python3 "/path/to/installed-skill/scripts/scan_montage.py" "/path/to/frames" --audit-only --first N --last M`. This reports missing *filename numbers*, duplicate numbers and unnumbered images as JSON without requiring Pillow or opening images. It does not check image contents, download completeness or the original book. Confirm any suspected gap in the viewer or actual pages using the anchors above; filenames can follow another numbering scheme or intentionally omit numbers.

## Reading a page or entry

- Survey columns, numbers and entry boundaries. For an act continuing across an opening or adjacent frame, match headings and number. Zoom small text with enough context to attach each name and role to the correct row. For a whole-page reading, compare the list of acts against the image to catch omissions.
- When a word may continue on the next line, compare both ends, even without a hyphen. For a disputed letter, especially a capital, compare visible strokes with clear same-hand examples for each plausible reading. Retain alternatives if examples are scarce. Known family readings may bias new transcriptions. Read each material entry from its own strokes and note any influence of a familiar variant. Distinguish given name, patronymic and surname from the full entry and columns. Keep original spelling, normalization and reconstruction from another document separate.
- Transcribe visible portions and mark doubtful reading, illegibility or an absent field. Test user-suggested readings against visible strokes and preserve uncertainty where insufficient. See `field-lessons.md` §1 on verifying visual readings.
- Give the supplied or visible locator: filename, PDF page, folio or frame, act number. Distinguish birth, baptism, death and burial dates. Check the section heading on the image when needed. For a short question extract relevant fields. For a verbatim transcript retain structure and original spelling as far as legibility permits.
- In Catholic and Uniate registers a surname column may be at the side or written vertically. Match it to the correct row. For language formulas see `field-lessons.md` §2.

### Optional crop helpers for Orthodox metrical books (verso)

For a permitted local series of a printed-form Orthodox metrical book (three parts: births, marriages, deaths), the separate [verso](https://github.com/verso-genealogy/verso) library (Apache-2.0, Python 3.14+) can prepare crops for reading. The skill does not bundle it. `uvx` runs it in its own environment without installing it into the skill's Python; its scan commands read and write local files only. Write output outside the frames folder.

A typical pass, from finding the parts to one entry at reading zoom (`uvx` downloads Python 3.14 and the packages on first use):

```bash
uvx --python 3.14 --from "verso-core[scans]" --with verso-ru verso scans check "/path/to/frames" --first 12 --last 40
uvx --python 3.14 --from "verso-core[scans]" --with verso-ru verso scans headers "/path/to/frames" --out "/path/to/case/work/headers"
uvx --python 3.14 --from "verso-core[scans]" --with verso-ru verso scans crops "/path/to/frames" --part 1 --from 12 --to 20 --out "/path/to/case/work/crops-part1"
uvx --python 3.14 --from "verso-core[scans]" --with verso-ru verso scans spread "/path/to/frames" --folio 12об --band 0.30 0.55 --out "/path/to/case/work/spread-12v.jpg"
uvx --python 3.14 --from "verso-core[scans]" --with verso-ru verso scans zoom "/path/to/frames" --folio 12об --part 1 --col godparents --row 3 12 --out "/path/to/case/work/zoom-12v-3.jpg"
uvx --python 3.14 --from "verso-core[scans]" --with verso-ru verso scans rows "/path/to/frames" --part 1 --folio 12об 13об --out "/path/to/case/work/rows-12v-13v.jpg"
```

`verso scans --help` lists all scan commands, and `verso scans <command> --help` lists each command's options, including the `--col` names per part.

- `spread --folio 12об --band Y0 Y1` stacks the same height band of a verso and the facing recto, so a row on top is the same act as the row at that height below. Use it when names (verso) and sponsors, witnesses or sureties (recto) sit in separate image files. It does not replace checking the act number on both halves.
- `crops --part 1|2|3` crops only the name columns of that part at higher zoom; `--with-count` keeps the act-number column, needed to tie a row to its number. `zoom --folio 12об --part 1 --col godparents --row 3 12` cuts one entry at 6×. Rows are an even division of the writing area. If the band misses, widen `--pad` or give `--box` in page fractions.
- `headers` makes contact sheets of the running headers to find where each part begins. `rows --part 1 --folio 12об 13об` marks entry starts in the number column for checking act boundaries. `check --first N --last M` lists leaves absent from the filenames and exits 1 when it finds any, with the same limits as `scan_montage.py --audit-only`.
- `check` and `spread` need files named by folio (`12.jpg`, `12об.jpg`). `crops`, `zoom`, `rows` and `headers` take `--frames` to number by frame position instead. The column presets assume the standard printed form. Check that a crop contains the needed column, and set `--x0`/`--x1` or `--box` otherwise. Each command prints the leaf and page fractions it used. Record them as the crop bounds.
- Enlargement creates no new detail. Treat crops as a reading aid, verify consequential readings on the original image and preserve the original (see “Resolution and image association” below and `field-lessons.md` §1 on visual reading checks).

## Searching a register

Reuse a suitable transcription or index when available, applying relevant name, role and date variants. For permitted local page text, `scripts/htr_search.py` can shortlist pages from a transcription using the formats below. When a hit matches several names, check act boundaries and each person’s role before combining them into a family. Verify material details on the image when accessible and preserve the locator and actual search coverage under `search-result-validation.md`.

Use the title page, reference frames and book structure to choose sections, years and fields relevant to the question. Retain material candidates in scope, including as-yet unresolved namesakes. A contact sheet or OCR can identify frames for checking. Verify significant finds on the full image with relevant context. For preserving images and using overview strips see `field-lessons.md` §1.

In consistory copies the parish may be in another archival unit for the same year. Additional acts may follow the certification entry, and filming may switch from single pages to double-page openings. When indicated, establish boundaries from the particular volume under `field-lessons.md`, “Order within a composite volume”.

When registers for the same parish overlap, compare the relevant entries by event type, date, place, participants and roles before skipping a volume or combining counts. Different couples or families can share a date and entry number. One copied entry does not establish that the whole volume is a copy. When entries document the same event, count it once and retain all relevant locators and discrepancies. Flag unresolved matches and explain their effect on the total, giving a range where possible. Assess source independence separately under `evidence-protocol.md`.

If thumbnails, contact sheets or OCR miss a narrow, well-supported window, consider where the first pass could have missed an entry. Zoom pale rows and unfamiliar parental formulas such as a mother named only as someone’s wife. Check section boundaries from the book’s structure. Births may appear in the next section by baptism date (`field-lessons.md` §1 on separating dates). If other children’s births anchor the window, check the relevant entries under `field-lessons.md` §8, “Event missing from the expected parish”. Choose between close reading and widening the search by likely benefit and access.

Distinguish quick selection, close reading and gaps. Give actual sections, frames, fields and illegible areas. For extended searches save the next section in the existing plan. For coverage and negative results see `research-coordination.md`, “Extended scan reading”, and `evidence-protocol.md`, “Negative findings”.

## Machine recognition of a series

When a series lacks usable machine text, recognition of selected pages can shortlist frames. Choose a tool for the material and environment. For example, the [achimrabus/crnn-ctc-russian model card](https://huggingface.co/achimrabus/crnn-ctc-russian) describes an Apache-2.0 line model for eighteenth- to twentieth-century Russian handwriting, print and typescript, including pre-reform spelling. It requires separate line images. Segmentation affects quality. The skill does not bundle its code or weights. Alternatives are in the [Transkribus catalog](https://www.transkribus.org/models). Apply source and `privacy-and-safety.md` rules before external upload. Published metrics describe the model’s evaluation set. Assess usefulness on the target series against already-read entries.

Evaluate website AI readings the same way. To assess a tool or suspected error, compare significant names, places and dates against an entry already read visually, preferably from the same book or hand. If a conclusion depends on a machine-search miss, test the search against known entries in the relevant material. Record how many expected matches it recovers and what the sample covers. A control on one page, script or hand cannot establish completeness across unread pages. Preserve machine reading, correction and basis under `field-lessons.md` §1 on verifying visual readings. The author of [#370](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/370) reported that on 21 November 2026 MyHeritage Scribe AI gave different surnames for both parents and a different village in one nineteenth-century entry. This independently unreplicated example does not rate all service results.

When the user asks to share a machine-read index, label the recognition method and describe the checks actually performed, such as verified rows or page coverage. Note unresolved recognition errors and preserve the source locator. Describe manual transcription or review only for the portion checked.

When the user authorizes sharing with an indexing group, use its visible coordination notes to check for overlapping work. If someone is transcribing the same material, identify the machine-read index as a draft for comparison and respect the group's coordination rules.

`scripts/htr_search.py` searches existing local PAGE XML, ALTO, JSON or UTF-8 TXT recognition. Each file represents one page. Directory input is nonrecursive. JSON accepts a string array or `{"lines": [...]}` with strings or objects containing `text`. For other fields use `--json-field`.

```bash
python3 "/path/to/installed-skill/scripts/htr_search.py" "/path/to/case/sources/recognized" --term "Фамилия|Вариант" --term "Имя" --json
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
