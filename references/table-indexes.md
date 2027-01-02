# Local record tables

For a user-supplied CSV/XLSX/JSON index or one permitted for local processing, find rows and group related entries by specified fields. Keep the original intact. Store data and results outside the skill repository and observe source restrictions and case privacy rules.

```bash
python3 "/path/to/installed-skill/scripts/table_index.py" "/path/to/case/sources/index.csv" --name-column 'Фамилия' \
  --variant 'Петров' --variant 'Петрова' \
  --group-by 'Отец' --group-by 'Мать' --out <case>/sources/table-search.json
```

CSV must use UTF-8, commas and unique, nonempty first-row headers. XLSX needs optional `openpyxl` with `defusedxml` enabled. If unavailable, use other tools or CSV. With multiple sheets specify e.g. `--sheet 'Рождения'`. Search columns and variants are repeatable. Search and grouping normalize NFKC, case and whitespace and treat `ё` as `е`. The default search compares the entire field. Grouped results can include rows sharing the key even when their own search fields did not match. Use `--contains` for substrings. Normalized matches are leads and may differ in original spelling. Supply transliterations and inflections explicitly.

For a UTF-8 JSON array of flat record objects, omit `--records-key`. If the array is stored under a top-level object key, specify that exact key after checking the file's structure, for example:

```bash
python3 "/path/to/installed-skill/scripts/table_index.py" "/path/to/case/sources/index.json" --records-key records \
  --name-column name --name-column father --name-column mother \
  --variant 'Петров' --contains --out <case>/sources/parent-search.json
```

Field names in this example are illustrative, not inferred roles. Check the index's schema and coverage first. Search explicit fields that may contain the target, including fields for people named in another person's act. `matched_columns` reports which fields matched; preserve their source labels and inspect the row before interpreting relationships. Null and absent fields become empty strings; `empty_search_fields` counts them across examined JSON records. A blank parent field does not mean the person had no parent. JSON values in record objects must be scalar; nested record objects, arrays, duplicate keys and non-finite numbers are rejected rather than silently skipped. For other JSON shapes or JSONL use suitable existing tools or a separately documented conversion, preserving the original and row mapping. A single named array does not establish a file's full or historical coverage.

XLSX formulas, even in headers, are rejected rather than evaluated or replaced with stale cached values. Prepare a separate values-only copy with available tools, preserving the original. CSV values, including leading `=`, are read as text. XLSX external links and macros are neither retained nor run. Cells become strings. Excel formatting such as numeric leading zeros is lost and dates and numbers may differ from their displayed form. Check the original cell if material. Headers are trimmed. Row values retain their pre-search spelling. Prepare a copy for other formats, delimiters or header arrangements.

If a hit is missing from the spreadsheet view, check the selected sheet and physical row number. XLSX searches include rows marked hidden in the saved file. `hidden_rows_examined` counts those among all nonempty data rows examined, including nonmatches. Each returned XLSX row has a `row_hidden` flag, including unmatched rows grouped with a match. This flag reports the saved row attribute only. It cannot tell why a row was hidden or reproduce a user's current filter. Check `source.sheet_state` separately for a hidden sheet. Inspect a copy before sharing an extract, since hidden rows can contain private information.

For XLSX dates, `source.date_system` identifies the workbook's Excel serial date system (`1900` or `1904`). If checking a numeric date against the worksheet XML, use this setting and the cell's number format. Leave already decoded dates unchanged. The setting does not identify the historical calendar used in the register.

The helper processes the whole file in memory. CSV/XLSX limits are 32 MiB input, 128 MiB of decompressed XLSX parts, 1,024 archive parts, 100,000 rows including header, 256 columns and one million cells including padding short rows to header width. JSON uses the same input, column and padded-cell limits, with up to 100,000 record objects. Each record counts toward coverage, including objects with empty search fields. Duplicate ZIP parts, encryption and exceeded budgets are rejected before output. A protected parser reads XML. The reader measures actual rows and enforces limits independently of reported sheet dimensions. It rejects duplicate, out-of-order and row-inconsistent XLSX cell addresses so the streaming parser cannot silently skip them. Analyze larger indexes with other tools or prepare a relevant subset, documenting its bounds and link to the original.

Before normalization, the 16 Mi-character text budget counts values and each field name in every row, including excluded rows and fields absent from JSON records. This bounds expansion of shared XLSX strings and long headers. RAM usage and JSON size can differ because normalization and escaping expand representations.

`--out` creates a new file outside the skill directory with private permissions. It refuses to overwrite a file or symlink, including the source. It prepares the full JSON before publishing the file and removes its temporary file. Otherwise output goes to the console. Shell redirection into the source would truncate it before the program runs.

The output includes the SHA-256 of bytes read, sheet name, CSV row number (physical start, including multiline records) or XLSX row number, string field values, search parameters, matched variants and columns. For JSON it also gives the selected top-level key, one-based `row` and zero-based `record_index` within that array. The file is read once with no persistent cache or network requests. Groups require agreement on **all** selected nonempty fields and include rows outside the search hits. Matching rows with missing grouping fields are listed separately. Without `--group-by`, every hit is separate. Groups ignore time and place unless considered explicitly. Identical names may combine families and variant names may split one. Check relevant dates and places manually.

Locate the underlying document from the row, verify reading and context, and register verified artifacts and actual coverage in the usual case registers. Field agreement alone establishes neither identity, kinship nor independent corroboration. A table miss does not exclude a record in the book. JSON can expose personal data in every field of a matching row. Remove unnecessary details before sharing. Empty results cover only the specified file, sheet, fields and variants.

## One row per participant

When an index gives each participant a row, check how the register numbers acts before grouping relatives or witnesses. Within a book, the same number may recur across years or parallel series. For example, in a birth index with separate male and female sequences, two children can share number 12 and the same date. Grouping by number and date alone can attach the other child's sponsors.

Use the available book, section, numbering series, number (including any suffix) and consistently labeled date as candidate fields. For a table with those columns, try `--group-by Book --group-by Section --group-by Series --group-by Number --group-by Date`. Inspect repeated keys against roles, participants and the image. Keep conflicting dates as written.

Check `ungrouped_matches` and the source rows when a field is missing. If both child and sponsor lack a date, a search for the child alone can return that child ungrouped and omit the sponsor. Reopen the relevant rows before reporting a missing participant. Report participant rows, tentative groups and verified acts separately.
