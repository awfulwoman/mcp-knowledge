"""Obsidian vault tools against a pytest tmp_path vault. The vault is real
files on disk and search_notes shells out to the real `grep`, so these test
the module's actual behaviour, not a fake of it."""

from __future__ import annotations

import json

import pytest

import mcp_knowledge.tools.obsidian as obsidian
from mcp_knowledge.config import ObsidianConfig


@pytest.fixture
def vlt(tmp_path):
    obsidian.init(ObsidianConfig(vault_path=str(tmp_path)))
    return obsidian


def test_create_and_read_round_trip(vlt, tmp_path):
    result = json.loads(vlt.create_note("Projects/MyNote.md", "hello world"))
    assert result == {"status": "created", "path": "Projects/MyNote.md"}
    assert (tmp_path / "Projects/MyNote.md").exists()

    got = json.loads(vlt.read_note("Projects/MyNote.md"))
    assert got == {"path": "Projects/MyNote.md", "content": "hello world"}


def test_create_note_fails_if_it_already_exists(vlt):
    vlt.create_note("a.md", "old")
    result = json.loads(vlt.create_note("a.md", "new"))
    assert result["status"] == "error"
    assert "already exists" in result["message"]


def test_read_note_reports_a_missing_note(vlt):
    assert json.loads(vlt.read_note("nope.md")) == {"error": "Note not found: nope.md"}


def test_update_note_overwrites_existing_content(vlt):
    vlt.create_note("a.md", "old")
    result = json.loads(vlt.update_note("a.md", "new"))
    assert result == {"status": "updated", "path": "a.md"}
    assert json.loads(vlt.read_note("a.md"))["content"] == "new"


def test_update_note_reports_a_missing_note(vlt):
    assert json.loads(vlt.update_note("a.md", "x"))["status"] == "error"


def test_append_to_note_creates_it_when_missing(vlt):
    result = json.loads(vlt.append_to_note("new.md", "tail"))
    assert result == {"status": "appended", "path": "new.md"}
    assert json.loads(vlt.read_note("new.md"))["content"] == "tail"


def test_append_to_note_separates_with_a_newline(vlt):
    vlt.create_note("a.md", "head")  # no trailing newline
    vlt.append_to_note("a.md", "tail")
    assert json.loads(vlt.read_note("a.md"))["content"] == "head\ntail"


def test_list_notes_lists_md_files_and_skips_dot_dirs(vlt, tmp_path):
    (tmp_path / "Projects").mkdir()
    (tmp_path / "Projects" / "b.md").write_text("b", encoding="utf-8")
    (tmp_path / "a.md").write_text("a", encoding="utf-8")
    (tmp_path / "note.txt").write_text("ignored", encoding="utf-8")  # not .md -> excluded
    hidden = tmp_path / ".obsidian"
    hidden.mkdir()
    (hidden / "config.md").write_text("x", encoding="utf-8")  # dot-dir -> excluded

    assert json.loads(vlt.list_notes()) == ["Projects/b.md", "a.md"]


def test_list_notes_filters_to_a_subfolder(vlt, tmp_path):
    (tmp_path / "Projects").mkdir()
    (tmp_path / "Projects" / "b.md").write_text("b", encoding="utf-8")
    (tmp_path / "a.md").write_text("a", encoding="utf-8")

    assert json.loads(vlt.list_notes(folder="Projects")) == ["Projects/b.md"]


def test_search_notes_finds_content_matches_via_real_grep(vlt):
    vlt.create_note("Deep/Note.md", "the zebra grazes quietly\n")
    vlt.create_note("Empty.md", "nothing relevant here\n")

    results = json.loads(vlt.search_notes("zebra"))
    assert results == [
        {"path": "Deep/Note.md", "match_type": "content", "line": 1, "context": "the zebra grazes quietly"}
    ]


def test_search_notes_reports_a_filename_match_as_title(vlt):
    # grep matches content, so the query must also appear in the body;
    # a filename hit is then promoted to the title match (it wins over content).
    vlt.create_note("zebra.md", "a zebra here\n")
    vlt.create_note("Filler.md", "a zebra here\n")

    results = json.loads(vlt.search_notes("zebra"))
    assert sorted((r["path"], r["match_type"]) for r in results) == [
        ("Filler.md", "content"),
        ("zebra.md", "title"),
    ]


