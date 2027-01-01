from __future__ import annotations

import json
import subprocess
import hashlib
from pathlib import Path

import pytest


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def check_document(tmp_path: Path, text: str, *arguments: str) -> tuple[int, dict]:
    document = tmp_path / "document.md"
    document.write_text(text)
    result = subprocess.run(
        [str(SCRIPTS / "check-ste"), "--json", *arguments, str(document)],
        capture_output=True, text=True,
    )
    return result.returncode, json.loads(result.stdout)


@pytest.mark.parametrize(("text", "rule"), [
    ("- " + " ".join(["word"] * 12) + "\n  " + " ".join(["word"] * 12) + ".\n", "5.1"),
    ("The API stores data. " * 7, "6.6"),
    ("The service shouldn’t stop.\n", "4.2"),
    ("# Ensure the service starts\n", "dictionary"),
    ("Use [ensure](https://example.com).\n", "dictionary"),
    ("The service has received the data.\n", "3.4"),
])
def test_reports_markdown_and_language_errors(tmp_path: Path, text: str, rule: str) -> None:
    code, payload = check_document(tmp_path, text)
    assert code == 1
    assert rule in {item["rule"] for item in payload["findings"]}


def test_empty_input_does_not_claim_a_successful_check(tmp_path: Path) -> None:
    result = subprocess.run([str(SCRIPTS / "check-ste"), "--json", str(tmp_path)], capture_output=True, text=True)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "no_documents"


def test_word_suggestion_preserves_recommendations(tmp_path: Path) -> None:
    _, payload = check_document(tmp_path, "The service should use the current schema.\n")
    finding = payload["findings"][0]
    assert finding["requires_meaning_review"] is True
    assert "recommendation" in finding["message"].lower()
    assert "Use 'must'." != finding["message"]


def test_section_modes_control_sentence_limits(tmp_path: Path) -> None:
    text = "## Context\n\n- " + " ".join(["word"] * 21) + ".\n\n## Steps\n\n- " + " ".join(["word"] * 21) + ".\n"
    code, payload = check_document(tmp_path, text, "--section-mode", "Context=description", "--section-mode", "Steps=procedure")
    assert code == 1
    findings = [item for item in payload["findings"] if item["rule"] == "5.1"]
    assert len(findings) == 1
    assert findings[0]["line"] == 7


def test_literal_sentence_punctuation_does_not_hide_long_instructions(tmp_path: Path) -> None:
    text = "- " + " ".join(["word"] * 12) + " `a. b` " + " ".join(["word"] * 12) + ".\n"
    code, payload = check_document(tmp_path, text)
    assert code == 1
    assert "5.1" in {item["rule"] for item in payload["findings"]}


def test_quotes_code_and_link_destinations_remain_literals(tmp_path: Path) -> None:
    code, payload = check_document(tmp_path, 'Use `ensure; should` and "should; however" exactly.\n\n[The API](https://example.com/ensure) stores data.\n\n```text\nensure; should\n```\n')
    assert code == 0
    assert payload["findings"] == []


def test_compound_heading_is_not_an_instruction_verb(tmp_path: Path) -> None:
    code, payload = check_document(tmp_path, "## Test-Driven Development\n")
    assert code == 0
    assert payload["findings"] == []


def test_labeled_fields_are_distinct_from_list_titles(tmp_path: Path) -> None:
    text = "- [ ] [M400R] (P2) Backlog hygiene and archive\n  Goal:\n  Keep the issue tracker reliable, readable, and focused on active work while preserving resolved history in the appropriate archive.\n"
    code, payload = check_document(tmp_path, text)
    assert code == 0
    assert payload["findings"] == []


def test_empty_model_output_does_not_pass_review(tmp_path: Path) -> None:
    document = tmp_path / "response.md"
    document.write_text("")
    result = subprocess.run(["uv", "run", "--script", str(SCRIPTS / "ste.py"), "review", str(document), "--json"], capture_output=True, text=True)
    assert result.returncode == 2
    payload = json.loads(result.stdout)
    assert payload["status"] == "no_prose"
    assert payload["review_completed"] is False


def test_review_keeps_reference_cache_outside_the_repository(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("The API stores data.\n")
    result = run_ste(reference_cache, "review", "README.md", "--repo", str(tmp_path))
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "error"
    assert not (reference_cache / "reference-text.json").exists()


def git(repo: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(repo), *arguments], check=True, capture_output=True)


