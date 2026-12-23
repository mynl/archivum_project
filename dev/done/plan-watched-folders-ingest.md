# Plan: watched folders that feed the Ingest page

Approved by Steve on 2026-12-23 and executed the same day; execution notes are at the foot.

## Goal

Name a set of folders in the configuration. When a new PDF appears in one, archivum queues it and opens the Ingest workbench on it, with the discovered BibTeX ready to review. Nothing enters the library until the usual **Import** click. Optional: a Google Scholar search for the document.

## Feasibility: yes, and most of it exists

- `watchdog` is already a dependency (`library.py` uses it for the Feather files).
- The Ingest page already takes a file path or a folder, copies into `~\.archivum\staging\<batch>`, discovers BibTeX (`routes/ingest.py::_prepare`), and holds everything behind preview, the DOI check and commit. The source file is never touched.
- New work is small: a watcher, a pending list, a banner on the Ingest page, and `create_batch` accepting a list of paths. Estimate 300 to 400 lines with tests. No change to the importer.

## Three points where I push back

- **Privacy: no network without a click.** A Downloads folder also receives bank statements and tax forms. Discovery sends the extracted title or DOI to Crossref and arXiv. So the watcher does local work only (settle, hash, compare with the library); discovery runs when you open the item, as it does today. Decided: a dedicated drop folder, not Downloads; the local-only rule stays anyway, since any folder can receive a private file.
- **"Pops" has one honest mechanism:** the server calls `webbrowser.open` on `/ingest?watched=1`. It opens a tab on the machine the server runs on, so it is useful only when that machine is DOOB. Without it, the Ingest page and a navbar count show the pending files on the next page load. No browser polling either way.
- **Google Scholar BibTeX cannot be fetched by archivum.** Scholar has no API, blocks automated clients with a CAPTCHA, and is not on the egress allow-list. Feasible: a **Search Google Scholar** link in the workbench that opens the title search in a new tab; you click Cite, BibTeX, and paste into the box, then Refresh preview. Whether Scholar's BibTeX beats the Crossref candidates already shown is doubtful: it abbreviates venues and omits the DOI.

## Design

- [configuration] `watch_dirs` (list of folders, default empty, so the feature is off) and `watch_open_browser` (default false) in the global config, validated in `config.py`. Non-recursive, PDF only at first.
- [watcher] New module `src/archivum/watch.py`. One `Observer`, started by `create_app()` only when `watch_dirs` is non-empty. It reacts to created and moved-to events ending in `.pdf` (browsers write `.crdownload` then rename). Events only enqueue a path; one worker thread processes the queue.
- [pending list] `~\.archivum\watch\pending.json` plus a `seen` ledger keyed by hash, so a file imported, dismissed, or already in the library is never offered again. Files present when a folder is first watched are baselined as seen: no flood from an old Downloads folder.
- [ingest page] A banner: "3 new files in watched folders", listing names, with **Review** (creates one ordinary batch from those paths) and **Dismiss** per file. From there the flow is today's workbench, unchanged.
- [scholar link] One link in `_ingest_workbench.html`, built from the title in the BibTeX box. Sent by your browser on your click, never by the server.
- [after import] The source file stays where it is. Archivum never deletes or moves it.

## Background-cost line (dev-tree rule)

- Trigger: a `.pdf` created in or renamed into a watched folder. Nothing on a timer.
- Rate: single-flight worker, at most one file per 2 seconds, a queue cap of 50 (beyond it, logged and shown on Status), one browser tab per 60 seconds.
- Cost of one run: one stat-until-stable wait, one hash of the file; grows with file size only. To be measured.
- Writes: `~\.archivum\watch\` only. Startup refuses a watched folder that contains the app home, the staging tree or the store, so no write can reach the trigger.
- Idle: zero runs with no new file. Checked with `scripts\Measure-ArchivumIdle.ps1` against a synthetic drop folder.

## Steps

- [watch engine] `watch.py`, the ledger, baseline, guards, and unit tests on `tmp_path` folders (no library needed).
- [ingest wiring] `create_batch(paths=[...])`, the banner, Review and Dismiss routes, navbar count, Status counters.
- [browser open] `watch_open_browser`, rate-bounded.
- [scholar link] The workbench link.
- [documents] `help.html`, CHANGELOG and version bump, usage page `D:\Projects\Using\archivum\watched-folders.qmd`, idle check.

## Acceptance

- Drop a PDF in a watched folder: within about 5 seconds it is listed on Ingest (and a tab opens if enabled); Review shows the workbench with BibTeX; the library is unchanged until Import.
- A PDF already in the library, a dismissed PDF, and a partial download are each not offered.
- The idle script shows no CPU and no child processes after a minute alone.

## Decisions (Steve, 2026-12-23)

- Watched folder: `E:\toon` only, currently empty, so the baseline is empty. Downloads is not watched. The path is set in `~\.archivum\global-config.yaml`, never in code. `E:` is outside the usual working drives; it is used here on Steve's instruction, and archivum only reads from it.
- The server is always on DOOB, so `watch_open_browser: true` is set in the config and the tab opens locally. The code default stays false.
- PDF only. DjVu files carry no extractable metadata, so they stay a manual Ingest.
- Google Scholar: the manual link, on the Ingest page workbench.
- One library: watched files go to the library the server has open.

## Known behavior to accept or change

- The server cannot tell whether an Ingest tab is already open, so with `watch_open_browser` on, each arrival (at most one per 60 seconds) opens a new tab. An Ingest tab already open shows the banner on its next load. Avoiding the extra tab needs the page to poll, which this plan leaves out.
- If `E:\toon` is missing at startup (drive not mounted), the watcher logs it, shows it on Status, and does not start; the server runs normally.

## Execution notes (2.16.0a19, 2026-12-23)

- The watch is started by `archivum serve`, not by `create_app()` as [watcher] above has it. The tests build an app per test, and an app that started a watch would observe the real folder from the test suite.
- State is one file, `~\.archivum\watch\state.json`: the pending list, the folders with the time each was first watched, and the ledger. The ledger is keyed twice. By path, size and modification time, so a file already decided costs one `stat` at startup and no hash; and by hash, so a dismissed or reviewed file is recognized under a new name.
- Review settles every listed file as `reviewed` once it is staged. A file then skipped or cancelled in the workbench is not listed again; it can still be ingested by pasting its path. Keeping it listed until imported would need the batch to report back to the watch, which was not worth the coupling.
- A file that does not stop growing within 120 seconds, or that arrives at a full queue, is not recorded anywhere, so the scan at the next start offers it.
- The hasher caches by path in memory. The watch clears the entry before hashing, because a watched path can be reused for a different file.
- The full-text store was added to the trees a watched folder may not overlap.
- The Zone B label on the Ingest start page links to Google Scholar; the title search is the button in the workbench, where there is a title to search for.
- A change to `watch_dirs` needs a server restart. No route edits the list.

## Follow-up (2.16.0a20, 2026-12-23)

- The first live drop into `E:\toon` was listed correctly but no tab opened. The server runs as the Windows service `archivum` (from `~\.great-servers`), in session 0, which has no access to the desktop, so `webbrowser.open` does nothing there and reports no error. The plan's question "is the server always on DOOB" missed this: the machine was right and the session was wrong.
- Alternatives offered: a per-user scheduled task that opens the page, triggered by the service with `schtasks /run`; or running the server in the desktop session. Steve chose neither: the count beside **Ingest** and the list are enough. `watch_open_browser` is set to false in the global config, and the code path stays for a server started from a terminal.
- The Status counter was renamed from tabs opened to tabs requested.
