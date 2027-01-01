"""Protect the publication boundary of the skills that came from the private collection."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "plugins/mprlab/skills"
SERVICE_SKILLS = ("mediaops-mcp", "mpr-integration", "namesignal", "ste-writing")
PUBLIC_CONTRACTS = {"ledger.md", "llm-proxy.md", "mpr-ui.md", "pingwin.md", "tauth.md"}
PRIVATE_REFERENCES = re.compile(
    r"/Users/|/tmp/smith|MarcoPoloResearchLab/(Smith|NameSignal|MediaOps|CreativeDirector)\b"
    r"|docs/integrations/mcp\.md|mediaops-mcp-spec|mirror_(status|search|sanity)|BrightData|Bright Data"
    r"|contracts/(crawler|scraper|billing|dictator)\.md"
    r"|mprlab-governor|MPRLAB_GOVERNOR"
)


def tracked_files(directory: Path) -> dict[str, bytes]:
    """Return the publishable files below a skill directory."""
    output = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", str(directory)],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    paths = [ROOT / name for name in output.split("\0") if name]
    return {str(path.relative_to(directory)): path.read_bytes() for path in paths if path.is_file()}


@pytest.mark.parametrize("skill", SERVICE_SKILLS)
def test_service_skill_contains_no_private_reference(skill: str) -> None:
    files = tracked_files(ROOT / skill)
    assert "SKILL.md" in files
    for name, content in files.items():
        match = PRIVATE_REFERENCES.search(content.decode("utf-8"))
        assert match is None, f"{skill}/{name}: {match.group()}"


@pytest.mark.parametrize("skill", SERVICE_SKILLS)
def test_plugin_bundle_matches_source(skill: str) -> None:
    source = tracked_files(ROOT / skill)
    assert source
    assert tracked_files(BUNDLE / skill) == source
    assert tracked_files(ROOT / "plugins" / skill / "skills" / skill) == source


def test_marketplaces_offer_the_collection_and_each_product() -> None:
    codex = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
    claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    expected = {"mprlab", *SERVICE_SKILLS}
    for marketplace in (codex, claude):
        assert marketplace["name"] == "mprlab"
        assert {plugin["name"] for plugin in marketplace["plugins"]} == expected
    for plugin in codex["plugins"]:
        package = ROOT / plugin["source"]["path"]
        assert json.loads((package / ".codex-plugin/plugin.json").read_text())["name"] == plugin["name"]
        assert list((package / "skills").glob("*/SKILL.md"))
    for plugin in claude["plugins"]:
        skills = plugin.get("skills", ["."])
        assert all((ROOT / plugin["source"] / skill / "SKILL.md").is_file() for skill in skills)


def test_claude_collection_matches_the_deployment_headers() -> None:
    claude = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    offered = {skill.removeprefix("./") for skill in claude["plugins"][0]["skills"]}
    permitted = set()
    for document in ROOT.glob("*/SKILL.md"):
        deployment = yaml.safe_load(document.read_text().split("---\n")[1])["deployment"]
        included = {"all", "*", "claude"} & set(deployment.get("include", []))
        if included or ("exclude" in deployment and "claude" not in deployment["exclude"]):
            permitted.add(document.parent.name)
    assert offered == permitted


def test_only_service_skills_use_the_apache_license() -> None:
    for document in ROOT.glob("*/SKILL.md"):
        directory = document.parent
        declared = yaml.safe_load(document.read_text().split("---\n")[1]).get("license")
        if directory.name not in SERVICE_SKILLS:
            assert declared != "Apache-2.0", directory.name
            continue
        assert declared == "Apache-2.0"
        assert "Apache License\n" in (directory / "LICENSE").read_text()
        assert "Copyright 2026 Marco Polo Research Lab LLC" in (directory / "NOTICE").read_text()
        assert directory.name in (ROOT / "NOTICE").read_text()
        manifest = json.loads((ROOT / "plugins" / directory.name / ".codex-plugin/plugin.json").read_text())
        assert manifest["license"] == "Apache-2.0"


def test_no_document_names_the_previous_repository() -> None:
    previous = re.compile(rb"tyemirov/(Smith|agentSkills)|plugins/tyemirov/|`tyemirov:")
    for name, content in tracked_files(ROOT).items():
        if name.startswith(("evidence/", ".mprlab/", "CHANGELOG.md")) or name == "tests/test_service_skills.py":
            continue
        assert not previous.search(content), name


def test_integration_publishes_only_service_contracts() -> None:
    contracts = ROOT / "mpr-integration/references/contracts"
    assert {path.name for path in contracts.glob("*.md")} == PUBLIC_CONTRACTS


@pytest.mark.parametrize("skill", SERVICE_SKILLS)
def test_local_links_resolve(skill: str) -> None:
    for name, content in tracked_files(ROOT / skill).items():
        if not name.endswith(".md"):
            continue
        for target in re.findall(r"\]\((?!https?://|#|mailto:)([^)#]+)", content.decode("utf-8")):
            assert ((ROOT / skill / name).parent / target).exists(), f"{skill}/{name}: {target}"


@pytest.mark.parametrize("skill", SERVICE_SKILLS)
def test_installer_links_service_skill(tmp_path: Path, skill: str) -> None:
    commands = tmp_path / "commands"
    commands.mkdir()
    (commands / "codex").symlink_to("/usr/bin/true")
    result = subprocess.run(
        [str(ROOT / "install-skills"), "--target", "codex", "--codex-home", str(tmp_path / "profile"),
         "--bin-dir", str(tmp_path / "bin"), "--skill", skill],
        env={**os.environ, "PATH": str(commands) + os.pathsep + os.environ["PATH"]},
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "profile/skills" / skill).resolve() == ROOT / skill
