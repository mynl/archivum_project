"""
Watched folders: new PDFs offered to the Ingest page.

A :class:`FolderWatch` observes the folders in ``watch_dirs`` (this folder
only, never subfolders). A PDF created in or renamed into one is hashed and,
unless the library or the ledger already has that hash, added to a pending
list that the Ingest page shows. Nothing is imported here: a person reviews
each file in the ordinary workbench.

All work is local. Metadata discovery, which sends a title or DOI to Crossref
and arXiv, runs only when a person opens the file on the Ingest page; a
watched folder can receive a private document.

Background cost
---------------
Trigger
    A ``.pdf`` created in or moved into a watched folder, and one scan of each
    folder at start. No timer.
Rate
    One worker thread handles one file at a time and then waits
    ``MIN_INTERVAL_SECONDS``. The queue holds ``QUEUE_LIMIT`` paths; a path
    arriving at a full queue is dropped, counted and logged. At most one
    browser tab per ``OPEN_INTERVAL_SECONDS``.
Cost of one run
    Size checks until the file stops growing, then one hash; grows with the
    size of the file.
Writes
    ``<state_dir>/state.json`` only. A watched folder that contains, or lies
    inside, the app home, the staging tree, the store or the library is
    refused, so no write reaches the trigger.
"""

from __future__ import annotations

import json
import logging
import queue
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Optional

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

logger = logging.getLogger(__name__)

WATCHED_SUFFIX = ".pdf"
QUEUE_LIMIT = 50
MIN_INTERVAL_SECONDS = 2.0
OPEN_INTERVAL_SECONDS = 60.0
SETTLE_POLL_SECONDS = 0.5
SETTLE_TIMEOUT_SECONDS = 120.0

_STOP = object()

# the watch the server started, if any; the web pages find it here
_current: Optional["FolderWatch"] = None


def current() -> Optional["FolderWatch"]:
    """The running watch, or None when no folder is watched."""
    return _current


def set_current(watch: Optional["FolderWatch"]) -> None:
    global _current
    _current = watch


def pending() -> list[dict]:
    """Files awaiting review, oldest first; empty when nothing is watched."""
    return _current.pending() if _current else []


def overlaps(folder: Path, other: Path) -> bool:
    """True when one path is the other or contains it, links resolved."""
    a, b = Path(folder).resolve(), Path(other).resolve()
    return a == b or a in b.parents or b in a.parents


def _signature(path: Path) -> str:
    """Path, size and modification time: enough to skip a file already decided without hashing it."""
    st = path.stat()
    return f"{path}|{st.st_size}|{st.st_mtime_ns}"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class _Handler(FileSystemEventHandler):
    def __init__(self, watch: "FolderWatch"):
        self.watch = watch

    def on_created(self, event):
        if not event.is_directory:
            self.watch.enqueue(Path(event.src_path))

    def on_moved(self, event):
        # browsers download to a temporary name and rename it when complete
        if not event.is_directory:
            self.watch.enqueue(Path(event.dest_path))


