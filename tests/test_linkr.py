"""Tests for the linkr CLI bookmark manager.

Each test gets an isolated bookmarks store via the LINKR_STORE env var,
so no test ever touches the user's real ~/.linkr directory.
"""
import json

import pytest

from linkr import (
    Bookmark,
    _parse_tags,
    load_bookmarks,
    main,
    save_bookmarks,
)


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    store = tmp_path / "bookmarks.json"
    monkeypatch.setenv("LINKR_STORE", str(store))
    return store


# --- store layer ---

def test_load_returns_empty_when_no_file(isolated_store):
    assert load_bookmarks() == []


def test_save_and_roundtrip_preserves_all_fields(isolated_store):
    bm = Bookmark(
        url="https://example.com",
        title="Example",
        tags=["test", "demo"],
        added_at="2026-01-01T00:00:00+00:00",
    )
    save_bookmarks([bm])
    loaded = load_bookmarks()
    assert loaded == [bm]


def test_corrupt_json_raises_clean_error(isolated_store, capsys):
    isolated_store.write_text("this is not json")
    rc = main(["list"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "error" in err.lower()
    assert "corrupt" in err.lower()


# --- _parse_tags ---

def test_parse_tags_basic():
    assert _parse_tags("Work, urgent") == ["work", "urgent"]


def test_parse_tags_empty_and_none():
    assert _parse_tags("") == []
    assert _parse_tags(None) == []


def test_parse_tags_dedupes_case_insensitively():
    assert _parse_tags("a, A, b, B, a") == ["a", "b"]


def test_parse_tags_drops_whitespace_only_pieces():
    assert _parse_tags(",  ,work,,") == ["work"]


# --- add ---

def test_add_creates_entry(isolated_store, capsys):
    rc = main(["add", "https://example.com", "--title", "Example", "--tags", "test,demo"])
    assert rc == 0
    bookmarks = load_bookmarks()
    assert len(bookmarks) == 1
    assert bookmarks[0].url == "https://example.com"
    assert bookmarks[0].title == "Example"
    assert bookmarks[0].tags == ["test", "demo"]
    assert bookmarks[0].added_at  # non-empty timestamp


def test_add_dedupes_same_url(isolated_store, capsys):
    main(["add", "https://example.com"])
    capsys.readouterr()
    rc = main(["add", "https://example.com"])
    assert rc == 1
    assert len(load_bookmarks()) == 1
    err = capsys.readouterr().err
    assert "already saved" in err


# --- list ---

def test_list_shows_seeded_bookmarks(isolated_store, capsys):
    main(["add", "https://a.com", "--title", "A"])
    main(["add", "https://b.com", "--title", "B"])
    capsys.readouterr()
    rc = main(["list"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "A" in out and "B" in out
    assert "https://a.com" in out
    assert "https://b.com" in out


def test_list_friendly_message_when_empty(isolated_store, capsys):
    rc = main(["list"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "no bookmarks" in out.lower()


# --- search ---

def test_search_matches_title_case_insensitive(isolated_store, capsys):
    main(["add", "https://a.com", "--title", "Workout plan"])
    main(["add", "https://b.com", "--title", "Grocery list"])
    capsys.readouterr()
    main(["search", "WORKOUT"])
    out = capsys.readouterr().out
    assert "Workout plan" in out
    assert "Grocery list" not in out


def test_search_matches_url(isolated_store, capsys):
    main(["add", "https://example.com/page", "--title", "Unrelated"])
    capsys.readouterr()
    main(["search", "example.com"])
    out = capsys.readouterr().out
    assert "example.com" in out


def test_search_no_match_prints_friendly_message(isolated_store, capsys):
    main(["add", "https://a.com", "--title", "A"])
    capsys.readouterr()
    main(["search", "ZZZZZZ"])
    out = capsys.readouterr().out
    assert "no matches" in out.lower()


# --- tag ---

def test_tag_adds_to_existing(isolated_store, capsys):
    main(["add", "https://a.com"])
    capsys.readouterr()
    rc = main(["tag", "1", "important"])
    assert rc == 0
    assert load_bookmarks()[0].tags == ["important"]


def test_tag_invalid_id_returns_error(isolated_store, capsys):
    rc = main(["tag", "99", "important"])
    assert rc == 1
    err = capsys.readouterr().err
    assert "no bookmark with id 99" in err


def test_tag_duplicate_is_idempotent(isolated_store, capsys):
    main(["add", "https://a.com", "--tags", "work"])
    capsys.readouterr()
    rc = main(["tag", "1", "WORK"])
    assert rc == 0
    assert load_bookmarks()[0].tags == ["work"]  # not duplicated, case-folded


# --- filter ---

def test_filter_by_tag_returns_only_matching(isolated_store, capsys):
    main(["add", "https://a.com", "--title", "WorkNote", "--tags", "work"])
    main(["add", "https://b.com", "--title", "HomeNote", "--tags", "personal"])
    capsys.readouterr()
    main(["filter", "--tag", "work"])
    out = capsys.readouterr().out
    assert "WorkNote" in out
    assert "HomeNote" not in out


def test_filter_unknown_tag_returns_friendly_message(isolated_store, capsys):
    main(["add", "https://a.com", "--tags", "work"])
    capsys.readouterr()
    main(["filter", "--tag", "missing"])
    out = capsys.readouterr().out
    assert "no bookmarks tagged" in out.lower()


# --- rm ---

def test_rm_removes_bookmark(isolated_store, capsys):
    main(["add", "https://a.com"])
    main(["add", "https://b.com"])
    capsys.readouterr()
    rc = main(["rm", "1"])
    assert rc == 0
    bookmarks = load_bookmarks()
    assert len(bookmarks) == 1
    assert bookmarks[0].url == "https://b.com"


def test_rm_invalid_id_returns_error(isolated_store, capsys):
    rc = main(["rm", "99"])
    assert rc == 1
    err = capsys.readouterr().err
    assert "no bookmark with id 99" in err
