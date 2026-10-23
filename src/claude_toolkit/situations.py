"""Situations : regroupement des fiches par situation d'usage (situations.yaml)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from claude_toolkit.fiche import Fiche, FicheError
from claude_toolkit.search import search


@dataclass
class Situation:
    id: str
    emoji: str
    titre: dict[str, str]
    sous: dict[str, str]


def charger_situations(root: Path) -> list[Situation]:
    fichier = root / "situations.yaml"
    if not fichier.is_file():
        return []
    data = yaml.safe_load(fichier.read_text(encoding="utf-8")) or []
    situations = []
    for i, d in enumerate(data):
        try:
            situations.append(
                Situation(id=str(d["id"]), emoji=str(d["emoji"]), titre=dict(d["titre"]), sous=dict(d["sous"]))
            )
        except KeyError as e:
            entree = d.get("id", f"entrée {i}") if isinstance(d, dict) else f"entrée {i}"
            raise FicheError(f"situations.yaml : « {entree} » : clé manquante {e}") from e
    return situations


@dataclass
class Groupe:
    situation: Situation
    meilleur: Fiche | None
    autres: list[Fiche]

    @property
    def nb(self) -> int:
        return (1 if self.meilleur else 0) + len(self.autres)


def grouper(fiches: list[Fiche], situations: list[Situation]) -> list[Groupe]:
    eligibles = [f for f in fiches if f.statut not in ("ecarte", "a-completer")]
    groupes = []
    for situation in situations:
        membres = [f for f in eligibles if situation.id in f.situations]
        meilleur = next((f for f in membres if situation.id in f.meilleur), None)
        autres = [f for f in membres if f is not meilleur]
        autres_tries = [h.fiche for h in search(autres)]
        groupes.append(Groupe(situation=situation, meilleur=meilleur, autres=autres_tries))
    return groupes


def situations_inconnues(fiches: list[Fiche], situations: list[Situation]) -> list[tuple[str, str]]:
    ids_connus = {s.id for s in situations}
    return [(f.id, sid) for f in fiches for sid in f.situations if sid not in ids_connus]
