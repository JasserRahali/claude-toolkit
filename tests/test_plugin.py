import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def test_plugin_json_valide():
    data = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert data["name"] == "claude-toolkit"
    assert (ROOT / data["skills"]).is_dir()


def test_skills_conformes():
    skills = list((ROOT / "skills").glob("*/SKILL.md"))
    assert skills
    for path in skills:
        text = path.read_text(encoding="utf-8")
        assert text.startswith("---\n")
        meta = yaml.safe_load(text.split("---\n")[1])
        name = meta["name"]
        assert name == path.parent.name
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64
        desc = meta["description"].strip()
        assert 0 < len(desc) <= 1024
        assert "Use when" in desc
