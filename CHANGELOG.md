# Changelog

Notable changes to Archivum. Versions follow `project.version` in `pyproject.toml`.

This file starts at 2.3.0. For earlier history see the `Version-*` git tags and
the session notes in `codex.md` and `GEMINI.md`.

## 2.16.0a20 (2026-12-23)

### Fixed

- Status reports browser tabs requested, not opened: the server cannot tell
  whether a tab appeared.
- Help and the `watch_open_browser` description say that the setting has no
  effect when the server runs as a Windows service.

## 2.16.0a19 (2026-12-23)

### Added

- Watched folders. A PDF that arrives in a folder listed under `watch_dirs`
  in the global config is listed at the top of the Ingest page, with a red
  count beside **Ingest** in the top bar. **Review** opens the listed files in
  the usual workbench; nothing is imported until **GO: Archive Document**.
- **Dismiss** takes a file off the list for good. A file already in the
  library, or offered before, is not listed. The file in the watched folder is
  never moved or deleted.
- The watcher sends nothing: Crossref and arXiv are asked only after Review.
- `watch_open_browser: true` opens the Ingest page in a browser tab when a
  file is listed, at most one tab a minute.
- **Search Google Scholar** above the workbench's BibTeX editor opens a search
  for the entry's title in a new tab, for pasting Scholar's BibTeX.
- Status shows the watched folders and their counts.

## 2.16.0a18 (2026-11-18)

### Added

- Ingest checks the DOI of the entry being committed, for a document and for a
  reference with no document. OpenAlex is asked, then Crossref, then
  `doi.org`; only the DOI is sent, each request once with a 10 s timeout.
- A full match (title 0.9 or more alike, same first author, years within one)
  is imported with no extra step. Anything else writes nothing: the preview
  shows the entry beside the source's record, with **The DOI is right,
  import**. A changed DOI is checked afresh.
- The citation count comes with the OpenAlex answer and is stored for the new
  reference at once. The result banner reports the DOI and the count.
- A duplicate is still reported first, before anything is sent. An entry with
  no DOI is not checked. If the sources cannot be reached the import goes
  ahead and the banner says so.

## 2.16.0a17 (2026-11-17)

### Added

- **Tick all** and **Untick all** on every Audit review table with tick boxes.
  They act on the page shown, 50 rows at most.

### Changed

- **Audit** is in the top bar, after Edit and before More, for an admin. It is
  no longer in the More menu.

## 2.16.0a16 (2026-11-17)

### Changed

- **Shared** rows on the Audit page can be ticked: type a replacement DOI, or
  leave the box empty to clear it, then **Commit ticked**. Before, the list
  was information only.
- **Reject ticked** on a Shared row records that the shared DOI is right, two
  chapters of one book for instance, and takes the row off the list.
- The Shared list is ordered by the number of references on the DOI, largest
  first, with the references of one DOI together.

## 2.16.0a15 (2026-11-17)

### Fixed

- A citation count now belongs to the DOI it was fetched for. Clearing or
  replacing a reference's DOI drops its old count from queries, the Cited
  lists and the counts table until counts are fetched again. Before, a
  reference kept the count of a wrong DOI after the DOI was corrected.
- `cites_1y` and the Semantic Scholar count use only counts for that DOI.
- `cites.feather` gained `cites_doi`. Nothing is deleted from `counts.jsonl`.

## 2.16.0a14 (2026-11-17)

### Added

- **Cited** on the Query page, between Mine and Random: the 50 most cited
  references by OpenAlex count. Its dropdown offers the top 100 or 200, and
  everything over 1,000, 500, or 100 citations.

## 2.16.0a13 (2026-11-17)

### Added

- A second citation count from Semantic Scholar, optional: a tick box in the
  Fetch citation counts confirmation, or `--semantic-scholar` with
  `doi-audit-run --counts`. 500 DOIs a request; only DOIs are sent.
- The counts table shows it in its own column when any has been collected.
  `cites` in queries stays the OpenAlex count.
- `api.semanticscholar.org` joins the allowed hosts. Its key is read from
  `SEMANTIC_SCHOLAR_API_KEY`; without one the public allowance applies.

## 2.16.0a12 (2026-11-17)

### Added

