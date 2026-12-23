"""Watched folders: the engine on temporary folders, and the Ingest page's two routes."""

from __future__ import annotations

import hashlib
import time
from pathlib import Path

import pandas as pd
import pytest

from archivum import watch
from archivum.web.services import ingest_batch as ib


def _hash(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def _pdf(folder: Path, name: str, body: bytes = b"one") -> Path:
    p = folder / name
    p.write_bytes(b"%PDF-1.4\n" + body)
    return p


def _watch(tmp_path, folders=None, library=(), **kw):
    """A watch with no waiting, over ``tmp_path/drop`` unless folders are given."""
    drop = tmp_path / "drop"
    drop.mkdir(exist_ok=True)
    kw.setdefault("opener", lambda url: None)
    return watch.FolderWatch(
        folders if folders is not None else [drop],
        state_dir=tmp_path / "home" / "watch",
        hash_file=_hash,
        in_library=lambda h: h in set(library),
        min_interval=0.0,
        settle_poll=0.01,
        settle_timeout=2.0,
        **kw,
    ), drop


def _wait_for(condition, seconds=10.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.05)
    return False


# ------------------------------------------------------------------ deciding one file

def test_new_pdf_is_offered_once(tmp_path):
    w, drop = _watch(tmp_path)
    p = _pdf(drop, "a.pdf")
    entry = w.process(p)
    assert entry["name"] == "a.pdf" and entry["hash"] == _hash(p)
    assert w.process(p) is None
    assert [e["name"] for e in w.pending()] == ["a.pdf"]


def test_file_already_in_library_is_not_offered(tmp_path):
    drop = tmp_path / "drop"
    drop.mkdir()
    p = _pdf(drop, "a.pdf")
    w, _ = _watch(tmp_path, library=[_hash(p)])
    assert w.process(p) is None
    assert w.pending() == []


def test_copy_of_a_pending_file_is_not_offered(tmp_path):
    w, drop = _watch(tmp_path)
    w.process(_pdf(drop, "a.pdf"))
    assert w.process(_pdf(drop, "a (1).pdf")) is None
    assert len(w.pending()) == 1


def test_dismissed_file_is_never_offered_again(tmp_path):
    w, drop = _watch(tmp_path)
    p = _pdf(drop, "a.pdf")
    entry = w.process(p)
    w.settle([entry["hash"]], "dismissed")
    assert w.pending() == []
    # same content under a new name, and the original touched
    assert w.process(_pdf(drop, "b.pdf")) is None
    p.write_bytes(p.read_bytes())
    assert w.process(p) is None
    assert p.exists()


def test_empty_file_does_not_settle(tmp_path):
    w, drop = _watch(tmp_path)
    w.settle_timeout = 0.1
    p = drop / "partial.pdf"
    p.write_bytes(b"")
    assert w.process(p) is None
    assert w.pending() == []


def test_other_suffixes_are_ignored(tmp_path):
    w, drop = _watch(tmp_path)
    w.enqueue(drop / "a.crdownload")
    w.enqueue(drop / "a.djvu")
    assert w.status()["queued"] == 0 and w.counters["events"] == 0


def test_full_queue_drops_and_counts(tmp_path):
    w, drop = _watch(tmp_path)
    for i in range(watch.QUEUE_LIMIT + 3):
        w.enqueue(drop / f"{i}.pdf")
    assert w.status()["queued"] == watch.QUEUE_LIMIT
    assert w.counters["dropped"] == 3


def test_browser_opens_at_most_once_a_minute(tmp_path):
    opened = []
    w, drop = _watch(tmp_path, open_url="http://127.0.0.1:9/ingest", opener=opened.append)
    w.process(_pdf(drop, "a.pdf", b"a"))
    w.process(_pdf(drop, "b.pdf", b"b"))
    assert opened == ["http://127.0.0.1:9/ingest"]
    assert len(w.pending()) == 2


def test_no_address_opens_nothing(tmp_path):
    opened = []
    w, drop = _watch(tmp_path, opener=opened.append)
    w.process(_pdf(drop, "a.pdf"))
    assert opened == []


# ------------------------------------------------------------------ folders

def test_folder_overlapping_a_written_tree_is_refused(tmp_path):
    home = tmp_path / "home"
    (home / "staging").mkdir(parents=True)
    outside = tmp_path / "drop"
    outside.mkdir()
    w, _ = _watch(tmp_path, folders=[home / "staging", tmp_path, outside, tmp_path / "absent"],
                  forbidden=[home])
    problems = {Path(f["path"]).name: f["problem"] for f in w.status()["folders"]}
    assert "overlaps" in problems["staging"]       # inside the app home
    assert "overlaps" in problems[tmp_path.name]   # contains the app home
    assert problems["drop"] is None
    assert problems["absent"] == "not found"


def test_watch_with_no_usable_folder_does_not_start(tmp_path):
    w, _ = _watch(tmp_path, folders=[tmp_path / "absent"])
    w.start()
    assert w.status()["running"] is False


def test_files_present_at_first_watch_are_baseline(tmp_path):
    drop = tmp_path / "drop"
    drop.mkdir()
    _pdf(drop, "old.pdf")
    w, _ = _watch(tmp_path)
    w.start()
    try:
        assert w.pending() == [] and w.status()["queued"] == 0
        _pdf(drop, "new.pdf", b"two")
        assert _wait_for(lambda: len(w.pending()) == 1)
        assert w.pending()[0]["name"] == "new.pdf"
    finally:
        w.stop()


def test_renamed_download_is_offered(tmp_path):
    w, drop = _watch(tmp_path)
    w.start()
    try:
        part = drop / "paper.pdf.crdownload"
        part.write_bytes(b"%PDF-1.4\nbody")
        part.rename(drop / "paper.pdf")
        assert _wait_for(lambda: len(w.pending()) == 1)
        assert w.pending()[0]["name"] == "paper.pdf"
    finally:
        w.stop()


def test_file_arriving_while_stopped_is_offered_at_next_start(tmp_path):
    w, drop = _watch(tmp_path)
    w.start()
    w.stop()
    _pdf(drop, "late.pdf")
    again, _ = _watch(tmp_path)
    again.start()
    try:
        assert _wait_for(lambda: len(again.pending()) == 1)
    finally:
        again.stop()


def test_pending_list_survives_a_restart(tmp_path):
    w, drop = _watch(tmp_path)
    w.process(_pdf(drop, "a.pdf"))
    again, _ = _watch(tmp_path)
    assert [e["name"] for e in again.pending()] == ["a.pdf"]


def test_idle_watch_processes_nothing(tmp_path):
    """With no new file the worker does no work: the run count stays at zero."""
    w, drop = _watch(tmp_path)
    w.start()
    try:
        time.sleep(1.0)
        assert w.counters == {"events": 0, "processed": 0, "offered": 0, "dropped": 0, "tabs": 0}
    finally:
        w.stop()


def test_writing_state_does_not_reach_the_trigger(tmp_path):
    """One file gives one run: the state write is outside every watched folder."""
    w, drop = _watch(tmp_path)
    w.start()
    try:
        _pdf(drop, "a.pdf")
        assert _wait_for(lambda: len(w.pending()) == 1)
        time.sleep(0.5)
        # Windows may report a created file more than once; each report is one bounded check
        assert w.counters["offered"] == 1 and w.counters["processed"] <= 3
    finally:
        w.stop()


# ------------------------------------------------------------------ staging and routes

def test_create_batch_stages_given_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(ib, "STAGING_ROOT", tmp_path / "staging")
    a, b = _pdf(tmp_path, "a.pdf"), _pdf(tmp_path, "b.pdf")
    state = ib.create_batch(paths=[a, tmp_path / "gone.pdf", b])
    assert [it["filename"] for it in state["items"]] == ["a.pdf", "b.pdf"]
    assert {it["source"] for it in state["items"]} == {"watched"}
    assert ib.item_path(state, 1).read_bytes() == b.read_bytes()
    assert a.exists() and b.exists()


class _FakeLibrary:
    is_empty = False
    needs_reload = False
    name = "fake"
    ref_df = pd.DataFrame({"tag": []})
    doc_df = pd.DataFrame({"hash": [], "version": []})
    ref_doc_df = pd.DataFrame({"tag": [], "hash": []})

    def refresh_cites(self):
        return False

    def preview_staged_document_import(self, *args, **kwargs):
        raise ValueError("no importer in this test")


@pytest.fixture()
def watched_client(tmp_path, monkeypatch):
    from archivum.cli import LibraryContext
    from archivum.web.app import create_app
    from archivum.web.routes import ingest as ingest_routes

    monkeypatch.setattr(LibraryContext, "get", classmethod(lambda cls: _FakeLibrary()))
    monkeypatch.setattr(ib, "STAGING_ROOT", tmp_path / "staging")
    monkeypatch.setattr(
        ingest_routes, "_prepare",
        lambda path: {"hash": "abc123", "bibtex": "@article{raw, title = {A Paper}}", "candidates": {}, "error": None},
    )
    w, drop = _watch(tmp_path)
    monkeypatch.setattr(watch, "_current", w)
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client(), w, drop


def test_ingest_page_lists_watched_files(watched_client):
    client, w, drop = watched_client
    assert b"watched folders" not in client.get("/ingest").data
    w.process(_pdf(drop, "a.pdf"))
    html = client.get("/ingest").get_data(as_text=True)
    assert "1 new file in watched folders" in html and "a.pdf" in html


def test_review_stages_the_files_and_clears_the_list(watched_client):
    client, w, drop = watched_client
    a = _pdf(drop, "a.pdf", b"a")
    w.process(a)
    w.process(_pdf(drop, "b.pdf", b"b"))
    html = client.post("/ingest/watched/review").get_data(as_text=True)
    assert "Importing 1 of 2 documents" in html and "Search Google Scholar" in html
    assert w.pending() == []
    # staged copies; the originals stay, and are not offered again
    assert a.exists()
    assert w.process(a) is None


def test_dismiss_takes_one_file_off_the_list(watched_client):
    client, w, drop = watched_client
    a = w.process(_pdf(drop, "a.pdf", b"a"))
    w.process(_pdf(drop, "b.pdf", b"b"))
    html = client.post("/ingest/watched/dismiss", data={"hash": a["hash"]}).get_data(as_text=True)
    assert "1 new file in watched folders" in html and "b.pdf" in html and "a.pdf" not in html
    assert (drop / "a.pdf").exists()
