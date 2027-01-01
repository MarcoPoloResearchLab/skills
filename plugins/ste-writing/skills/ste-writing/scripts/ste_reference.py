"""Search the locally verified STE reference without redistributing its text."""
from __future__ import annotations

import hashlib
import json
import re
import runpy
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pypdf
from pypdf import PdfReader


PREPARE = runpy.run_path(str(Path(__file__).with_name("prepare-ste-reference")))
CACHE_FILENAME = "reference-text.json"
ENTRY = re.compile(r"^\s{0,8}([A-Za-z][A-Za-z -]*?)\s+\(([^)]+)\)")
PAGE_LABEL = re.compile(r"\bPage\s+([12]-[A-Za-z0-9-]+)")


@dataclass(frozen=True)
class Reference:
    source: dict[str, object]
    pages: tuple[str, ...]

    def lookup(self, query: str, kind: str = "word") -> list[dict[str, object]]:
        if kind == "word":
            return [entry for entry in self.entries() if query.casefold() in entry["forms"]]
        matches: list[dict[str, object]] = []
        pattern = re.compile(r"^\s*Rule\s+" + re.escape(query) + r"\s+", re.MULTILINE)
        for number, page in enumerate(self.pages, start=1):
            label = PAGE_LABEL.search(page)
            if not label or not label[1].startswith("1-"):
                continue
            for match in pattern.finditer(page):
                excerpt = page[match.start():].strip().split("\n\n", 1)[0]
                matches.append({"pdf_page": number, "page_label": label[1], "text": excerpt[:1800]})
        return matches

    def entries(self) -> list[dict[str, object]]:
        entries: list[dict[str, object]] = []
        for number, page in enumerate(self.pages, start=1):
            label = PAGE_LABEL.search(page)
            if not label or not re.match(r"2-(?:1-[A-Z]|[A-Z]-)", label[1]):
                continue
            lines = page.splitlines()
            starts = [(index, match) for index, line in enumerate(lines) if (match := ENTRY.match(line))]
            for position, (index, match) in enumerate(starts):
                end = starts[position + 1][0] if position + 1 < len(starts) else len(lines)
                block = lines[index:end]
                term = match[1].strip()
                forms = {term.casefold()}
                if term.isupper():
                    for line in block[1:]:
                        form = re.match(r"^\s{0,8}([A-Z]+),?\s*$", line)
                        if form:
                            forms.add(form[1].casefold())
                entries.append({"term": term, "part_of_speech": match[2], "approved": term.isupper(), "forms": sorted(forms), "pdf_page": number, "page_label": label[1], "text": "\n".join(block).strip()[:1800]})
        return entries


def pages_digest(pages: list[str]) -> str:
    return hashlib.sha256(json.dumps(pages, ensure_ascii=False).encode()).hexdigest()


def prepare(cache_dir: Path | None = None) -> Reference:
    """Verify the official PDF, then load or create its local text cache."""
    path, digest = PREPARE["prepare_reference"](cache_dir or PREPARE["default_cache_dir"](), False)
    source = PREPARE["reference_payload"](path, digest)
    cache = path.with_name(CACHE_FILENAME)
    if cache.exists():
        payload = json.loads(cache.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or set(payload) != {"sha256", "extractor", "pages", "text_sha256"}:
            raise ValueError(f"Invalid STE text cache: {cache}. Remove this cache file and run the command again.")
        pages = payload["pages"]
        if not isinstance(pages, list) or not pages or not all(isinstance(page, str) for page in pages) or payload["text_sha256"] != pages_digest(pages):
            raise ValueError(f"Invalid STE text cache: {cache}. Remove this cache file and run the command again.")
        if payload["sha256"] == digest and payload["extractor"] == pypdf.__version__:
            return Reference(source, tuple(pages))
    reader = PdfReader(path)
    pages = [page.extract_text(extraction_mode="layout") for page in reader.pages]
    if not pages or not any(page.strip() for page in pages):
        raise ValueError(f"Cannot extract text from the verified STE reference: {path}")
    payload = {"sha256": digest, "extractor": pypdf.__version__, "pages": pages, "text_sha256": pages_digest(pages)}
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
            temporary = Path(output.name)
            json.dump(payload, output, ensure_ascii=False)
        temporary.replace(cache)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return Reference(source, tuple(pages))