def test_search_notes_finds_nothing_for_a_name_only_match(vlt):
    # grep only searches content, so a filename that matches but a body that
    # doesn't is not reported at all.
    vlt.create_note("zebra.md", "nothing relevant here\n")

    assert json.loads(vlt.search_notes("zebra")) == []


def test_search_notes_limits_matches_to_the_requested_folder(vlt):
    vlt.create_note("Projects/In.md", "a needle here\n")
    vlt.create_note("Elsewhere.md", "a needle here\n")

    assert json.loads(vlt.search_notes("needle", folder="Projects")) == [
        {"path": "Projects/In.md", "match_type": "content", "line": 1, "context": "a needle here"}
    ]


def test_move_note_renames_a_note(vlt):
    vlt.create_note("Old.md", "body")
    result = json.loads(vlt.move_note("Old.md", "Archive/New.md"))
    assert result == {"status": "moved", "from": "Old.md", "to": "Archive/New.md"}
    assert json.loads(vlt.read_note("Archive/New.md"))["content"] == "body"
    assert json.loads(vlt.read_note("Old.md")) == {"error": "Note not found: Old.md"}


def test_move_note_refuses_a_missing_source(vlt):
    assert json.loads(vlt.move_note("nope.md", "d.md"))["status"] == "error"


def test_move_note_refuses_an_existing_destination(vlt):
    vlt.create_note("Old.md", "body")
    vlt.create_note("New.md", "other")
    assert json.loads(vlt.move_note("Old.md", "New.md"))["status"] == "error"


def test_delete_note_removes_the_file(vlt, tmp_path):
    vlt.create_note("Gone.md", "body")
    result = json.loads(vlt.delete_note("Gone.md"))
    assert result == {"status": "deleted", "path": "Gone.md"}
    assert not (tmp_path / "Gone.md").exists()


def test_delete_note_reports_a_missing_note(vlt):
    result = json.loads(vlt.delete_note("nope.md"))
    assert result == {"status": "error", "message": "Note not found: nope.md"}


# --- containment: every path argument must stay inside the vault -------------
# The vault is the only thing these tools may touch. An agent following
# injected text (a bookmark's page, an email) must not reach other files.


@pytest.fixture
def vault_and_outside(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("secret")
    obsidian.init(ObsidianConfig(vault_path=str(vault)))
    return vault, outside


def _refused(raw: str) -> bool:
    d = json.loads(raw)
    return d.get("status") == "error" or "error" in d


@pytest.mark.parametrize("call", [
    lambda: obsidian.read_note("../outside.md"),
    lambda: obsidian.update_note("../outside.md", "x"),
    lambda: obsidian.append_to_note("../outside.md", "x"),
    lambda: obsidian.delete_note("../outside.md"),
    lambda: obsidian.create_note("../new.md", "x"),
    lambda: obsidian.move_note("../outside.md", "moved.md"),
])
def test_paths_escaping_the_vault_are_refused(vault_and_outside, call):
    vault, outside = vault_and_outside
    assert _refused(call())
    assert outside.read_text() == "secret"
    assert not (outside.parent / "new.md").exists()
    assert not (vault / "moved.md").exists()


def test_move_destination_outside_the_vault_is_refused(vault_and_outside):
    vault, outside = vault_and_outside
    (vault / "a.md").write_text("a")
    assert _refused(obsidian.move_note("a.md", "../escaped.md"))
    assert (vault / "a.md").exists()
    assert not (outside.parent / "escaped.md").exists()


def test_absolute_paths_are_refused(vault_and_outside):
    _, outside = vault_and_outside
    assert _refused(obsidian.read_note(str(outside)))


def test_symlink_out_of_the_vault_is_refused(vault_and_outside):
    vault, outside = vault_and_outside
    (vault / "link.md").symlink_to(outside)
    assert _refused(obsidian.read_note("link.md"))


def test_folder_arguments_cannot_escape(vault_and_outside):
    assert _refused(obsidian.list_notes("..")) or json.loads(obsidian.list_notes("..")) == []
    assert _refused(obsidian.search_notes("secret", "..")) or json.loads(obsidian.search_notes("secret", "..")) == []


def test_search_query_is_not_read_as_a_grep_option(vault_and_outside):
    vault, _ = vault_and_outside
    (vault / "n.md").write_text("contains --version here")
    hits = json.loads(obsidian.search_notes("--version"))
    assert [h["path"] for h in hits] == ["n.md"]
