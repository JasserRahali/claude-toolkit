"""Situations : regroupement des fiches par situation d'usage (situations.yaml)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from claude_toolkit.fiche import ID_RE, Fiche, FicheError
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


def ajouter_situation(
    root: Path,
    *,
    id: str,
    emoji: str,
    titre_fr: str,
    titre_en: str,
    sous_fr: str,
    sous_en: str,
) -> Path:
    """Ajoute une situation bilingue et renvoie le fichier modifié."""
    valeurs = {
        "id": id.strip(),
        "emoji": emoji.strip(),
        "titre": {"fr": titre_fr.strip(), "en": titre_en.strip()},
        "sous": {"fr": sous_fr.strip(), "en": sous_en.strip()},
    }
    if not ID_RE.fullmatch(valeurs["id"]):
        raise FicheError("L'identifiant doit contenir uniquement des lettres, chiffres et tirets.")
    if not all(valeurs["titre"].values()) or not all(valeurs["sous"].values()):
        raise FicheError("Les titres et descriptions FR/EN sont obligatoires.")
    if not valeurs["emoji"]:
        raise FicheError("Ajoute une icône.")

    fichier = root / "situations.yaml"
    data = yaml.safe_load(fichier.read_text(encoding="utf-8")) if fichier.is_file() else []
    if not isinstance(data, list):
        raise FicheError("situations.yaml doit contenir une liste.")
    if any(str(entree.get("id", "")) == valeurs["id"] for entree in data if isinstance(entree, dict)):
        raise FicheError(f"La section « {valeurs['id']} » existe déjà.")
    data.append(valeurs)
    fichier.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return fichier


def reordonner_situations(root: Path, ids: list[str]) -> Path:
    """Réécrit situations.yaml dans l'ordre donné (qui doit reprendre toutes les situations)."""
    fichier = root / "situations.yaml"
    data = yaml.safe_load(fichier.read_text(encoding="utf-8")) if fichier.is_file() else []
    if not isinstance(data, list):
        raise FicheError("situations.yaml doit contenir une liste.")
    par_id = {str(d.get("id", "")): d for d in data if isinstance(d, dict)}
    if len(ids) != len(set(ids)) or set(ids) != set(par_id) or len(par_id) != len(data):
        raise FicheError("Le nouvel ordre doit reprendre chaque section une seule fois.")
    fichier.write_text(
        yaml.safe_dump([par_id[i] for i in ids], allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    return fichier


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
