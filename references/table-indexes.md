# Local record tables

For a user-supplied CSV/XLSX index or one permitted for local processing, find rows and group related entries by specified fields. Keep the original intact. Store data and results outside the skill repository and observe source restrictions and case privacy rules.

```bash
python scripts/table_index.py <case>/sources/index.csv --name-column 'Фамилия' \
  --variant 'Петров' --variant 'Петрова' \
  --group-by 'Отец' --group-by 'Мать' --out <case>/sources/table-search.json
```

CSV must use UTF-8, commas and unique, nonempty first-row headers. XLSX needs optional `openpyxl` with `defusedxml` enabled. If unavailable, use other tools or CSV. With multiple sheets specify e.g. `--sheet 'Рождения'`. Search columns and variants are repeatable. Default matching compares the entire field after NFKC, case and whitespace normalization. Use `--contains` for substrings. Normalized matches are leads and may differ in original spelling. Supply transliterations and inflections explicitly.

XLSX formulas, even in headers, are rejected rather than evaluated or replaced with stale cached values. Prepare a separate values-only copy with available tools, preserving the original. CSV values, including leading `=`, are read as text. XLSX external links and macros are neither retained nor run. Cells become strings. Excel formatting such as numeric leading zeros is lost and dates and numbers may differ from their displayed form. Check the original cell if material. Headers are trimmed. Row values retain their pre-search spelling. Prepare a copy for other formats, delimiters or header arrangements.

The helper processes the whole file in memory. Limits are 32 MiB input, 128 MiB of decompressed XLSX parts, 1,024 archive parts, 100,000 rows including header, 256 columns and one million cells including padding short rows to header width. Duplicate ZIP parts, encryption and exceeded budgets are rejected before output. A protected parser reads XML. The reader measures actual rows and enforces limits independently of reported sheet dimensions. It rejects duplicate, out-of-order and row-inconsistent XLSX cell addresses so the streaming parser cannot silently skip them. Analyze larger indexes with other tools or prepare a relevant subset, documenting its bounds and link to the original.

Before normalization and dictionary construction, a logical text budget of 16 Mi characters counts each repeated value and each field name in every row, including excluded rows. This bounds expansion of shared XLSX strings and long headers. RAM usage and JSON size can differ because normalization and escaping expand representations.

`--out` creates a new file outside the skill directory with private permissions. It refuses to overwrite a file or symlink, including the source. It prepares the full JSON before publishing the file and removes its temporary file. Otherwise output goes to the console. Shell redirection into the source would truncate it before the program runs.

JSON includes the SHA-256 of bytes read, sheet name, CSV row number (physical start, including multiline records) or XLSX row number, string field values, search parameters and matched variants. The file is read once with no persistent cache or network requests. Groups require agreement on **all** selected nonempty fields and include rows outside the search hits. Matching rows with missing grouping fields are listed separately. Without `--group-by`, every hit is separate. Groups ignore time and place unless considered explicitly. Identical names may combine families and variant names may split one. Check relevant dates and places manually.

Locate the underlying document from the row, verify reading and context, and register verified artifacts and actual coverage in the usual case registers. Field agreement alone establishes neither identity, kinship nor independent corroboration. A table miss does not exclude a record in the book. JSON can expose personal data in every field of a matching row. Remove unnecessary details before sharing. Empty results cover only the specified file, sheet, fields and variants.
