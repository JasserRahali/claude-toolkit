from datetime import date
from pathlib import Path

from claude_toolkit.fiche import load_fiche, validate_fiche
from claude_toolkit.importer import importer_installes

AUJ = date(2026, 10, 22)


def faux_skill(dossier: Path, name: str, description: str) -> Path:
    dossier.mkdir(parents=True)
    f = dossier / "SKILL.md"
    f.write_text(f'---\nname: {name}\ndescription: "{description}"\n---\n# corps\n', encoding="utf-8")
    return f


def test_cree_fiche_valide(tmp_path):
    skills = tmp_path / "skills"
    faux_skill(skills / "ig-caption", "ig-caption", "Write the Instagram caption. Use when …")
    res = tmp_path / "resources"
    assert importer_installes([skills], res, AUJ) == ["ig-caption"]
    fiche = load_fiche(res / "ig-caption")
    assert validate_fiche(fiche) == []
    assert fiche.quand == "Write the Instagram caption."
    assert fiche.statut == "garde" and fiche.origine == "trouve" and fiche.ajoute_le == AUJ
    assert "Déjà installé" in fiche.note
    assert fiche.source[0].type == "autre"
    assert importer_installes([skills], res, AUJ) == []


def test_description_longue_coupee(tmp_path):
    skills = tmp_path / "skills"
    faux_skill(skills / "long", "long", " ".join(["mot"] * 150))
    res = tmp_path / "resources"
    importer_installes([skills], res, AUJ)
    quand = load_fiche(res / "long").quand
    assert len(quand) <= 200 and quand.endswith("…")


def test_skill_de_plugin_et_nom_bizarre(tmp_path):
    plugins = tmp_path / "installed-plugins"
    faux_skill(plugins / "m" / "p" / "skills" / "x", "My Weird_Skill!", "Fait x.")
    res = tmp_path / "resources"
    assert importer_installes([plugins], res, AUJ) == ["my-weird-skill"]
    assert validate_fiche(load_fiche(res / "my-weird-skill")) == []
