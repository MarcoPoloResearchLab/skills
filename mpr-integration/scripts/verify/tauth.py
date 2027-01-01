#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML==6.0.3"]
# ///
"""Verify the TAuth shared-shell fixture against the selected profile."""

from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from pathlib import Path
from typing import NoReturn

import yaml


MPR_UI_LATEST_ASSETS = (
    "https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui.css",
    "https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui-config.js",
    "https://cdn.jsdelivr.net/gh/MarcoPoloResearchLab/mpr-ui@latest/mpr-ui.js",
)
MPRLAB_CDN_NON_LATEST_PATTERN = re.compile(
    r"cdn\.jsdelivr\.net/gh/MarcoPoloResearchLab/[A-Za-z0-9._-]+(?=@|/|$)(?!@latest(?:[/?#]|$))"
)



class FixtureLoader(yaml.SafeLoader):
    """Reject duplicate keys before the fixture configuration comparison."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate fixture configuration key")
        return super().construct_mapping(node, deep=deep)


def fail(message: str) -> NoReturn:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def env_path(name: str) -> Path:
    value = os.environ.get(name)
    if not value:
        fail(f"{name} is required")
    return Path(value)


def load_profile(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def line_matches(path: Path, pattern: re.Pattern[str]) -> list[tuple[int, str]]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="utf-8", errors="ignore")
    return [(index, line) for index, line in enumerate(text.splitlines(), start=1) if pattern.search(line)]


def require_contains(path: Path, needle: str) -> None:
    if not path.is_file():
        fail(f"missing required file: {path}")
    pattern = re.compile(re.escape(needle))
    matches = line_matches(path, pattern)
    if not matches:
        fail(f"missing expected text in {path}: {needle}")
    for line_number, line in matches:
        print(f"{path}:{line_number}:{line}")


def find_regex(root: Path, pattern: re.Pattern[str]) -> list[tuple[Path, int, str]]:
    matches: list[tuple[Path, int, str]] = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        if ".git" in path.parts:
            continue
        for line_number, line in line_matches(path, pattern):
            matches.append((path, line_number, line))
    return matches


def reject_regex(root: Path, pattern: re.Pattern[str], message: str) -> None:
    matches = find_regex(root, pattern)
    if not matches:
        return
    for path, line_number, line in matches:
        print(f"{path}:{line_number}:{line}", file=sys.stderr)
    fail(message)


def main() -> int:
    workdir = env_path("MPR_INTEGRATION_WORKDIR")
    profile_file = env_path("MPR_INTEGRATION_PROFILE_FILE")
    profile = load_profile(profile_file)
    tauth = profile["tauth"]
    mpr_ui = profile["mpr_ui"]

    config_file = workdir / "config-ui.yaml"
    index_file = workdir / "index.html"

    expected_config = {
        "environments": [{
            "description": "local",
            "origins": [profile["app"]["public_origin"]],
            "auth": {
                "tauthUrl": tauth["browser_api_url"],
                "tenantId": tauth["tenant_id"],
                "logoutPath": tauth["logout_path"],
                "sessionPath": tauth["session_path"],
                "providers": {
                    "google": {
                        "enabled": True,
                        "clientId": tauth["google_client_id"],
                        "loginPath": tauth["login_path"],
                        "noncePath": tauth["nonce_path"],
                    },
                    "apple": {"enabled": False},
                    "password": {"enabled": False},
                },
            },
        }],
    }
    try:
        actual_config = yaml.load(config_file.read_text(encoding="utf-8"), Loader=FixtureLoader)
        actual_json = json.dumps(actual_config, sort_keys=True)
    except (OSError, UnicodeError, yaml.YAMLError, ValueError, TypeError) as error:
        fail(f"cannot parse fixture configuration {config_file}: {error}")
    if actual_json != json.dumps(expected_config, sort_keys=True):
        fail("fixture configuration must match the selected profile and current provider map")

    reject_regex(
        workdir,
        re.compile(r"tauth:8443"),
        "found container-internal hostname in browser-facing files",
    )

    require_contains(index_file, f'data-config-url="{mpr_ui["config_url"]}"')
    require_contains(index_file, "mpr-ui-config.js")
    require_contains(index_file, "data-mpr-ui-bundle-src=")
    for latest_asset in MPR_UI_LATEST_ASSETS:
        require_contains(index_file, latest_asset)

    reject_regex(
        workdir,
        MPRLAB_CDN_NON_LATEST_PATTERN,
        "found MPRLab CDN library reference without the literal @latest tag",
    )

    reject_regex(
        index_file.parent,
        re.compile(r"tauth\.js|tauth-login-path|tauth-logout-path|tauth-nonce-path"),
        "found a second browser auth integration path in the fixture",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