class FolderWatch:
    """
    Observe folders for new PDFs and keep the list awaiting review.

    Parameters
    ----------
    folders : iterable of path-like
        Folders to watch, each without its subfolders.
    state_dir : Path
        Directory for ``state.json`` (pending list and ledger). Created lazily.
    hash_file : callable
        ``hash_file(path) -> str``, the library's content hash.
    in_library : callable
        ``in_library(hash) -> bool``.
    forbidden : iterable of Path
        Trees a watched folder may not overlap: every tree archivum writes to.
    open_url : str, optional
        Address opened in the browser when a file is offered. None opens nothing.
    opener : callable
        ``opener(url)``; ``webbrowser.open`` unless a test replaces it.
    min_interval, settle_poll, settle_timeout : float
        Seconds; the module constants unless a test shortens them.
    """

    def __init__(
        self,
        folders: Iterable,
        state_dir: Path,
        hash_file: Callable[[Path], str],
        in_library: Callable[[str], bool],
        forbidden: Iterable[Path] = (),
        open_url: Optional[str] = None,
        opener: Callable[[str], object] = webbrowser.open,
        min_interval: float = MIN_INTERVAL_SECONDS,
        settle_poll: float = SETTLE_POLL_SECONDS,
        settle_timeout: float = SETTLE_TIMEOUT_SECONDS,
    ):
        self.state_path = Path(state_dir) / "state.json"
        self.hash_file = hash_file
        self.in_library = in_library
        self.open_url = open_url
        self.opener = opener
        self.min_interval = min_interval
        self.settle_poll = settle_poll
        self.settle_timeout = settle_timeout

        self._lock = threading.RLock()
        self._queue: queue.Queue = queue.Queue(maxsize=QUEUE_LIMIT)
        self._observer: Optional[Observer] = None
        self._worker: Optional[threading.Thread] = None
        self._last_open = 0.0
        self.counters = {"events": 0, "processed": 0, "offered": 0, "dropped": 0, "tabs": 0}

        # folder -> None when watched, else the reason it is not
        self.folders: dict[Path, Optional[str]] = {}
        forbidden = list(forbidden)
        for raw in folders:
            folder = Path(raw)
            reason = None
            if not folder.is_dir():
                reason = "not found"
            else:
                for tree in forbidden:
                    if overlaps(folder, tree):
                        reason = f"overlaps {tree}, which archivum writes to"
                        break
            if reason:
                logger.warning("Watched folder %s is not watched: %s.", folder, reason)
            self.folders[folder] = reason

        self._state = self._load()

    # ------------------------------------------------------------ state

    def _load(self) -> dict:
        state = {"folders": {}, "pending": [], "seen_files": {}, "seen_hashes": {}}
        if self.state_path.exists():
            try:
                state.update(json.loads(self.state_path.read_text(encoding="utf-8")))
            except (OSError, ValueError) as e:
                logger.error("Could not read %s (%s); starting with an empty ledger.", self.state_path, e)
        return state

    def _save(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)

    def _remember(self, path: Path, digest: str, status: str) -> None:
        """Record a decided file in the ledger, by signature and by hash."""
        try:
            self._state["seen_files"][_signature(path)] = status
        except OSError:
            pass  # the file has gone; the hash entry is enough
        if digest:
            self._state["seen_hashes"][digest] = {"status": status, "name": path.name, "when": _now()}

    def pending(self) -> list[dict]:
        with self._lock:
            return [dict(p) for p in self._state["pending"]]

    def status(self) -> dict:
        """Folders, counters and queue depth for the Status page."""
        with self._lock:
            return {
                "folders": [{"path": str(f), "problem": r} for f, r in self.folders.items()],
                "running": self._observer is not None,
                "pending": len(self._state["pending"]),
                "queued": self._queue.qsize(),
                "queue_limit": QUEUE_LIMIT,
                "counters": dict(self.counters),
            }

    def settle(self, digests: Iterable[str], status: str) -> list[Path]:
        """
        Take files off the pending list and record ``status`` for them.

        Returns
        -------
        list of Path
            The files taken off that still exist, in pending order.
        """
        wanted = set(digests)
        taken: list[Path] = []
        with self._lock:
            keep = []
            for entry in self._state["pending"]:
                if entry["hash"] not in wanted:
                    keep.append(entry)
                    continue
                path = Path(entry["path"])
                self._remember(path, entry["hash"], status)
                if path.is_file():
                    taken.append(path)
            self._state["pending"] = keep
            self._save()
        return taken

    # ------------------------------------------------------------ run

    def start(self) -> None:
        """Baseline or scan each folder, then start the observer and the worker."""
        if self._observer:
            return
        live = [f for f, reason in self.folders.items() if reason is None]
        if not live:
            return

        with self._lock:
            # a pending file deleted while the server was down is no longer on offer
            self._state["pending"] = [p for p in self._state["pending"] if Path(p["path"]).is_file()]
            for folder in live:
                files = sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == WATCHED_SUFFIX)
                if str(folder) not in self._state["folders"]:
                    # first time watched: what is already there is not new
                    self._state["folders"][str(folder)] = _now()
                    for p in files:
                        self._state["seen_files"][_signature(p)] = "baseline"
                    logger.info("Watching %s; %s PDFs already there are not offered.", folder, len(files))
                else:
                    # files that arrived while the server was down; a file already
                    # decided is skipped here, so it costs one stat and no queue slot
                    for p in files:
                        if _signature(p) not in self._state["seen_files"]:
                            self.enqueue(p)
            self._save()

        self._worker = threading.Thread(target=self._run, name="folder-watch", daemon=True)
        self._worker.start()
        self._observer = Observer()
        handler = _Handler(self)
        for folder in live:
            self._observer.schedule(handler, str(folder), recursive=False)
        self._observer.start()

    def stop(self) -> None:
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._observer = None
        if self._worker:
            self._queue.put(_STOP)
            self._worker.join(timeout=5)
            self._worker = None

    def enqueue(self, path: Path) -> None:
        """Queue a path for the worker; called on the observer thread, so it only queues."""
        if path.suffix.lower() != WATCHED_SUFFIX:
            return
        self.counters["events"] += 1
        try:
            self._queue.put_nowait(path)
        except queue.Full:
            self.counters["dropped"] += 1
            logger.warning(
                "Watched-folder queue is full (%s); %s is not offered. It is picked up at the next start.",
                QUEUE_LIMIT, path,
            )

    def _run(self) -> None:
        while True:
            path = self._queue.get()
            if path is _STOP:
                return
            try:
                self.process(path)
            except Exception:
                logger.error("Watched file %s could not be processed.", path, exc_info=True)
            time.sleep(self.min_interval)

    def _wait_until_complete(self, path: Path) -> bool:
        """True once the size is unchanged between two checks and the file opens for reading."""
        deadline = time.monotonic() + self.settle_timeout
        last = -1
        while time.monotonic() < deadline:
            try:
                size = path.stat().st_size
                if size > 0 and size == last:
                    with path.open("rb"):
                        return True
                last = size
            except OSError:
                # still locked by the program writing it, or already gone
                if not path.exists():
                    return False
                last = -1
            time.sleep(self.settle_poll)
        return False

    def process(self, path: Path) -> Optional[dict]:
        """
        Decide one file: offer it, or record why not.

        Returns
        -------
        dict or None
            The pending entry when the file is offered.
        """
        self.counters["processed"] += 1
        if not self._wait_until_complete(path):
            logger.info("Watched file %s did not settle; not offered.", path)
            return None

        with self._lock:
            signature = _signature(path)
            if signature in self._state["seen_files"]:
                return None
            if any(p["path"] == str(path) for p in self._state["pending"]):
                return None

        digest = self.hash_file(path)
        if not digest:
            logger.warning("Watched file %s could not be hashed; not offered.", path)
            return None

        with self._lock:
            if any(p["hash"] == digest for p in self._state["pending"]):
                self._state["seen_files"][signature] = "copy of a pending file"
                self._save()
                return None
            if digest in self._state["seen_hashes"]:
                self._state["seen_files"][signature] = self._state["seen_hashes"][digest]["status"]
                self._save()
                return None
            if self.in_library(digest):
                self._remember(path, digest, "in library")
                self._save()
                logger.info("Watched file %s is already in the library; not offered.", path)
                return None
            entry = {
                "path": str(path),
                "name": path.name,
                "hash": digest,
                "size": path.stat().st_size,
                "found": _now(),
            }
            self._state["pending"].append(entry)
            self._save()
            self.counters["offered"] += 1

        logger.info("Watched file %s is offered on the Ingest page.", path)
        self._open_browser()
        return entry

    def _open_browser(self) -> None:
        if not self.open_url:
            return
        now = time.monotonic()
        if self._last_open and now - self._last_open < OPEN_INTERVAL_SECONDS:
            return
        self._last_open = now
        self.counters["tabs"] += 1
        try:
            self.opener(self.open_url)
        except Exception:
            logger.warning("Could not open %s in the browser.", self.open_url, exc_info=True)


