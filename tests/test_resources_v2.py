"""Tests de rangement des fiches dans les situations (vrai repo)."""

from pathlib import Path

from claude_toolkit.catalog import Catalog
from claude_toolkit.situations import charger_situations, grouper

RACINE_PROJET = Path(__file__).resolve().parent.parent

TABLE_MEILLEUR = {
    "debug": "systematic-debugging",
    "feature": "brainstorming",
    "review": "requesting-code-review",
    "frontend-area": "npxskillui",
    "mission": "mission-match",
    "insta": "ig-reel",
    "creer": "writing-skills",
    "comprendre": "rea-reverse-engineer-anything",
}


def test_toutes_rangees():
    catalogue = Catalog.load(RACINE_PROJET)
    assert catalogue.erreurs == []

    situations = charger_situations(RACINE_PROJET)
    ids_connus = {s.id for s in situations}
    for fiche in catalogue.fiches:
        assert fiche.situations, f"{fiche.id} n'a aucune situation"
        assert set(fiche.situations) <= ids_connus, f"{fiche.id} a une situation inconnue"

    groupes = grouper(catalogue.fiches, situations)
    for groupe in groupes:
        attendu = TABLE_MEILLEUR[groupe.situation.id]
        assert groupe.meilleur is not None, f"{groupe.situation.id} n'a pas de meilleur"
        assert groupe.meilleur.id == attendu


def test_comment_partout():
    catalogue = Catalog.load(RACINE_PROJET)
    for fiche in catalogue.fiches:
        assert fiche.comment.strip(), f"{fiche.id} n'a pas de comment"