@pytest.fixture
def reference_cache(tmp_path: Path) -> Path:
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject

    cache = tmp_path / "reference"
    cache.mkdir()
    writer = PdfWriter()
    for lines in [
        ["Part 1 - Writing rules", "Rule 6.6 Keep a paragraph to six sentences.", "Page 1-6-1"],
        ["Part 2 - Dictionary", "should (v)          MUST (v), IF (conj)", "STORE (v)           Put data in storage.", "Page 2-S-1"],
    ]:
        page = writer.add_blank_page(width=612, height=792)
        page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Courier")})})})
        stream = DecodedStreamObject()
        stream.set_data(("BT /F1 12 Tf 40 740 Td 18 TL " + " ".join(f"({line}) Tj T*".replace("(v)", "\\(v\\)").replace("(conj)", "\\(conj\\)") for line in lines) + " ET").encode())
        page[NameObject("/Contents")] = stream
    with (cache / "ASD-STE100_ISSUE9.pdf").open("wb") as output:
        writer.write(output)
    return cache


def ste_command(cache: Path, *arguments: str) -> list[str]:
    digest = hashlib.sha256((cache / "ASD-STE100_ISSUE9.pdf").read_bytes()).hexdigest()
    # Inject only the official-reference identity at the external PDF boundary.
    driver = "import sys; sys.path.insert(0, sys.argv[1]); import ste_reference; ste_reference.PREPARE['verify_reference'].__globals__['EXPECTED_SHA256'] = sys.argv[2]; import ste; sys.exit(ste.main(sys.argv[3:]))"
    return ["uv", "run", "--with", "markdown-it-py==4.2.0", "--with", "pypdf[crypto]==6.21.4", "python", "-c", driver, str(SCRIPTS), digest, *arguments, "--cache-dir", str(cache), "--json"]


def run_ste(cache: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(ste_command(cache, *arguments), capture_output=True, text=True)


def test_lookup_returns_dictionary_alternatives_and_rule_pages(reference_cache: Path) -> None:
    for arguments, expected in [(("lookup", "should"), "MUST"), (("lookup", "6.6", "--kind", "rule"), "six sentences")]:
        result = run_ste(reference_cache, *arguments)
        assert result.returncode == 0, result.stderr
        payload = json.loads(result.stdout)
        assert expected in payload["matches"][0]["text"]
        assert payload["matches"][0]["pdf_page"] in {1, 2}
        assert payload["source"]["sha256"]
        assert payload["producer_review_required"]
    assert list(reference_cache.glob("*.json")), "Reference text was not cached outside the repository."


def test_review_limits_findings_to_changed_blocks_and_loads_terms(tmp_path: Path, reference_cache: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    document = repo / "README.md"
    document.write_text("# Context\n\nEnsure old text stays out of the review.\n\nThe API stores data.\n")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "-m", "baseline")
    document.write_text(document.read_text().replace("The API stores data.", "The API should store data."))
    (repo / ".mprlab").mkdir()
    (repo / ".mprlab/TERMINOLOGY.md").write_text("## Technical Nouns\n\n- `API`: A public interface.\n")
    (repo / ".mprlab/X123-PLAN.md").write_text("Ensure this temporary plan stays out of the review.\n")
    (repo / "other.md").write_text("Ensure unrelated work stays out of the review.\n")
    result = run_ste(reference_cache, "review", "README.md", "--repo", str(repo), "--changed")
    assert result.returncode == 1, result.stderr
    payload = json.loads(result.stdout)
    assert payload["scope"] == "changed_blocks"
    assert all("old text" not in item["text"] for item in payload["findings"])
    assert all("PLAN.md" not in path for path in payload["files"])
    assert all("other.md" not in path for path in payload["files"])
    assert any(term["term"] == "API" for term in payload["terminology"])
    assert any(item["word"] == "should" and item["matches"] for item in payload["dictionary_review"])
    assert payload["review_completed"] is False


def test_review_reports_reference_failures_as_json(reference_cache: Path, tmp_path: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("The API stores data.\n")
    # A corrupt extracted cache must never be treated as a valid reference.
    result = run_ste(reference_cache, "review", str(document))
    assert result.returncode == 0, result.stderr
    cached = next(reference_cache.glob("*.json"))
    cached.write_text("{broken")
    result = run_ste(reference_cache, "review", str(document))
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "error"


def test_review_reports_no_changed_prose_without_fetching_reference(tmp_path: Path) -> None:
    git(tmp_path, "init")
    git(tmp_path, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "--allow-empty", "-m", "baseline")
    result = subprocess.run(
        ["uv", "run", "--script", str(SCRIPTS / "ste.py"), "review", "--repo", str(tmp_path), "--changed", "--json", "--cache-dir", str(tmp_path / "absent-cache")],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["status"] == "no_changed_prose"
    assert payload["files"] == []
    assert payload["review_completed"] is False
    assert not (tmp_path / "absent-cache").exists()
