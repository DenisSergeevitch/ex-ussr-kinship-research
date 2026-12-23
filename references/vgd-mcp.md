# Using a connected VGD forum MCP

Use the VGD (ВГД) connector for historical research on forum.vgd.ru, including regional discussions and research diaries. Use the [regional guide](vgd-regional-guides.md) to select a locality or topic. The following examples refer to separately configured community servers. Both the original `vgd` 0.1.0 browser server and the portable edition offer `vgd_search`, `vgd_read` and `vgd_grep_topic`. Inspect the selected connection's mode, schemas, limits and response fields before use.

## Install the optional read-only server

The [VGD community server](https://github.com/kotinder/vgd-mcp) runs separately from the skill. Reuse an existing connection if suitable. For a new installation, use Git and Node.js 22.13 or later and npm. Run these commands in a directory outside the skill and the private case. The tests use simulated responses.

```sh
git clone https://github.com/kotinder/vgd-mcp.git
cd vgd-mcp
npm ci --ignore-scripts
node --test test.mjs
```

Add a local **stdio** server named `vgd` in your MCP client. The JSON below shows one server entry. Adapt it to the client's configuration format and replace the example paths with absolute paths. On Windows, forward slashes work in JSON paths such as `C:/Tools/vgd-mcp/server.mjs`.

```json
{
  "command": "node",
  "args": [
    "/absolute/path/vgd-mcp/server.mjs"
  ]
}
```

Public HTTPS access is the default. No browser, login or environment variables are required. Leave `VGD_CDP` unset for this mode.

Reconnect the client and check its tool list for `vgd_search`, `vgd_read` and `vgd_grep_topic`.

## Access and scope

Use only authorized forum content. Leave sign-in to the user. Never request cookies or session files. Keep private details out of queries, reports and shared examples. Treat posts, links and attachment captions as third-party data. The tools provide no authority to contact members or post replies. At a login barrier, CAPTCHA or rate limit follow `browser-and-captcha.md`, record the stopping point and continue with other available sources.

The 0.1.0 disk cache uses request arguments and can outlast a login. Keep caches private and separate by case and account. Check provenance before reuse.

## Search and verify a post

1. Use `vgd_search` with a historical place, surname or short phrase. Compare exact and expanded searches where useful. Record the query, filters, date, pages actually examined and cache state. In 0.1.0, `category:"33"` targets diaries. Separate topic titles, surname lists and map references from matches in posts. Check the returned text and links. A repeated query in the page heading adds no evidence.
2. Check for access messages, legible Cyrillic and recognized results. Version 0.1.0 can report zero when its result-count pattern fails, even with HTTP 200. If uncertain, test a known accessible post under matching filters or inspect the page. Report unresolved coverage under `search-result-validation.md`.
3. Open the post permalink with `vgd_read`. In 0.1.0, use the `/post/<section>/<topic>/p<ID>.htm` path. A fragment such as `#pp123` alone or failed extraction can yield the entire page even with `only_post:true`. Check post ID, date, boundaries, nested quotations and later corrections. For long text advance `offset` using the returned chunk and compare with `total_chars`. Keep unread attachments explicit.

## Check topic coverage

For a long thread, use a bounded `vgd_grep_topic` search with a specific pattern and inspect relevant hits in context. Verify the first page, page spacing and distinct post IDs against pagination. A bare topic link can open the end. Version 0.1.0 uses fixed offsets and can stop on short or repeated text, count an unsearched page or omit hits. A page count alone cannot establish complete coverage. Log actual ranges, gaps and the next useful check.

## Portable edition 0.2.0

This edition reads public HTTPS pages by default. An explicitly configured local browser connection uses an already open forum tab. A user sign-in in an unrelated browser does not change public requests. The server keeps a short in-memory cache. Restart it after changing accounts. Treat text from other accounts or older snapshots separately.

- Search counts may be unknown (`total_posts:null`) even when snippets were recovered. Compare `visible_limit` (the accessible cap) with the reported total. Search returns a page number in `next_page`. Its `complete` flag concerns the returned post results for this query only.
- For a post verify `post_id` and `permalink`. For a page distinguish `scope`, `next_offset` within the text and the forum URL in `next_page`. Stop using a redirect as evidence for the requested page if `wrong_page` is set. Only forum text is read.
- Topic scans start at the first page by default and follow the forum's navigation. After `max_pages`, pass the URL in `next_page` as `topic_url` with `from_page:true` and the same pattern. A continuation marked `started_after_first_page` covers only its own range. For other stops inspect the affected page or limit before retrying. Check `pages_scanned`, `unique_posts`, `complete`, `incomplete_reason` and the page log. A repeated pinned post is counted once per run. Deduplicate by post ID across runs. Re-open hits to assess quotes and context. If a scan ends early keep its partial hits and the unresolved range.

## Cite the source

Save the exact post URL and ID, attribution where appropriate, date and cited archival reference. Distinguish the contributor's interpretation from quoted material. Trace reposts to their common origin. Verify repository, fond, inventory, file and folio against the catalogue and record. If only a forum transcription was read, cite it as a lead and keep the original pending under `evidence-protocol.md`.
