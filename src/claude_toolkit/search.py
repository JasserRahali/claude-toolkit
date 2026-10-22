"""Recherche tolérante : accents, petites fautes, phrases naturelles."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from rapidfuzz import fuzz

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import Fiche

MOTS_VIDES = set(
    "je veux veut voudrais un une le la les l de des du d pour a au aux en et ou qui que "
    "avec sur mon ma mes i want to the an for of my with".split()
)
POIDS = (("nom", 3), ("quand", 3), ("domaines", 2), ("fait", 1.5), ("note", 1), ("corps", 0.5))


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", texte).strip()


@dataclass
class Hit:
    fiche: Fiche
    score: float


def _touche(mot: str, candidat: str) -> bool:
    if len(mot) < 3:
        return candidat == mot
    if candidat.startswith(mot):
        return True
    return len(mot) >= 4 and len(candidat) >= 4 and fuzz.ratio(mot, candidat) >= 80


def _champ(fiche: Fiche, nom: str) -> str:
    valeur = getattr(fiche, nom)
    return " ".join(valeur) if isinstance(valeur, list) else valeur


def _score(fiche: Fiche, mots: list[str]) -> float:
    champs = [(set(normaliser(_champ(fiche, n)).split()), p) for n, p in POIDS]
    total = 0.0
    for mot in mots:
        total += max((p for vocab, p in champs if any(_touche(mot, c) for c in vocab)), default=0)
    return total


def search(
    fiches: list[Fiche],
    query: str = "",
    *,
    types: set[str] | None = None,
    domaines: set[str] | None = None,
    statuts: set[str] | None = None,
    favoris: bool = False,
) -> list[Hit]:
    mots = [m for m in normaliser(query).split() if m not in MOTS_VIDES]
    hits = []
    for f in fiches:
        if types and f.type not in types:
            continue
        if domaines and not domaines & set(f.domaines):
            continue
        if statuts:
            if f.statut not in statuts:
                continue
        elif f.statut == "ecarte":
            continue
        if favoris and not f.favori:
            continue
        score = _score(f, mots) if mots else 0.0
        if mots and score == 0:
            continue
        hits.append(Hit(f, score))

    def date_ord(f: Fiche) -> int:
        d = f.maj_le or f.ajoute_le
        return d.toordinal() if d else 0

    hits.sort(key=lambda h: (not h.fiche.favori, -h.score, -date_ord(h.fiche), h.fiche.id))
    return hits


def hits_json(hits, cat: Catalog) -> list[dict]:
    return [
        {
            "id": h.fiche.id, "nom": h.fiche.nom, "type": h.fiche.type, "quand": h.fiche.quand,
            "installer": h.fiche.installer, "domaines": h.fiche.domaines, "statut": h.fiche.statut,
            "favori": h.fiche.favori, "score": h.score, "chemin": str(cat.dossier(h.fiche.id)),
        }
        for h in hits
    ]
