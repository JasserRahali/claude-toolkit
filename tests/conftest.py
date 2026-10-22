import shutil
from pathlib import Path

import pytest


@pytest.fixture
def resources_root(tmp_path: Path) -> Path:
    dest = tmp_path / "root"
    shutil.copytree(Path(__file__).parent / "fixtures", dest)
    return dest