def start_for_library(lib, ingest_url: str) -> Optional[FolderWatch]:
    """
    Start the watch the configuration asks for and register it as current.

    Parameters
    ----------
    lib : Library
        The library the server has open; its configuration gives ``watch_dirs``
        and ``watch_open_browser``.
    ingest_url : str
        Address of the Ingest page on this machine.

    Returns
    -------
    FolderWatch or None
        None when ``watch_dirs`` is empty.
    """
    from . import BASE_DIR
    from .cli import LibraryContext
    from . import hasher
    from .web.services.ingest_batch import STAGING_ROOT

    folders = list(lib.config.watch_dirs or [])
    if not folders:
        return None

    def hash_file(path: Path) -> str:
        # the hasher caches by path, and a watched path can be reused for another file
        hasher._MEMORY_CACHE.pop(path, None)
        return hasher.blake3b_hash(path)

    def in_library(digest: str) -> bool:
        # the open library at the time of asking: it is reloaded and swapped under the server
        now = LibraryContext.get()
        return (not now.is_empty) and digest in now.doc_df.hash.values

    watch = FolderWatch(
        folders,
        state_dir=BASE_DIR / "watch",
        hash_file=hash_file,
        in_library=in_library,
        forbidden=[BASE_DIR, STAGING_ROOT, lib.doc_store_path, lib.text_dir_path, lib.config_path],
        open_url=ingest_url if lib.config.watch_open_browser else None,
    )
    watch.start()
    set_current(watch)
    return watch
