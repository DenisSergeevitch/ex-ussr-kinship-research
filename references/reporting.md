# Delivering HTML reports, kinship charts and optional PDF exports

Open when creating or updating `<case>/report.html`, generating SVG charts with `scripts/kinship_charts.py`, or exporting `<case>/report.pdf` on explicit request. Skip for plain-text or Markdown replies.

## Standalone HTML report (default deliverable)

Deliver a standalone, readable HTML report, e.g. `<case>/report.html`. Use `assets/report.template.html` by default. It opens with an interactive family explorer above the complete written report. Fill the HTML as described in the template comments. Keep the final script and its content policy unchanged and the report usable without JavaScript. For a reader's connected-family-only tree follow `references/evidence-protocol.md` (`## Connected tree for the reader`). Fill the document language, text direction and all visible and accessible text in the output language, including navigation, legends, alternative text and chart descriptions. Preserve names in their original scripts and choose suitable system fonts. Other available tools may generate the HTML. Text or Markdown suffices for a short answer. Honor an explicitly requested format.

- Lead with the requested line. For example, show an unproven parent beside the missing connecting act and describe a larger namesake family separately, outside confirmed counts. Give each displayed person a card. Link each relative to a specific evidence row, qualify uncertain links and keep unconnected candidates separate. Use the card and event attributes for the explorer. Branch colors are for navigation only.
- If the requested scope includes independent trees, use a separate subject card for each as shown in the template instructions. Follow the [connected-tree rules](evidence-protocol.md#connected-tree-for-the-reader) for inclusion. A settlement on a second line can distinguish namesakes. The family, generation and map views support wheel zoom and the zoom buttons. The timeline scrolls normally.
- Add exact years and verified historical locality coordinates only when supported and safe. Omit unknown attributes. The timeline and offline map appear when data permits. Keep uncertain dates and locations in the prose. Remove sensitive information from attributes as well as visible text in sharing copies.
- Translate the viewer labels in the figure’s `data-*` attributes. Escape all case text and attribute values. Do not insert source material into scripts or load remote resources.
- Retain archival references and links. Include photos, military service, repression and other topics as the case warrants; missing photos or an incomplete answer need not delay the report.
- Retain original images. Crop or downsize working copies only when useful, preserving legibility.
- A detailed family report may separate the narrative from the work plan. Select a timeline, tree locating the reader, map, record images, glossary or ready-to-send letters according to the task and evidence.

Check HTML readability, links and images and give the user a link to the file. HTML delivery requires no PDF, Chromium or page-by-page proof. If HTML generation is unavailable, deliver useful results in an available format, explain the limitation and continue research.

## Optional SVG kinship charts (`scripts/kinship_charts.py`)

For a conventional chart, optionally use `scripts/kinship_charts.py --case-dir <case> --root <person_id>`. It writes local landscape/portrait ancestor charts, fans, hourglasses and descendant lists in SVG. Pass `--lang en` or `--lang ru` for those languages; the default is `ru`. For chart selection, generations, focus, links and output folder see the README or `--help`. For any other output language, localize the generated SVG titles, labels and evidence notes before delivery.

- Parent branches are neutral. Do not infer sex, father/mother roles or biology from names or assign Ahnentafel numbers.
- Show relationship types and statuses from the register, including limits and omissions.
- Save SVGs outside the skill folder.
- Names remain visible and dates are hidden for living people and people of unknown living status. These private working files supplement the HTML evidence. Apply normal privacy rules (`references/privacy-and-safety.md`) before sharing.

## Optional PDF export (only on explicit request)

Generate PDF **only when explicitly requested**. A request to share with family does not imply PDF. Do not initiate conversion or present it as mandatory.

**Windows.** [Chromium reports](https://issues.chromium.org/issues/562403601) describe failed Windows logons when some builds start with a fresh profile. Repeated launches can [lock the account](https://issues.chromium.org/issues/541310282). This exporter uses a temporary profile. If a browser launch coincides with a failed logon, avoid retrying that browser. Keep the HTML and use another available local renderer for a requested PDF. To check the HTML without launching a browser, run `python3 scripts/build_pdf.py --html /path/to/report.html --check-only` from the skill directory. This check creates no PDF.

For an explicitly requested PDF, reuse the finished HTML. The exporter strips the exact bundled viewer before static checks. For an older or edited viewer, remove the viewer script from a separate print copy, preserving the report and relative image paths. Keep the original HTML intact.

```bash
python3 "/path/to/installed-skill/scripts/build_pdf.py" --html "/path/to/case/report.html" --out "/path/to/case/report.pdf"
```

Check PDF legibility and pagination. If the exporter is unavailable, try another available tool or deliver the HTML and state that PDF is pending while research continues.
