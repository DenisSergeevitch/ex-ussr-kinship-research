# Finding a person’s photograph

Read at step 6a. Look for photographs alongside documents in the main research pass and include them in coverage.

## 1. Where to look

Start with family materials. Assess each photograph and inscription separately (`evidence-protocol.md`).

1. **User documents and albums.** Passports, identity cards, passes, membership, union and employment books, student and military IDs may include photographs. Inspect images and inscriptions on supplied backs. Crop copies, preserve originals and flag missing backs while continuing.
2. **Family-run pages and trees.** Search FamilySearch, Geni, MyHeritage and relevant memorial sites using their own search (`source-strategy.md` §12). Examples include «Бессмертный полк» and «Дорога памяти» for wartime participants, «Бессмертный барак» and «Последний адрес» for victims of repression, and Yad Vashem Pages of Testimony for Holocaust victims.
   **Память народа registration cards (2a).** On 30 October 2026 the author of [#91](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/91) reported photos on some personnel and military commissariat index entries despite restricted card scans. Verify the image and its association with the entry. Save URL and record type. “Документ находится в: ЦАМО” identifies a custodian without guaranteeing a better print or access to it. See `correspondence.md` for requests.
3. **Group portraits.** Check school, technical college, enterprise, collective farm, church and Jewish community websites and museums, class and workplace photos, anniversary volumes and local Yizkor books.
4. **Gravestones.** Twentieth-century monuments often include portrait medallions. Check cemetery databases and photography projects. Public funeral-agency reports about relatives’ funerals sometimes capture neighboring monuments (`field-lessons.md` §5).
5. **Local newspapers and obituaries.** Check district and factory papers and archive websites with photographic collections.
6. **Files that may contain photos.** Passport files, emigration and naturalization applications, employee and student files. Coverage depends on country, period, file type and survival. Investigation files of repression victims sometimes contain front/profile photos. Check relevant inventories and scans and report sensitively. Prepare an archive request for inaccessible files.
7. **Archival photograph collections.** Search catalogs and digital collections. Use the reference code to request an unavailable image.
8. **Auctions and flea markets.** Where relevant, search public historical photo, postcard and document lots by surname, place or studio. Assess the item’s inscription separately from the seller’s description. Save significant URLs, lot numbers, viewing dates and excerpts permitted by platform rules. Descriptions and watermarks may identify the original posting of a forwarded image. Messaging, bidding and buying each require a separate user instruction. See `seed-sources.md` for examples.

## 2. Identification

- Base identification on **inscription and provenance**, such as a page author’s caption, writing on the reverse, book caption or archive inventory. Cross-check documents. Captions can be wrong.
- Never use facial recognition or reverse image search on photos of living people. Resemblance alone is not proof.
- Preserve a relative’s identification as oral testimony: who identified the person, when, and whether from personal acquaintance, an inscription or comparison of family photos. Assess provenance and dependence under `evidence-protocol.md` §6. Another narrator or researcher does not automatically supply an independent chain. Assess the image-to-record and person-to-family links separately, preserving uncertainty.
- For group portraits, record stated row, counting direction and source of identification, e.g. “family caption: second from left in front row”. Leave uncertain positions unresolved. Transcribe the reverse separately from subsequent testimony.
- Link a later identification or corrected reading to the photo and source, preserving the previous version. Reassess dependent identities, relationships and outputs under “Handling conflicts” in `evidence-protocol.md`.
- Preserve conflicting captions and documents, e.g. a reverse labeled “Kyiv, 1930” versus a documented move to Kyiv in 1934.

### Matching loose fronts and backs

- Record what you actually inspected for each file. A contact sheet can locate a print and a text scan can flag a caption. Inspect the best available detail. Qualify the reading if only a crop or contact sheet survives. Distinguish files, views and physical prints in coverage totals.
- To pair a loose back with a print, orient both consistently and compare the reversed outline. Check distinctive tears, clipped corners, creases and edge losses. Adjacent filenames or scan times can suggest a sequence. They cannot establish the pairing or date the event. A common paper size or a generic scalloped border carries little weight. Check competing prints and retain separate file references.
- Grade the pairing separately from the transcription and the identification of the people. A matching tear can link two sides even if the inscription remains unreadable. Describe any display flip and keep the originals as in §4.

## 3. Dating

Record the proposed date as a hypothesis with its basis.

### General clues

- **Studio.** Compare embossed or stamped city and owner on mounts and backs against directories and address calendars giving studio operating dates.
- **Format and finish.** Compare support, mount and edges with dated examples from that country. One clue rarely fixes a date.
- **Clothing, hairstyles and interiors** offer rough indications only.
- **Document photos.** If affixed at issue, the photograph was taken by that date. The issue date is not the exposure date. Check for later replacements and copies.
- **Dates on files from correspondence.** A filename or message date may mark sending, forwarding, export or creation of a digital copy. On 8 November 2026 the author of [#193](https://github.com/DenisSergeevitch/ex-ussr-kinship-research/pull/193) reported 2020s forwarding dates on old family photos and letters in a Telegram export. Establish the date’s meaning from available export fields and provenance or mark it unknown. Separate message/copy dates from image dating based on inscription, contents and provenance. Preserve original file, filename and relevant message excerpt without unrelated correspondence.

### Military uniforms (if the subject served)

- **1943-pattern Red Army shoulder boards** were introduced in January 1943 ([Military Historical Museum of Artillery](https://museum-artillery.ru/ru/temporal/exhibitions-archive/pogonyi.html)). A lower bound of 1943 applies only to a verified contemporary Red Army uniform, excluding imperial and foreign uniforms, costumes and reenactments.
- **Collar tabs with «кубари» and «шпалы»** are characteristic of pre-reform Red Army uniforms. Transition was gradual, so they cannot establish an exact date alone.
- Compare rank on shoulder boards (stars and stripes) against documented promotion dates.
- For Imperial Russian Army uniforms, identify branch and rank from shoulder boards and cuffs using uniform references.

## 4. Download and storage

- Save relevant historical photographs and excerpts when the source permits. The research request covers routine individual files.
- Use the highest resolution available through the viewer or original link. Artificial enlargement adds no detail.
- Save in the case’s `photos/` with descriptive names for the subject or period.
- Maintain an adjacent `README.md` from `assets/photos-readme.template.md`: file, contents, dating and basis, source URL or document, size, caption notes and discrepancies.
- Compare a newly supplied reverse or rephotograph with the registered image. Record verified links in existing case files, distinguishing physical print, side and digital version when known. Preserve originals. Leave uncertain matches hypothetical and continue.
- Register each photo separately in `artifact-register.csv` with `source_type: photograph` and SHA-256. Set `originality` according to established provenance under `evidence-protocol.md`. A digital file may represent a derivative.
- Scans found with photos (extracts, certificates, IDs) may also go in `photos/`. Explicitly label them as documents in the README.

## 5. Privacy

- Collect additional photos of living people and include them in reports only as needed and with the user’s permission. Process supplied family materials locally without asking again.
- Obtain explicit permission before uploading family photos for external enhancement, colorization or recognition.
- Check rights and source terms. The page author may not own copyright and online availability does not grant reproduction or publication rights, even in a family report.

## 6. When no photo is found

- A photograph may have disappeared or remain inaccessible. `not-found` means missing from the sources checked. Close this item after exhausting relevant sources and continue other branches.
- Log sources checked. Add missing family materials to the shared questions list without repeated requests or waiting to continue.
