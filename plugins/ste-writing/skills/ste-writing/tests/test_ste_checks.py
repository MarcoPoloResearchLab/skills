"""Check the mechanical document rules and the reference verification."""
from __future__ import annotations

import hashlib
import json
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CHECK_STE = SCRIPTS / "check-ste"
PREPARE_STE_REFERENCE = SCRIPTS / "prepare-ste-reference"


def run_script(script: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(script), *arguments], check=False, capture_output=True, text=True)


class CheckSteTests(unittest.TestCase):
    def test_accepts_short_procedural_and_descriptive_text(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "PRD.md"
            document.write_text(
                "# Product\n\nThe service stores one current contract.\n\n- Validate the request at the API boundary.\n",
                encoding="utf-8",
            )

            result = run_script(CHECK_STE, str(document))

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("producing agent", result.stdout)

    def test_reports_mechanical_rule_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "ISSUES.md"
            document.write_text(
                "# Issues\n\n"
                "- Ensure this procedure contains more than twenty separate words so the checker must report its excessive sentence length now today again.\n"
                "\nThe client shouldn't hide an error; however, it does.\n",
                encoding="utf-8",
            )

            result = run_script(CHECK_STE, "--json", str(document))

            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            rules = {finding["rule"] for finding in payload["findings"]}
            self.assertTrue({"4.2", "5.1", "8.1", "dictionary"}.issubset(rules))
            self.assertTrue(payload["producer_review_required"])

    def test_ignores_fenced_code(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "ARCHITECTURE.md"
            document.write_text("# Architecture\n\n```text\na; b shouldn't ensure\n```\n", encoding="utf-8")

            result = run_script(CHECK_STE, str(document))

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_ignores_source_controlled_inline_literals(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "API.md"
            document.write_text(
                "# API\n\nUse `a; b shouldn't ensure` and show \"it shouldn't; however\" exactly.\n",
                encoding="utf-8",
            )

            result = run_script(CHECK_STE, str(document))

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_checks_table_cells_as_separate_descriptions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "PRD.md"
            document.write_text(
                "# Requirements\n\n"
                "| Name | Description |\n"
                "| --- | --- |\n"
                "| Contract | The API has one current schema. |\n"
                "| Client | The client uses that schema. |\n",
                encoding="utf-8",
            )

            result = run_script(CHECK_STE, str(document))

            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_distinguishes_a_property_from_a_perfect_verb(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "ARCHITECTURE.md"
            document.write_text(
                "# Architecture\n\nThe client has red text. The client has created one file.\n",
                encoding="utf-8",
            )

            result = run_script(CHECK_STE, "--json", str(document))

            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            perfect_findings = [finding for finding in payload["findings"] if finding["rule"] == "3.4"]
            self.assertEqual(len(perfect_findings), 1)

    def test_reports_common_part_of_speech_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            document = Path(temporary_directory) / "PRD.md"
            document.write_text(
                "# Release\n\nThe release is complete.\n\n- Test the service.\n- Follow the runbook.\n",
                encoding="utf-8",
            )

            result = run_script(CHECK_STE, "--json", str(document))

            self.assertEqual(result.returncode, 1)
            messages = {finding["message"] for finding in json.loads(result.stdout)["findings"]}
            self.assertIn("Use 'completed'.", messages)
            self.assertIn("Use 'do a test of'.", messages)
            self.assertIn("Use 'obey'.", messages)


class SteReferenceTests(unittest.TestCase):
    def test_verifies_a_pinned_pdf_and_assigns_review_to_the_producer(self) -> None:
        namespace = runpy.run_path(str(PREPARE_STE_REFERENCE))
        verify_reference = namespace["verify_reference"]
        reference_payload = namespace["reference_payload"]
        fixture = b"%PDF-1.7\nASD-STE100 test fixture\n"
        expected_digest = hashlib.sha256(fixture).hexdigest()
        verify_reference.__globals__["EXPECTED_SHA256"] = expected_digest

        with tempfile.TemporaryDirectory() as temporary_directory:
            reference = Path(temporary_directory) / "ASD-STE100_ISSUE9.pdf"
            reference.write_bytes(fixture)

            digest = verify_reference(reference)
            payload = reference_payload(reference, digest)

            self.assertEqual(digest, expected_digest)
            self.assertEqual(payload["dictionary_part"], 2)
            self.assertEqual(payload["writing_rules_part"], 1)
            self.assertTrue(payload["producer_review_required"])

    def test_rejects_a_non_pdf_reference(self) -> None:
        namespace = runpy.run_path(str(PREPARE_STE_REFERENCE))
        verify_reference = namespace["verify_reference"]
        reference_error = namespace["ReferenceError"]

        with tempfile.TemporaryDirectory() as temporary_directory:
            reference = Path(temporary_directory) / "ASD-STE100_ISSUE9.pdf"
            reference.write_text("not a pdf", encoding="utf-8")

            with self.assertRaises(reference_error):
                verify_reference(reference)
