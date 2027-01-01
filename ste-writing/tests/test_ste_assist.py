from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from test_ste_workflow import reference_cache, ste_command


END = "<STE_END>"


def assist(cache: Path, document: Path, replies: list[str], *options: str) -> tuple[int, list[dict]]:
    messages = "".join(json.dumps({"id": f"1:{index}", "text": reply}) + "\n" for index, reply in enumerate(replies, 1))
    result = subprocess.run(ste_command(cache, "assist", str(document), *options), input=messages, capture_output=True, text=True)
    assert result.stdout, result.stderr
    return result.returncode, [json.loads(line) for line in result.stdout.splitlines()]


def test_assist_applies_one_passage_and_preserves_markdown(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("# Guide\n\n- Ensure the file stays unchanged with `--dry-run`.\n\n```sh\nensure --example\n```\n")
    code, events = assist(reference_cache, document, [f"Make sure the file stays unchanged with [[L0]].\n{END}"], "--apply")
    assert code == 0, events
    assert document.read_text() == "# Guide\n\n- Make sure the file stays unchanged with `--dry-run`.\n\n```sh\nensure --example\n```\n"
    request = next(event for event in events if event["type"] == "request")
    assert "[[L0]]" in request["passage"]
    assert request["findings"]
    assert len(request["prompt"]) < 6000
    assert events[-1]["review_completed"] is False


def test_assist_preview_keeps_source_unchanged(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("Ensure the file exists.\n")
    code, events = assist(reference_cache, document, [f"Make sure the file exists.\n{END}"])
    assert code == 0, events
    assert document.read_text() == "Ensure the file exists.\n"
    assert events[-1]["passages"][0]["status"] == "proposed"


def test_assist_protects_plain_identifiers_paths_and_quoted_source(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text('Ensure api_base_url uses src/config.py and “Exact Text”.\n')
    code, events = assist(reference_cache, document, [f"Make sure [[L0]] uses [[L1]] and [[L2]].\n{END}"], "--apply")
    assert code == 0, events
    assert document.read_text() == 'Make sure api_base_url uses src/config.py and “Exact Text”.\n'


@pytest.mark.parametrize("filename", ["settings.json", "config.test.yml", "app-config.toml", "config_file.json", "README.md", ".env"])
def test_assist_protects_single_component_filenames(tmp_path: Path, reference_cache: Path, filename: str) -> None:
    document = tmp_path / "README.md"
    document.write_text(f"Ensure {filename} exists.\n")
    code, events = assist(reference_cache, document, [f"Make sure [[L0]] exists.\n{END}"], "--apply")
    assert code == 0, events
    assert events[0]["passage"] == "Ensure [[L0]] exists."
    assert document.read_text() == f"Make sure {filename} exists.\n"


@pytest.mark.parametrize("addition", [
    "\n\n```sh\nrun-command\n```",
    "\n\n    run-command",
    "\n\n<div>extra content</div>",
    " <span>extra content</span>",
    "\n\n> Extra content.",
    "\n\n---",
    "\n\n[hidden]: https://example.com",
    " `run-command`",
    " ![extra](https://example.com/image.png)",
])
def test_assist_rejects_nonprose_response_additions(tmp_path: Path, reference_cache: Path, addition: str) -> None:
    document = tmp_path / "README.md"
    source = "Ensure the file exists.\n"
    document.write_text(source)
    code, events = assist(reference_cache, document, [f"Make sure the file exists.{addition}\n{END}"], "--apply")
    assert code == 1, events
    assert events[-1]["passages"][0]["reasons"] == ["structure_changed"]
    assert document.read_text() == source


def test_reference_preparation_rejects_a_cache_inside_the_selected_repo(tmp_path: Path, reference_cache: Path) -> None:
    result = subprocess.run(ste_command(reference_cache, "prepare", "--repo", str(tmp_path)), capture_output=True, text=True)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "error"
    assert not (reference_cache / "reference-text.json").exists()


@pytest.mark.parametrize(("source", "reply", "reason"), [
    ("Ensure settings.json exists.", "Make sure configuration.json exists.", "protected_content_changed"),
    ("Ensure `API_BASE_URL` stays unchanged.", "Make sure API_BASE_URL stays unchanged.", "protected_content_changed"),
    ("Ensure the count is 2.", "Make sure the count is 3.", "numbers_changed"),
    ("Ensure the file does not change.", "Make sure the file changes.", "negation_changed"),
    ("The client should use the quiet mode.", "The client must use the quiet mode.", "obligation_changed"),
    ("Should the service fail, stop operation.", "The service must fail before operation stops.", "conditions_changed"),
])
def test_assist_preserves_meaning_boundaries(tmp_path: Path, reference_cache: Path, source: str, reply: str, reason: str) -> None:
    document = tmp_path / "README.md"
    document.write_text(source + "\n")
    code, events = assist(reference_cache, document, [reply + "\n" + END], "--apply")
    assert code == 1, events
    assert document.read_text() == source + "\n"
    assert reason in events[-1]["passages"][0]["reasons"]


def test_assist_stops_repeated_findings(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("Ensure the file exists.\n")
    code, events = assist(reference_cache, document, [f"Ensure the file is present.\n{END}"], "--apply")
    assert code == 1
    assert len([event for event in events if event["type"] == "request"]) == 1
    assert events[-1]["passages"][0]["status"] == "repeated_findings"


def test_assist_bounds_the_correction_loop(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("Ensure the file exists.\n")
    code, events = assist(reference_cache, document, [f"However, the file exists.\n{END}", f"The client has created the file.\n{END}"], "--apply", "--max-rounds", "2")
    assert code == 1
    assert len([event for event in events if event["type"] == "request"]) == 2
    assert events[-1]["passages"][0]["status"] == "attempt_limit"
    assert document.read_text() == "Ensure the file exists.\n"


@pytest.mark.parametrize("reply", ["", "Make sure the file exists."])
def test_assist_rejects_empty_or_truncated_output(tmp_path: Path, reference_cache: Path, reply: str) -> None:
    document = tmp_path / "README.md"
    document.write_text("Ensure the file exists.\n")
    code, events = assist(reference_cache, document, [reply, reply], "--apply")
    assert code == 1
    assert events[-1]["passages"][0]["status"] == "incomplete_output"
    assert document.read_text() == "Ensure the file exists.\n"


def test_assist_detects_concurrent_source_changes(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    document.write_text("Ensure the file exists.\n")
    process = subprocess.Popen(ste_command(reference_cache, "assist", str(document), "--apply"), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert process.stdout and process.stdin
    request = json.loads(process.stdout.readline())
    assert request["type"] == "request"
    document.write_text("Preserve this concurrent edit.\n")
    output, error = process.communicate(json.dumps({"id": request["id"], "text": f"Make sure the file exists.\n{END}"}) + "\n")
    assert process.returncode == 1, error
    report = json.loads(output.splitlines()[-1])
    assert report["status"] == "source_conflict"
    assert all(item["status"] != "applied" for item in report["passages"])
    assert document.read_text() == "Preserve this concurrent edit.\n"


def test_assist_reports_unsupported_spans_without_rewriting_them(tmp_path: Path, reference_cache: Path) -> None:
    document = tmp_path / "README.md"
    original = "| Name | Description |\n| --- | --- |\n| API | Ensure the file exists. |\n"
    document.write_text(original)
    code, events = assist(reference_cache, document, [], "--apply")
    assert code == 1
    assert events[-1]["passages"][0]["status"] == "manual_source_span"
    assert document.read_text() == original
