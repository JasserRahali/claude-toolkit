from datetime import date
from pathlib import Path

import pytest

from claude_toolkit.fiche import FicheError, load_fiche, validate_fiche
from claude_toolkit.rangement import Formulaire, id_libre, ranger

AUJ = date(2026, 1, 15)


def _data_dir(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    (d / "tmp").mkdir(parents=True, exist_ok=True)
    return d


def _ecrire(root: Path, id: str, contenu: str) -> None:
    dossier = root / "resources" / id
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "fiche.md").write_text(contenu, encoding="utf-8")


def test_ranger_creation(resources_root, tmp_path):
    f = Formulaire(nom="Mon Skill", situations=["debug"])
    id, chemins = ranger(resources_root, _data_dir(tmp_path), f, AUJ)
    assert id == "mon-skill"
    fiche = load_fiche(resources_root / "resources" / "mon-skill")
    assert validate_fiche(fiche) == []
    assert fiche.statut == "a-tester"
    assert fiche.ajoute_le == AUJ
    assert (resources_root / "resources" / "mon-skill" / "fiche.md") in chemins


def test_ranger_id_unique(resources_root, tmp_path):
    data = _data_dir(tmp_path)
    id1, _ = ranger(resources_root, data, Formulaire(nom="Mon Skill", situations=["debug"]), AUJ)
    contenu1 = (resources_root / "resources" / id1 / "fiche.md").read_text()
    id2, _ = ranger(resources_root, data, Formulaire(nom="Mon Skill", situations=["debug"]), AUJ)
    assert id1 == "mon-skill"
    assert id2 == "mon-skill-2"
    assert (resources_root / "resources" / id1 / "fiche.md").read_text() == contenu1


def test_id_libre(resources_root):
    assert id_libre(resources_root, "Mon Skill") == "mon-skill"
    _ecrire(resources_root, "mon-skill", "---\nnom: x\ntype: outil\nquand: x\nstatut: a-tester\n---\n")
    assert id_libre(resources_root, "Mon Skill") == "mon-skill-2"


def test_meilleur_exclusif(resources_root, tmp_path):
    _ecrire(
        resources_root,
        "fiche-a",
        "---\nnom: Fiche A\ntype: outil\nquand: x\nstatut: garde\n"
        "situations: [debug]\nmeilleur: [debug]\norigine: trouve\n---\n# A\n",
    )
    f = Formulaire(nom="Fiche B", situations=["debug"], meilleur=True)
    id, chemins = ranger(resources_root, _data_dir(tmp_path), f, AUJ)
    a = load_fiche(resources_root / "resources" / "fiche-a")
    assert "debug" not in a.meilleur
    assert (resources_root / "resources" / "fiche-a" / "fiche.md") in chemins
    b = load_fiche(resources_root / "resources" / id)
    assert b.meilleur == ["debug"]


def test_lien_par_dm(resources_root, tmp_path):
    f = Formulaire(nom="Reel sympa", situations=["insta"], lien_par_dm=True, mot="MIGRATE")
    id, _ = ranger(resources_root, _data_dir(tmp_path), f, AUJ)
    fiche = load_fiche(resources_root / "resources" / id)
    assert fiche.statut == "a-completer"
    assert fiche.mot == "MIGRATE"


def test_completer(resources_root, tmp_path):
    _ecrire(
        resources_root,
        "reel-x",
        "---\nnom: Reel X\ntype: outil\nquand: x\nstatut: a-completer\nmot: MIGRATE\n"
        "situations: [insta]\norigine: moi\n"
        "source:\n  - type: reel\n    url: https://www.instagram.com/reel/abc/\n"
        "ajoute_le: 2026-01-01\n---\n# Reel\n",
    )
    f = Formulaire(
        nom="Reel X",
        situations=["insta"],
        url="https://github.com/o/r",
        source_type="github",
        createur="o",
        id_existant="reel-x",
    )
    id, _ = ranger(resources_root, _data_dir(tmp_path), f, AUJ)
    assert id == "reel-x"
    fiche = load_fiche(resources_root / "resources" / "reel-x")
    assert fiche.statut == "a-tester"
    assert fiche.mot == ""
    assert len(fiche.source) == 2
    assert fiche.ajoute_le == date(2026, 1, 1)
    assert fiche.maj_le == AUJ


def test_quand_par_defaut(resources_root, tmp_path):
    f = Formulaire(nom="Sans quand", situations=["review"])
    id, _ = ranger(resources_root, _data_dir(tmp_path), f, AUJ)
    fiche = load_fiche(resources_root / "resources" / id)
    assert fiche.quand == "Relire du code"


def test_pdf_deplace(resources_root, tmp_path):
    data = _data_dir(tmp_path)
    (data / "tmp" / "abc123.pdf").write_bytes(b"%PDF-1.4 test")
    f = Formulaire(nom="Doc PDF", situations=["debug"], source_type="pdf", pdf_temp="abc123.pdf")
    id, chemins = ranger(resources_root, data, f, AUJ)
    cible = resources_root / "resources" / id / "doc-pdf.pdf"
    assert cible.is_file()
    fiche = load_fiche(resources_root / "resources" / id)
    assert "doc-pdf.pdf" in fiche.fichiers
    assert cible in chemins
    assert not (data / "tmp" / "abc123.pdf").exists()


def test_sans_situation_leve(resources_root, tmp_path):
    with pytest.raises(FicheError):
        ranger(resources_root, _data_dir(tmp_path), Formulaire(nom="X", situations=[]), AUJ)
