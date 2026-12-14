"""Tests for finding the same work twice in Zotero."""

from ai_writer import verificacion
from ai_writer.duplicados import duplicates
from ai_writer.zotero import Work


def work(key, title, *, author="Karelina, M.", year=2023, venue="eLife", doi=None, kind="journalArticle"):
    return Work(key, kind, title, (author,), year, venue, doi, None, None, None, None, None, ())


def test_preprint_and_published_version_point_to_the_published_one():
    found = duplicates([
        work("P", "How accurately can one predict drug binding modes?", venue="bioRxiv", year=2022),
        work("J", "How Accurately Can One Predict Drug-Binding Modes?"),
        work("O", "How accurately can one predict drug binding modes?", author="Otro, A."),
        work("D1", "A title", doi="10.1/x"), work("D2", "Another title entirely", doi="10.1/X"),
    ])
    assert found["P"] == "J"
    assert "O" not in found and "J" not in found  # another first author is another work
    assert set(found.items()) & {("D1", "D2"), ("D2", "D1")}  # same DOI


def test_citing_both_versions_is_reported(monkeypatch):
    class Index:
        keys = {}

        def work_of(self, key):
            return work(key, key)

        def passages_of(self, key):
            return ["p"]

        def duplicates(self, allowed):
            return {"karelina2022preprint": "karelina2023accurately", "scardino2022x": "scardino2023good"}

    report = verificacion.check_citations(
        "A [@karelina2022preprint; @karelina2023accurately]. B [@scardino2022x].", Index(), None)
    assert report["misma_obra"] == ["karelina2022preprint = karelina2023accurately"]
    assert report["version_no_preferida"] == ["scardino2022x (mejor scardino2023good)"]
