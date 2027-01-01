# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown-it-py==4.2.0", "pypdf[crypto]==6.21.4"]
# ///
"""Prepare, search, and review Simplified Technical English through one CLI."""
from __future__ import annotations

import argparse
import json
import re
import runpy
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from pypdf.errors import PyPdfError

from ste_reference import PREPARE, Reference, prepare


CHECK = runpy.run_path(str(Path(__file__).with_name("check-ste")))
TERMINOLOGY_PATH = Path(".mprlab/TERMINOLOGY.md")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def git(repo: Path, *arguments: str) -> bytes:
    result = subprocess.run(["git", "-C", str(repo), *arguments], capture_output=True)
    if result.returncode:
        raise ValueError(f"Cannot inspect changed prose: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def changed_ranges(repo: Path, base: str) -> dict[Path, list[tuple[int, int]]]:
    names = git(repo, "diff", "--name-only", "-z", "--no-ext-diff", "--no-renames", base, "--", "*.md").split(b"\0")
    untracked = git(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", "*.md").split(b"\0")
    result: dict[Path, list[tuple[int, int]]] = {}
    new_paths = {name for name in untracked if name}
    for name in sorted(set(names + untracked) - {b""}):
        relative = Path(name.decode("utf-8"))
        if relative.name.endswith("-PLAN.md") and relative.parent == Path(".mprlab"):
            continue
        path = (repo / relative).resolve()
        if not path.is_relative_to(repo) or not path.is_file():
            continue
        if name in new_paths:
            result[path] = [(1, max(1, len(path.read_text(encoding="utf-8").splitlines())))]
            continue
        diff = git(repo, "diff", "--unified=0", "--no-ext-diff", "--no-renames", base, "--", str(relative)).decode("utf-8")
        ranges: list[tuple[int, int]] = []
        for line in diff.splitlines():
            if match := HUNK.match(line):
                start = max(1, int(match[1]))
                count = int(match[2]) if match[2] is not None else 1
                ranges.append((start, start + max(count, 1) - 1))
        result[path] = ranges
    return result


def terminology(repo: Path) -> list[dict[str, str]]:
    path = repo / TERMINOLOGY_PATH
    if not path.exists():
        return []
    kind = "noun"
    terms: list[dict[str, str]] = []
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        if in_fence:
            continue
        if line.startswith("#"):
            kind = "verb" if "verbs" in line.lower() else "noun"
        if match := re.match(r"^- `([^`]+)`: (.+)$", line):
            terms.append({"term": match[1], "part_of_speech": kind, "definition": match[2]})
    return terms


def verified_reference(args: argparse.Namespace) -> Reference:
    cache_dir = (args.cache_dir or PREPARE["default_cache_dir"]()).expanduser().resolve()
    if cache_dir.is_relative_to(args.repo.resolve()):
        raise ValueError("Keep the STE reference cache outside the selected repository.")
    return prepare(cache_dir)


def review(args: argparse.Namespace) -> tuple[dict, int]:
    repo = args.repo.resolve()
    sections = CHECK["section_modes"](args.section_mode)
    if args.changed:
        ranges = changed_ranges(repo, args.base)
        if args.paths:
            selected_paths = set(CHECK["markdown_paths"]([repo / path for path in args.paths]))
            ranges = {path: selected for path, selected in ranges.items() if path in selected_paths}
    elif args.paths:
        ranges = {path: None for path in CHECK["markdown_paths"]([repo / path for path in args.paths])}
    else:
        raise ValueError("Select Markdown paths or --changed.")
    units = [(path, unit) for path, selected in ranges.items() for unit in CHECK["markdown_units"](path.read_text(encoding="utf-8"), args.mode, sections) if selected is None or any(unit.line <= end and unit.end_line >= start for start, end in selected)]
    payload: dict = {"status": "no_changed_prose" if args.changed else "no_prose", "scope": "changed_blocks" if args.changed else "documents", "files": [], "units": [], "findings": [], "producer_review_required": True, "review_completed": False}
    if not units:
        return payload, 0 if args.changed else 2
    reference = verified_reference(args)
    terms = terminology(repo)
    findings = [asdict(finding) for path, unit in units for finding in CHECK["unit_findings"](path, unit)]
    words: set[str] = set()
    for _, unit in units:
        text = CHECK["mask_counted_elements"](unit.text)
        for term in sorted(terms, key=lambda item: len(item["term"]), reverse=True):
            text = re.sub(r"(?<!\w)" + re.escape(term["term"]) + r"(?!\w)", " ", text)
        words.update(word.casefold() for word in re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text) if word != "ITEM")
    index: dict[str, list[dict]] = {}
    for entry in reference.entries():
        for form in entry["forms"]:
            index.setdefault(form, []).append(entry)
    dictionary_review = [{"word": word, "matches": [{key: entry[key] for key in ("term", "part_of_speech", "approved", "pdf_page", "page_label")} for entry in index.get(word, [])], "meaning_review_required": True} for word in sorted(words)]
    payload.update(status="findings" if findings else "mechanical_checks_passed", files=sorted({str(path) for path, _ in units}), units=[{"path": str(path), **asdict(unit)} for path, unit in units], findings=findings, source=reference.source, terminology=terms, dictionary_review=dictionary_review, remaining_review=["Verify facts, obligation, conditions, and technical meaning.", "Review each word's meaning and part of speech. Use lookup for dictionary context.", "Review applicable Part 1 rules. A mechanical pass does not certify STE compliance."])
    return payload, 1 if findings else 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    for name in ("prepare", "lookup", "review", "assist"):
        command = commands.add_parser(name)
        command.add_argument("--json", action="store_true")
        command.add_argument("--cache-dir", type=Path)
        command.add_argument("--repo", type=Path, default=Path.cwd())
        if name == "lookup":
            command.add_argument("query")
            command.add_argument("--kind", choices=("word", "rule"), default="word")
        elif name in {"review", "assist"}:
            command.add_argument("paths", nargs="*", type=Path)
            command.add_argument("--changed", action="store_true")
            command.add_argument("--base", default="HEAD", help="Compare the current checkout, including staged changes, with this Git revision.")
            command.add_argument("--mode", choices=("mixed", "procedure", "description"), default="mixed")
            command.add_argument("--section-mode", action="append", default=[], metavar="HEADING=MODE")
            if name == "assist":
                command.add_argument("--apply", action="store_true", help="Apply accepted passage corrections. Without this flag, return proposals.")
                command.add_argument("--max-rounds", type=int, default=2)
                command.add_argument("--max-passages", type=int, default=20)
    return root


def main(arguments: list[str] | None = None) -> int:
    args = parser().parse_args(arguments)
    if args.command == "assist":
        from ste_assist import run
        return run(args, review, CHECK, prepare)
    try:
        if args.command == "review":
            payload, code = review(args)
        else:
            reference = verified_reference(args)
            payload = {"source": reference.source, "producer_review_required": True}
            code = 0
            if args.command == "lookup":
                if args.kind == "rule" and not re.fullmatch(r"[1-9]\.[0-9]+", args.query):
                    raise ValueError("Use a rule identifier such as 6.6.")
                matches = reference.lookup(args.query, args.kind)
                payload.update(query=args.query, kind=args.kind, matches=matches, status="matched" if matches else "not_found")
                code = 0 if matches else 1
            else:
                payload.update(status="prepared", pdf_pages=len(reference.pages))
    except (OSError, ValueError, PyPdfError, PREPARE["ReferenceError"]) as error:
        payload, code = {"status": "error", "error": str(error), "review_completed": False}, 2
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(payload["status"])
        if "error" in payload:
            print(payload["error"])
        for item in payload.get("findings", []):
            print(f"{item['path']}:{item['line']}: {item['rule']}: {item['message']}")
        for item in payload.get("matches", []):
            print(f"PDF page {item['pdf_page']} ({item['page_label']}):\n{item['text']}")
        if code != 2:
            print("The producing agent must complete the language review. This result does not certify STE compliance.")
    return code


if __name__ == "__main__":
    sys.exit(main())
