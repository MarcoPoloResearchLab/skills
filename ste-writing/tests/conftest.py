"""Keep the terminology of the caller's repository out of the tests."""
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def empty_working_directory(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path_factory.mktemp("working-directory")
    monkeypatch.chdir(directory)
    return directory
