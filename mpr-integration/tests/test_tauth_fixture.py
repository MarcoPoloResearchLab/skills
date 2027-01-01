"""Exercise the fixture verifier through its public process entry point."""
from __future__ import annotations

import copy
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

PACKAGE = Path(__file__).resolve().parents[1]
FIXTURE = PACKAGE / "assets/fixtures/tauth-site"
PROFILE = PACKAGE / "assets/profiles/example.toml"
VERIFIER = PACKAGE / "scripts/verify/tauth.py"
CURRENT_CONFIG = {
    "environments": [{
        "description": "local",
        "origins": ["http://localhost:8080"],
        "auth": {
            "tauthUrl": "http://localhost:8080",
            "tenantId": "example",
            "logoutPath": "/auth/logout",
            "sessionPath": "/auth/session",
            "providers": {
                "google": {"enabled": True, "clientId": "example-google-client-id", "loginPath": "/auth/google", "noncePath": "/auth/nonce"},
                "apple": {"enabled": False},
                "password": {"enabled": False},
            },
        },
    }],
}


def run_verifier(workdir: Path) -> subprocess.CompletedProcess[str]:
    """Run the selected fixture with the repository profile."""
    environment = dict(os.environ, MPR_INTEGRATION_WORKDIR=str(workdir), MPR_INTEGRATION_PROFILE_FILE=str(PROFILE))
    return subprocess.run([sys.executable, str(VERIFIER)], env=environment, text=True, capture_output=True, timeout=15, check=False)


def test_current_provider_map_passes(tmp_path: Path) -> None:
    shutil.copy(FIXTURE / "index.html", tmp_path / "index.html")
    (tmp_path / "config-ui.yaml").write_text(yaml.safe_dump(CURRENT_CONFIG), encoding="utf-8")
    result = run_verifier(tmp_path)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("defect", ["flat", "missing_session", "disabled_google", "wrong_client", "wrong_origin", "obsolete_key", "numeric_provider_flag", "duplicate_key"])
def test_obsolete_or_mismatched_config_fails(tmp_path: Path, defect: str) -> None:
    shutil.copy(FIXTURE / "index.html", tmp_path / "index.html")
    config = copy.deepcopy(CURRENT_CONFIG)
    auth = config["environments"][0]["auth"]
    if defect == "flat":
        config = {"tauthUrl": "http://localhost:8080", "googleClientId": "example-google-client-id", "tenantId": "example", "loginPath": "/auth/google", "logoutPath": "/auth/logout", "noncePath": "/auth/nonce"}
    elif defect == "missing_session":
        del auth["sessionPath"]
    elif defect == "disabled_google":
        auth["providers"]["google"]["enabled"] = False
    elif defect == "wrong_client":
        auth["providers"]["google"]["clientId"] = "wrong-client"
    elif defect == "wrong_origin":
        config["environments"][0]["origins"] = ["http://localhost:9999"]
    elif defect == "obsolete_key":
        auth["googleClientId"] = "example-google-client-id"
    elif defect == "numeric_provider_flag":
        auth["providers"]["google"]["enabled"] = 1
    config_text = yaml.safe_dump(config)
    if defect == "duplicate_key":
        config_text += config_text
    (tmp_path / "config-ui.yaml").write_text(config_text, encoding="utf-8")
    result = run_verifier(tmp_path)
    assert result.returncode != 0, f"Verifier accepted {defect}"


def test_checked_in_fixture_and_seed(tmp_path: Path) -> None:
    shutil.copytree(FIXTURE, tmp_path, dirs_exist_ok=True)
    assert run_verifier(tmp_path).returncode == 0
    subprocess.run(["git", "apply", str(PACKAGE / "assets/seeds/tauth/wrong-browser-host.patch")], cwd=tmp_path, check=True, capture_output=True)
    assert run_verifier(tmp_path).returncode != 0
    config_path = tmp_path / "config-ui.yaml"
    config_path.write_text(config_path.read_text().replace("http://tauth:8443", "http://localhost:8080"))
    result = run_verifier(tmp_path)
    assert result.returncode == 0, result.stderr
