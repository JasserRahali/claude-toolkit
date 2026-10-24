from pathlib import Path

import pytest

from claude_toolkit.cli import main
from claude_toolkit.fiche import Fiche, FicheError
from claude_toolkit.situations import Situation, charger_situations, grouper, situations_inconnues

RACINE_PROJET = Path(__file__).resolve().parent.parent


def fiche(id, situations=None, meilleur=None, statut="garde", favori=False, mot=""):
    return Fiche(
        id=id,
        nom=id,
        type="skill",
        quand="x",
        statut=statut,
        situations=situations or [],
        meilleur=meilleur or [],
        favori=favori,
        mot=mot,
    )


def test_charger_situations_ordre():
    situations = charger_situations(RACINE_PROJET)
    assert [s.id for s in situations] == ["debug", "feature", "review", "frontend-area", "mission", "insta", "creer", "comprendre"]
    feature = next(s for s in situations if s.id == "feature")
    assert feature.titre["en"] == "Build a feature"


def test_charger_situations_absent(tmp_path):
    assert charger_situations(tmp_path) == []


def test_charger_situations_entree_malformee_leve_ficheerror(tmp_path):
    (tmp_path / "situations.yaml").write_text(
        "- id: debug\n  emoji: \"🐛\"\n", encoding="utf-8"
    )
    with pytest.raises(FicheError, match="titre"):
        charger_situations(tmp_path)


def test_grouper_meilleur_et_exclusions():
    situations = [Situation(id="debug", emoji="🐛", titre={"fr": "Debug", "en": "Debug"}, sous={"fr": "", "en": ""})]
    a = fiche("a", situations=["debug"], meilleur=["debug"], favori=True)
    b = fiche("b", situations=["debug"])
    c = fiche("c", situations=["debug"], statut="ecarte")
    d = fiche("d", situations=["debug"], statut="a-completer", mot="MOT")
    groupes = grouper([a, b, c, d], situations)
    assert len(groupes) == 1
    groupe = groupes[0]
    assert groupe.meilleur.id == "a"
    assert [f.id for f in groupe.autres] == ["b"]
    assert groupe.nb == 2


def test_grouper_sans_meilleur():
    situations = [Situation(id="debug", emoji="🐛", titre={"fr": "Debug", "en": "Debug"}, sous={"fr": "", "en": ""})]
    a = fiche("a", situations=["debug"])
    b = fiche("b", situations=["debug"])
    groupes = grouper([a, b], situations)
    groupe = groupes[0]
    assert groupe.meilleur is None
    assert {f.id for f in groupe.autres} == {"a", "b"}
    assert groupe.nb == 2


def test_situation_inconnue_signalee(resources_root, capsys):
    situations = [Situation(id="debug", emoji="🐛", titre={"fr": "Debug", "en": "Debug"}, sous={"fr": "", "en": ""})]
    x = fiche("x", situations=["debgu"])
    assert situations_inconnues([x], situations) == [("x", "debgu")]

    dossier = resources_root / "resources" / "x"
    dossier.mkdir()
    (dossier / "fiche.md").write_text(
        "---\nnom: X\ntype: skill\nquand: x\nstatut: garde\nsituations: [debgu]\n---\n", encoding="utf-8"
    )
    (resources_root / "situations.yaml").write_text(
        "- id: debug\n  emoji: \"🐛\"\n  titre: {fr: Debug, en: Debug}\n  sous: {fr: '', en: ''}\n",
        encoding="utf-8",
    )
    assert main(["--root", str(resources_root), "check"]) == 1
    assert "situation inconnue « debgu »" in capsys.readouterr().out


def test_cli_check_situations_yaml_malformee_erreur_lisible(resources_root, capsys):
    (resources_root / "situations.yaml").write_text(
        "- id: debug\n  emoji: \"🐛\"\n", encoding="utf-8"
    )
    assert main(["--root", str(resources_root), "check"]) == 1
    sortie = capsys.readouterr().out
    assert "titre" in sortie
    assert "Traceback" not in sortie