- **Find published versions** on the Audit page, for arXiv preprints: a
  reference with an arXiv identifier and no journal. arXiv is asked for the
  DOI its authors gave, then Crossref for that DOI's record.
- **Published, same year**: **Fill in ticked** writes DOI, type, journal,
  volume, number and pages onto the preprint's reference as one unit, all or
  none. Tag, author and year are not touched; a book keeps its type.
- **Published, different year**: **Import as a new reference** adds a
  reference for the published version beside the preprint, opening the same
  document. The preprint's reference is not changed, so its tag still
  resolves. The entry is editable and can be previewed first.
- Weaker evidence is listed as possibly published and proposes nothing.
- `archivum doi-audit-run --published -x`, and a published-versions line in
  `doi-audit-status`.

## 2.16.0a11 (2026-11-17)

### Added

- **Find missing DOIs** on the Audit page. Each reference with no DOI is
  searched for at Crossref, then at OpenAlex only where Crossref has nothing
  close. A reference's title, first author's surname and year are sent.
- **Show DOI search results**: exact match, strong match, ambiguous, work
  without a DOI, not found, each with its candidates. A proposed DOI is
  committed by ticking it; an ambiguous row takes a DOI typed or picked with
  **Use this DOI**.
- A journal DOI is preferred to a preprint's, and an article to its reprint
  by year.
- **Accept ticked for counts**: an OpenAlex work that has no DOI can be
  accepted for a reference, and Fetch citation counts then collects its
  count. A reference with no DOI gets a count no other way.
- A reference is searched for once in 180 days (`doi_audit_search_days`).
- `archivum doi-audit-run --missing -x`, and a search line in
  `doi-audit-status`.

### Changed

- A DOI typed or pasted on the Audit page is stored bare: an address or a
  `doi:` prefix is removed at commit.

## 2.16.0a10 (2026-11-17)

### Added

- **Check DOIs** on the Audit page. OpenAlex is asked first, 100 DOIs a
  request; Crossref is asked only about the DOIs OpenAlex does not confirm,
  and `doi.org` only about those neither has. A check collects the citation
  counts as well.
- **Show DOI check results**: each DOI classed as verified, year differs,
  weak match, mismatch, unresolved, exists but not compared, or shared, with
  the library's title, author and year beside the source's and the title
  similarity.
- Unresolved, mismatch and weak-match rows take a replacement DOI typed by
  hand, or are cleared, through Commit ticked. Reject ticked marks a DOI as
  right as it stands. The other classes are information only.
- `archivum doi-audit-run --dois -x` runs the check from a terminal, and
  `doi-audit-status` reports the classes and how the title similarity is
  spread.
- The summary strip counts the DOIs checked.

### Changed

- The confirmation before a run gives the requests as a range when the number
  depends on what the first source answers.

## 2.16.0a9 (2026-11-17)

### Changed

- A Query result line shows the citation count, as `1,234 cites`, after the
  author and source and before the hash. Hover gives the date collected.
- The Audit page's changeset list has a **View** button, which lists a
  changeset's rows: tag, field, old value, new value and outcome.
- The citation counts table no longer wraps the date, and the growth column
  is gone; growth is for a separate report. `cites_1y` remains a query field.

## 2.16.0a8 (2026-11-17)

### Added

- Citation counts are fields in queries: `cites`, `cites_asof` and `cites_1y`.
  `q !wang where cites > 100` works on the Query page, the Network and Audit
  subset boxes, and in the shell; `order by -cites` puts the most cited first.
- A reference with no count matches no comparison on `cites`, without error.
- Counts fetched on the Audit page or in another terminal are picked up on
  the next search; nothing needs reloading.
- In terminal tables a count shows with commas, and `-` where there is none.

### Notes

- The counts are joined into the query database only. They are not written to
  `ref.feather` or `bibtex.bib`.

## 2.16.0a7 (2026-11-17)

### Changed

- When a citation-count run ends, the Audit page shows the counts table by
  itself. A review table that is open is left alone, so ticks are not lost.

## 2.16.0a6 (2026-11-17)

### Added

- **Fetch citation counts** on the Audit page. It asks OpenAlex about each
  reference with a DOI, up to 100 DOIs a request, and sends only DOIs. A
  confirmation shows the references, requests, duration and cost first, with
  the speedy or polite choice; nothing is sent until **Start run**.
