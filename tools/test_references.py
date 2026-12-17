"""Deterministic validation for canonical BibTeX bibliography (paper/references.bib)."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIB_PATH = ROOT / "paper" / "references.bib"
CITED_DOCS = (
    ROOT / "paper" / "main.md",
    ROOT / "paper" / "ocma_p2" / "main.tex",
    ROOT / "evidence" / "ocma1_cross_project" / "OCMA1_SECOND_ORDER_COLLECTIVE_LEARNING_2026-12-08.md",
)

ENTRY_HEAD_RE = re.compile(r"@([A-Za-z]+)\s*\{\s*([^,\s]+)\s*,")
FIELD_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_-]*)\s*=", re.M)
PANDOC_BRACKET_RE = re.compile(r"\[([^\]]*@[A-Za-z0-9_:-]+[^\]]*)\]")
PANDOC_KEY_RE = re.compile(r"@([A-Za-z0-9_:-]+)")
LATEX_CITE_RE = re.compile(r"\\cite[pt]?\{([^}]+)\}")
LOCAL_PATH_RE = re.compile(r"(?:/(?:home|Users|mnt)/|(?<![A-Za-z0-9+.-])[A-Za-z]:[/\\])")
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|TBD|XXXX)\b")


def extract_citekeys(text: str) -> list[str]:
    """Extract all citekeys from Pandoc [@a; @b] blocks and LaTeX \\cite{a, b} commands."""
    out: list[str] = []
    for bracket in PANDOC_BRACKET_RE.findall(text):
        out.extend(PANDOC_KEY_RE.findall(bracket))
    for latex in LATEX_CITE_RE.findall(text):
        for part in latex.split(","):
            k = part.strip()
            if k:
                out.append(k)
    return out


def parse_bibtex_entries(text: str) -> list[tuple[str, str, str]]:
    """Parse top-level @type{key, ...} blocks and verify balanced braces."""
    entries: list[tuple[str, str, str]] = []
    pos = 0
    while True:
        m = ENTRY_HEAD_RE.search(text, pos)
        if not m:
            break
        etype, key = m.group(1).lower(), m.group(2)
        brace_start = text.find("{", m.start())
        depth = 0
        end = -1
        for idx in range(brace_start, len(text)):
            ch = text[idx]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = idx
                    break
        assert end != -1, f"Unbalanced braces in BibTeX entry {key!r}"
        entries.append((etype, key, text[brace_start + 1 : end]))
        pos = end + 1
    assert entries, "No BibTeX entries parsed"
    return entries


def test_references_bib_valid_unique_and_portable() -> None:
    assert BIB_PATH.is_file(), f"Missing {BIB_PATH}"
    text = BIB_PATH.read_text(encoding="utf-8")
    assert not LOCAL_PATH_RE.search(text), "Local machine path found in paper/references.bib"
    assert not PLACEHOLDER_RE.search(text), "Placeholder token found in paper/references.bib"

    entries = parse_bibtex_entries(text)
    seen: set[str] = set()
    for _, key, body in entries:
        assert key not in seen, f"Duplicate BibTeX key: {key}"
        seen.add(key)
        fields = {f.lower() for f in FIELD_RE.findall(body)}
        for req in ("author", "title", "year"):
            assert req in fields, f"Entry {key!r} missing required field {req!r}"


def test_ocma1_cited_keys_resolve_in_references_bib() -> None:
    keys = {key for _, key, _ in parse_bibtex_entries(BIB_PATH.read_text(encoding="utf-8"))}
    missing: list[tuple[str, str]] = []
    found_any = False
    for doc in CITED_DOCS:
        assert doc.is_file(), f"Missing cited doc {doc}"
        txt = doc.read_text(encoding="utf-8")
        for k in extract_citekeys(txt):
            found_any = True
            if k not in keys:
                missing.append((doc.relative_to(ROOT).as_posix(), k))
    assert found_any, "Expected at least one citation in OCMA-1 docs"
    assert not missing, f"Unresolved citekeys: {missing}"


def test_extract_citekeys_parses_pandoc_multi_citations_and_catches_bad_second_key() -> None:
    sample = "See [@nejat2026ocma0; @ocma1preprint; @ocma2026repo], \\cite{a, b}, \\citep{c, d}, and \\citet{e} (`harness@main@ba88369`, `dev@3606290b`)."
    assert extract_citekeys(sample) == ["nejat2026ocma0", "ocma1preprint", "ocma2026repo", "a", "b", "c", "d", "e"]
    keys = {key for _, key, _ in parse_bibtex_entries(BIB_PATH.read_text(encoding="utf-8"))}
    bad = extract_citekeys("[@nejat2026ocma0; @missing_second_key]")
    assert [k for k in bad if k not in keys] == ["missing_second_key"]
