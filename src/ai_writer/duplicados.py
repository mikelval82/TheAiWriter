"""Works that appear twice in Zotero: a preprint and its published version, or one import twice."""

import re
from difflib import SequenceMatcher

from ai_writer.zotero import Work

_PREPRINT = re.compile(r"rxiv|preprint|research square|ssrn", re.IGNORECASE)


def _title(work: Work) -> str:
    return re.sub(r"[^a-z0-9]+", " ", work.title.lower()).strip()


def _first_author(work: Work) -> str:
    return re.sub(r"[^a-z]", "", work.authors[0].split(",")[0].lower()) if work.authors else ""


def _same_work(a: Work, b: Work) -> bool:
    if a.doi and b.doi and a.doi.lower() == b.doi.lower():
        return True
    if _first_author(a) and _first_author(b) and _first_author(a) != _first_author(b):
        return False
    return SequenceMatcher(None, _title(a), _title(b)).ratio() >= 0.95


def _preference(work: Work) -> tuple:
    """Published before preprint, then the newest, then the one with a DOI."""
    preprint = work.kind == "preprint" or bool(_PREPRINT.search(work.venue or ""))
    return (not preprint, work.year or 0, bool(work.doi))


def duplicates(works: list[Work]) -> dict[str, str]:
    """Map the item key of each repeated work to the item key of the version to cite."""
    by_author: dict[str, list[list[Work]]] = {}
    by_doi: dict[str, list[Work]] = {}
    for work in works:
        doi = (work.doi or "").lower()
        if doi and doi in by_doi:
            by_doi[doi].append(work)
            continue
        groups = by_author.setdefault(_first_author(work), [])
        group = next((g for g in groups if _same_work(g[0], work)), None)
        if group is None:
            group = [work]
            groups.append(group)
        else:
            group.append(work)
        if doi:
            by_doi[doi] = group
    repeated = {}
    for groups in by_author.values():
        for group in groups:
            if len(group) > 1:
                best = max(group, key=_preference)
                repeated.update({w.item_key: best.item_key for w in group if w is not best})
    return repeated