- A run status line with a separate **Stop run** button, refreshed every 5
  seconds only while a run is active. It shows the OpenAlex credits left.
- **Show citation counts**: the subset's counts, most cited first, with the
  date collected and growth over a year once a count is a year old.
- `archivum doi-audit-run "<query>" --counts -x` runs the same from a
  terminal, and `archivum doi-audit-status` reports the last run.
- Every count is kept in `doi-audit/counts.jsonl`; the latest per reference
  is in `doi-audit/cites.feather`. The references themselves are not changed.
- A reference with a result under 30 days old (`doi_audit_refresh_days`) is
  skipped, so an interrupted run is resumed by starting it again.
- `scripts\Measure-ArchivumIdle.ps1`, the idle check. `psutil` is now a
  direct dependency.

## 2.16.0a5 (2026-11-17)

### Added

- `egress.py`, the one outbound point for public reference data. It allows
  only `api.openalex.org`, `api.crossref.org`, `doi.org` and
  `export.arxiv.org`, over https, and never follows a redirect.
- Two paces: speedy (3 at once per host, 2 searches or 5 single lookups a
  second) and polite (one at a time, 1 a second). arXiv is one request per
  3 seconds in both.
- For a run: retry with backoff on 429 and 5xx, a host stopped after five
  failures in a row, and OpenAlex stopped when under 2% of the day's budget
  is left.
- `contact_email` in the config, sent to Crossref and OpenAlex as the polite
  caller's address. The OpenAlex key is read from `OPENALEX_API_KEY`.

### Changed

- The Crossref lookups (`archivum crossref`, ingest enrichment) go through
  `egress`. Results are unchanged; the email is no longer hard-coded.

### Removed

- `alex.py`, which nothing imported and which needed a package that was never
  a dependency.

## 2.16.0a4 (2026-11-17)

### Added

- **More &rarr; Audit**, admin only. A query box as on Network selects a subset
  of references (empty is the whole library); a summary strip counts DOIs
  present, missing, malformed, needing attention and shared.
- **Normalize DOIs** lists each DOI stored with a `doi.org` address, a `doi:`
  prefix, URL-encoding or trailing punctuation beside its bare form. Nothing
  is ticked for you; **Commit ticked** writes only the ticked rows, and the
  proposed value can be edited first. Capitals are kept.
- **Reject ticked** records a proposal as rejected so it is not shown again.
- The page lists changesets with a **Revert** button for each.
- **Show DOIs needing attention** lists values that are not DOIs at all; these
  are fixed in Edit.
- No network calls yet: everything on the page is computed from the library.

## 2.16.0a3 (2026-11-17)

### Added

- `Library.apply_field_changes`, the commit path for the coming DOI audit. It
  writes only `doi`, `type`, `journal`, `volume`, `number` and `pages`, one
  cell at a time, and only where the cell still holds the reviewed value.
  A tag, author or year cannot be changed through it, nor the type of a book.
- Every commit leaves a changeset file in `<library>/doi-audit/changesets/`
  with the old value, new value and outcome of each row.
- `archivum doi-audit-revert <changeset> -x` puts a changeset's cells back,
  leaving any cell edited since. Without `-x` it shows what would change;
  with no changeset it lists them.

## 2.16.0a2 (2026-11-17)

### Changed

- `bibtex.bib` is written to a temporary file, checked, and then moved into
  place. A write that fails part-way leaves the existing file as it was;
  before, it could leave a truncated file.
- A save refuses to write `bibtex.bib` when the entry count differs from the
  reference count. The Feathers are already saved at that point.
- The file being replaced is copied to `backups/bibtex_<stamp>.bib`, last ten
  kept, like the Feathers. The single `bibtex.bak` is no longer written; an
  existing one is left where it is.
- If another program has `bibtex.bib` open, the save retries for a second and
  then fails with the old file intact and the new text in `bibtex.bib.tmp`.

## 2.16.0a1 (2026-11-08)

### Fixed

- Deleting a field's line in Edit and saving now deletes the field; before, the
  stored value came back. Merge treats a field deleted from its merged entry
  the same way, and so does `archivum edit`.
