from claude_toolkit.catalog import Catalog
from claude_toolkit.cli import main
from claude_toolkit.guides import completer_guides, extraire_guide

SKILL = """---
name: demo
description: Une démo.
---
# Demo

Utilise ce skill pour tester.

## Étapes

1. Lance-le.
2. Regarde.
"""


def test_extraire_guide_retire_front_matter_et_titre():
    guide = extraire_guide(SKILL)
    assert guide.startswith("Utilise ce skill pour tester.")
    assert "## Étapes" in guide
    assert "name: demo" not in guide


def test_extraire_guide_coupe_les_longs_textes():
    long_ = "---\nname: x\n---\n" + "\n\n".join(f"Paragraphe {i} " + "mot " * 60 for i in range(40))
    guide = extraire_guide(long_, maxi=1000)
    assert len(guide) < 1200
    assert guide.endswith("…")


def _fiche_importee(root, skill):
    dossier = root / "resources" / "demo"
    dossier.mkdir()
    (dossier / "fiche.md").write_text(
        "---\nnom: demo\ntype: skill\nquand: tester\nstatut: garde\nsituations: [debug]\n"
        f"origine: trouve\nsource:\n  - type: autre\n    url: {skill}\n---\n",
        encoding="utf-8",
    )


def test_completer_guides(resources_root, tmp_path):
    skill = tmp_path / "SKILL.md"
    skill.write_text(SKILL, encoding="utf-8")
    _fiche_importee(resources_root, skill)
    assert completer_guides(Catalog.load(resources_root)) == ["demo"]
    assert "Utilise ce skill" in Catalog.load(resources_root).get("demo").corps
    # Déjà rempli : rien à refaire.
    assert completer_guides(Catalog.load(resources_root)) == []


def test_cli_guides(resources_root, tmp_path, capsys):
    skill = tmp_path / "SKILL.md"
    skill.write_text(SKILL, encoding="utf-8")
    _fiche_importee(resources_root, skill)
    assert main(["--root", str(resources_root), "guides", "--dry-run"]) == 0
    assert "demo" in capsys.readouterr().out
    assert Catalog.load(resources_root).get("demo").corps.strip() == ""
    assert main(["--root", str(resources_root), "guides"]) == 0
    assert "1 guide" in capsys.readouterr().out