- Saving an edit no longer wipes `arc-source`, `merge_count` and
  `mendeley-tags`, which the box never shows.

### Changed

- A field the parser cannot read, such as `year = 2017` without braces, refuses
  the save and is named in the status line, instead of being silently dropped.
- A field outside `ref_columns`, such as `note`, is still not saved, but the
  status line now names it and stays up. Field names ignore case.
- Ingest's Replace document with update metadata still overlays: fields the new
  entry lacks keep their values.

## 2.15.1 (2026-11-01)

### Changed

- Query and author results link a tag only when the reference has a document,
  in List, Verbose and Table. A reference with no document shows its tag muted
  and unlinked, instead of a link to a 404 page.

## 2.15.0 (2026-10-25)

### Changed

- Ingest no longer refuses a duplicate. A match warns in the preview, red for
  the same file, amber for the same DOI or title, and **Import anyway as TAG**
  adds it as a separate reference with its own tag.
- The same file under different metadata and a title or DOI match with a
  document-less reference used to import silently; both now wait for Import
  anyway too.
- **GO: Archive Document** on an unconfirmed match stays on the document with
  its edited BibTeX, instead of marking it failed and moving on.
- A title or DOI match with a reference that has no document offers **Attach
  this file to TAG**, beside Replace document for one that has.
- Reference-only adds get the same amber warning and Import anyway.

## 2.14.0 (2026-10-24)

### Added

- Up/Down history in the Query, Ripgrep and Network search boxes, built from
  the searches you run: one entry per burst of typing, filed after 10 seconds
  without a new search, on clearing the box, or on Up.
- The history is kept per library in `search-history.csv` beside
  `read.feather`, shared by every browser and address. Bridge visitors
  neither add to it nor see it.

### Changed

- Browser autocomplete is off in the search and help boxes, so Chrome's
  small-font popup no longer takes over the arrow keys.
- The browser-stored history of earlier versions (saved only on Enter) is
  retired and removed.

## 2.13.3 (2026-10-24)

### Changed

- Reader windows are titled `TAG | title`; before, `TAG: title`.
- The app's theme color is the brand blue, in the manifest and on every page.
  It colors the title bar of the installed app; a normal browser tab ignores it.

## 2.13.2 (2026-10-24)

### Fixed

- The reader's Page Fit shows the whole page with no scrollbar; before, a
  hidden page border left 14 pixels of slack and the page jiggled.
- The mouse wheel turns pages at Page Fit, one notch one page, and scrolls
  within the page when zoomed in. Ctrl+wheel still zooms.

## 2.13.1 (2026-10-15)

### Fixed

- Saving in Edit no longer opens a "Reference Updated" panel whose Close did
  nothing. The editor reloads with the saved entry and a status line left of
  Cancel and Save Changes reports it, with View, closing itself after 20
  seconds.
- A refused save (tag already taken, BibTeX that does not parse) now says why
  in that status line and keeps the edit; before, nothing appeared at all.
- `Ctrl+S` saves in Edit, as Help already claimed; before, it opened the
  browser's Save Page dialog.
- A tag renamed in Edit is renamed in the sidebar too.

## 2.13.0 (2026-10-15)

### Added

- PDFs open in an **in-app reader**: the Mozilla PDF.js viewer in a tab titled
  with the tag, one page at a time at Page Fit, keyboard paging at once, the
  usual find, outline, thumbnails, print, and download. Other formats are
  served to the browser as before.
- `/file/<tag>` and `/file-hash/<h>` serve raw bytes with HTTP Range support;
  they do not count as reads. `/view` counts one read per opening.
- About lists the PDF.js version.

### Changed

- PDF.js 6.4.299 is vendored under `web/static/vendor/pdfjs/` (no CDN, no
  build step): 295 files, 7.9 MB, after dropping source maps, the sample PDF,
  and every locale but en-US and en-GB. To back this out: `git revert` this
  commit, then a patch bump.

## 2.12.0 (2026-10-15)

### Added

- Edit: **Delete** a reference, behind a confirm panel. Documents, doc rows,
  and read history stay; an audit copy goes to the library's `edit-audit/`.
- Edit: **Merge** a duplicate reference into the one being edited: editable
  merged entry, conflicts table, document plan, Swap roles. One save; the
  earlier date added survives; both originals go to `edit-audit/`.
- Both panels warn that the removed tag stops resolving in manuscripts.

### Changed

- `delete-tag` (CLI) also writes the audit copy, and an unknown tag is now an
  error instead of a warning followed by a save.

## 2.11.0 (2026-10-15)

### Added

- Edit: a **Documents** panel under the BibTeX. Per document: View, Make
  primary, Unlink (warns when that orphans the file). Link existing by hash
  prefix (6+ characters, exactly one match, with suggestions). Attach file
  opens Ingest for the reference and offers Make primary document of the tag;
  it works for references with no document too. Nothing is deleted.

### Fixed

- References with no document were missing from the Edit sidebar, tag
  suggestions, and CLI tag completion (the tag list came from the links).

## 2.10.0 (2026-10-15)

### Added

- Ingest: **Add reference only (no document)** in Zone B opens a workbench
  with no document. Preview and commit go through the real importer; any DOI
  or title duplicate blocks, with a link to the existing reference.

### Fixed

- The BibTeX importer accepted no file whose entries all lack a `file` field
  (also the CLI's `import-bibtex`); such entries now import as references with
  no document.

## 2.9.0 (2026-10-15)

### Added

- Query: **Read** is a split button. The main button blends count and recency
  (`read_rank` = log2 count + days / half-life; one doubling of reads is worth
  `read_half_life_days`, default 30, of recency); the dropdown adds Read by
  count and Read by recent.
- Query: **Mine** lists the owner's works newest first, by the
  `owner_author_pattern` regex on author (disabled while empty).
- Config: `read_half_life_days` and `owner_author_pattern`, both set in
  `global-config.yaml` (`"Mildenhall, Stephen"`).

## 2.8.0 (2026-10-15)

### Added

- Query and Authors list view: each line ends with the hash (or a muted
  `no doc` for a reference without a document), then the **date added** and
  the **read count** (`×N`, blank when never read). They are looked up by tag,
  so they show whatever the query selected.

## 2.7.0 (2026-10-15)

### Added

- References carry their own **date added** (`added` in `ref.feather`), set
  automatically on first save and kept through edits, renames, and re-imports.
  Shown read-only on Edit; never in BibTeX.
- `archivum backfill-added --undated YYYY-MM-DD [-x]` fills it once per
  library: the earliest file-created date across a reference's documents, else
  `--undated`. Dry run by default; never overwrites.
- `docs` query field: documents linked to a reference (0 = reference only).
  Recent's dropdown gains **Reference only**.

### Changed

- **Recent now means recently added references**, not recently acquired
  documents: replacing a reference's document no longer moves it up. Until a
  library is backfilled, Recent falls back to the document date as before.

## 2.6.0 (2026-10-15)

### Added

- **About** page (`/about`, last item under More, open to all): versions of
  Archivum (with the git commit and a dirty marker when run from a checkout),
  Python, the main Python packages, the front-end libraries, and the external
  tools (rg, pandoc, quarto, tectonic, pdftotext, ddjvu). Tools are probed
  once per server process.
- `archivum --version` on the CLI.

### Changed

- **Menu**: Query, Ingest, Ripgrep, Edit at top level. Reports, Authors,
  Network, Qmd, and Help moved under **More**, above Cloud, Insights, Status,
  Health, and About. More is highlighted while on one of its pages.
- Bootstrap, Bootstrap Icons, and HTMX versions are defined once in the app;
  the page's CDN links and About both read them.

## 2.5.4 (2026-10-15)

### Fixed

- Edit: Up/Down inside the BibTeX box move the caret instead of loading the
  adjacent tag and silently discarding the edit. Outside text fields they still
  walk the tag list.
- Edit: loading another tag after typing in the BibTeX box asks before
  discarding the unsaved change.
- Authors: the same guard, so arrows in any other text field stay in it; the
  author filter still navigates the list.

## 2.5.3 (2026-10-15)

### Fixed

- BibTeX+ exports (Query, Ripgrep, Network) write `file` paths into the real
  document store, `D:/archivum/ShardedDocLibrary/...`, instead of the app-home
  symlink under the user profile. The store root is resolved once per library.

## 2.5.2 (2026-10-15)

### Fixed

- Nothing writes into the checkout any more. CSV and BibTeX exports are built in
  memory and sent as attachments; ingest staging moved to `~/.archivum/staging`;
  QMD citation extraction uses a system temp directory.
- The pytest cache is the default `.pytest_cache/`, no longer under `temp/`.

### Changed

- `temp` in the checkout is the user's scratch link, gitignored. The files once
  committed under `temp/` left the index in the previous commit; history is not
  rewritten.

## 2.5.1 (2026-08-29)

### Fixed

- Importing a document staged on a ReFS volume (a Windows Dev Drive such as
  `V:`) crashed the save with `int too big to convert`: ReFS file IDs exceed
  the int64 `node` column. Unrepresentable inodes are now recorded as 0. The
  save routine's pre-write backups made the failure recoverable.

## 2.5.0 (2026-08-29)

### Changed

- **App home is `~/.archivum`**, overridable with `$ARCHIVUM_HOME`, replacing
  `%LOCALAPPDATA%\archivum`. The home is a set of symlinks into the settings and
  data trees, built once by `scripts/New-ArchivumHome.ps1` (dry run by default).
- **No auto-creation.** A missing `global-config.yaml`, or a `doc_store_lib` /
  `full_text_lib` that is missing or empty, raises with a pointer to the script
  instead of silently starting an empty library beside the real one.
- **Sharding, ingest staging, and import audit copy files** instead of
  hardlinking them. The store and the sources now sit on different volumes,
  where hardlinks cannot go.

### Fixed

- `config.bak` and `bibtex.bak` are real backups. They were hardlinks to the
  file being rewritten, so they never held the previous version.

## 2.4.0 (2026-08-07)

### Added

- **`/text/<tag>`** serves the extracted text of the tag's primary document,
  resolved through `Library.textpath` (the `full_text_lib` tree mirrors the
  document store's shard layout, with the extractor suffix). Served as
  `text/plain; charset=utf-8` so it renders inline rather than downloading, with
  an `inline; filename=<tag>.txt` disposition. 404 when the tag is unknown, has
  no document, or has no extracted text. Like `/view/<tag>`, it records a read.

## 2.3.0 (2026-08-06)

Query-line document hashes, batch ingest, duplicate replacement, and an end to
the audit-file litter.

### Data Model

- **`ref-doc.feather` gains a `priority` column.** `0` is the tag's primary
  document, `1`, `2`, ... are ordered alternates. Promote a document by zeroing
  its priority and demoting the incumbent.

  This is deliberately not `version`. `version` identifies *which sharded copy*
  of a content hash a row points at — one physical file linked from several
  references is sharded under several canonical names — and `ref-doc` joins
  `doc` on `(hash, version)`. Reusing it for ordering would repoint rows at the
  wrong file.

  No migration step is needed. `Library.ref_doc_df` backfills a missing column
  from current row order via `utilities.assign_ref_doc_priority`, which is what
  the old `.iloc[0]` callers already resolved to. Row identity is still
  `(tag, hash, version)`.

### Added

- **Query page**: each dense-list entry ends with the first 8 characters of the
  document hash, in small upper-case monospace, after the journal. It is the
  hash of the reference's primary document, so it matches what `View` opens and
  lines up with ripgrep results and document-store filenames. Omitted when a
  query's explicit `select` clause drops the `hash` column.
- **Batch ingest**: select or drop several files at once, or point the path box
  at a folder to queue every document in it (that folder only, not
  subdirectories). Documents are handled one at a time in the existing
  workbench, with `Importing M of N` and a progress bar. Remaining documents are
  analysed on a background thread while you work on the current one.
  `Skip` abandons one document, `Cancel batch` abandons the queue; both discard
  only staged copies and never touch the originals.
- **Ingest stays on the page**: outcomes accumulate as colored banners below the
  workbench instead of replacing it, and a summary appears when the queue
  drains. A single document is a batch of N=1, so the one-file flow behaves the
  same way.
- **Duplicate replacement**: when a staged file is new but its DOI or title
  matches a reference that already has a document (analysis action
  `Merge/Warn`), the preview now names that reference with a link and offers
  **Replace document on \<tag\>**, with an optional *also update the reference
  metadata from this BibTeX* checkbox. Previously this was a hard block with no
  way forward.
- Wider ingest format support: PDF, DjVu, EPUB, MOBI, CHM, XPS, FB2. Only PDFs
  preview inline and get text extraction; for the others metadata discovery
  usually finds nothing and you paste the BibTeX, which now degrades gracefully
  instead of failing the queue.
- `Library.replace_document`, `unlink_document`, `promote_document`,
  `register_document`, `primary_doc`, and `import_conflict`.
- CLI: `archivum clean-audit [--days N] -x` prunes accumulated audit and staging
  scratch from `debug_dir/imports`, `<library>/import-audit`, and
  `<library>/staging`. Dry run by default.
- CLI: `archivum unlink-tag-hash TAG HASH [-v N] -x` removes a ref-doc link
  without touching the document, and `archivum link-tag-hash --primary` makes a
  document the one a tag opens — promoting an existing link rather than skipping
  it. Together these undo a web replacement.

### Changed

- **`Library.database` joins only priority-0 ref-doc rows**, so a reference
  appears once and the hash shown in search results is the file `View` opens.
  Three tags previously listed twice. One document hash leaves the searchable
  universe as a result (an alternate copy on `Svindland2010a`); it remains
  reachable through `ref_doc_df` and `primary_doc`.
- **One primary-document resolver.** `Library.primary_doc(tag)` replaces the
  four call sites that disagreed: the view routes took the first ref-doc row
  while the query and cache paths took the highest version, which gave different
  answers for any tag with more than one document. Hash-to-metadata lookups now
  prefer the tag a document is primary for.
- `/view/<tag>` and `/view-hash/<h>` send a mimetype guessed from the suffix
  instead of always claiming `application/pdf`.
- `Library.get_tag_info` lists documents primary-first and labels the primary.
- The enhancement pipeline's "Best File" sort ranking is now applied as
  `priority` instead of being computed and discarded.
- Ingest form state moved from a raw `temp_path` to a validated
  `batch_id` + `idx` pair.
- The web ingest preview reports a failed import analysis as an instruction to
  paste a complete BibTeX entry, rather than surfacing a raw pandas error.

### Fixed

- **Web ingest no longer writes audit files.** A commit used to scatter seven
  files into `debug_dir/imports/<timestamp>/`, hard link copies of them into
  `<library>/import-audit/<timestamp>/`, and leave a review `.bib` in
  `<library>/staging/` on every preview *and* every commit — none of it ever
  cleaned. Bulk CLI `import-bibtex` still audits, because `Library.history()`
  reads that trail; staged single-document imports do not. Use `clean-audit` to
  prune the backlog.
- `Bib2df_Incremental._audit_dir_path` no longer creates a directory and hard
  links the input BibTeX as a side effect of being read, and `update_library`
  no longer touches it when `write_audit` is false.
- `debug_dir` is created on demand by its writers instead of on every `Library`
  construction.
- **Staged imports no longer rescan the whole staging directory.**
  `Bib2df_Incremental` receives `doc_dir=<staged>.parent` and scans and hashes
  everything it finds there; that was the shared `temp/staging` with dozens of
  stale files, on every preview and every commit. Each document is now staged in
  its own directory.
- `/view-temp` resolves through the batch manifest rather than a caller-supplied
  filename, closing a path-traversal hole, and is admin-gated.
- Review BibTeX filenames no longer collide between concurrent imports.
- Manifest updates are serialised, so the prefetch thread cannot clobber a
  status the user has just set, and prefetch no longer repeats the metadata
  lookup the request thread is already doing for the first document.

### Known Issues

- `tests/web/test_browser_smoke.py::test_network_browser_data_reaches_graph_smoke`
  (6 parametrizations) waits on `window.currentData`, but
  `templates/network.html` declares `let currentData`, which never becomes a
  `window` property. The tests cannot pass as written. Pre-existing; previously
  masked because they errored during Playwright setup.
- `Library.validate(task="missing")` and `document.elaborate_duplicates`
  reference a `ref_doc_df.path` column that does not exist and raise
  `AttributeError` when reached. Pre-existing.
