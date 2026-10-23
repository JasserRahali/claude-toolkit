"""Recherche tolérante : accents, petites fautes, phrases naturelles."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from markupsafe import Markup, escape
from rapidfuzz import fuzz

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import Fiche

MOTS_VIDES = set(
    "je veux veut voudrais un une le la les l de des du d pour a au aux en et ou qui que "
    "avec sur mon ma mes i want to the an for of my with".split()
)
# Le nom compte plus que les tags, qui comptent plus que la description.
POIDS = (("nom", 4), ("domaines", 3), ("quand", 2.5), ("fait", 1.5), ("note", 1), ("corps", 0.5))
# Qualité d'une correspondance : mot exact, début de mot, faute de frappe.
EXACT, PREFIXE, FLOU = 1.0, 0.75, 0.6
# Quand un résultat est franchement pertinent, on écarte ceux qui pèsent moins de 40 % de lui.
SEUIL_RELATIF = 0.4


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", texte).strip()


@dataclass
class Hit:
    fiche: Fiche
    score: float


def _touche(mot: str, candidat: str) -> float:
    """Qualité de la correspondance entre un mot cherché et un mot de la fiche (0 si aucune)."""
    if candidat == mot:
        return EXACT
    if len(mot) < 3:
        return 0.0
    if candidat.startswith(mot):
        return PREFIXE
    if len(mot) >= 4 and len(candidat) >= 4 and fuzz.ratio(mot, candidat) >= 80:
        return FLOU
    return 0.0


def _champ(fiche: Fiche, nom: str) -> str:
    valeur = getattr(fiche, nom)
    return " ".join(valeur) if isinstance(valeur, list) else valeur


def _score(fiche: Fiche, mots: list[str]) -> float:
    champs = [(set(normaliser(_champ(fiche, n)).split()), p) for n, p in POIDS]
    total = 0.0
    for mot in mots:
        total += max((p * max((_touche(mot, c) for c in vocab), default=0) for vocab, p in champs), default=0)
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

    if mots and hits:
        meilleur = max(h.score for h in hits)
        if meilleur >= 2:
            hits = [h for h in hits if h.score >= meilleur * SEUIL_RELATIF]
    hits.sort(key=lambda h: (not h.fiche.favori, -h.score, -date_ord(h.fiche), h.fiche.id))
    return hits


def _sans_accent(c: str) -> str:
    return "".join(x for x in unicodedata.normalize("NFKD", c.lower()) if not unicodedata.combining(x))


def surligner(texte: str, query: str) -> Markup:
    """Échappe le texte et entoure de <mark> le début des mots qui correspondent à la requête."""
    texte = texte or ""
    mots = [m for m in normaliser(query or "").split() if m not in MOTS_VIDES and len(m) >= 2]
    if not mots:
        return escape(texte)
    morceaux: list[str] = []
    pos = 0
    for m in re.finditer(r"\w+", texte):
        jeton = m.group(0)
        norm = [_sans_accent(c) for c in jeton]
        aplati = "".join(norm)
        longueur = max((len(mot) for mot in mots if aplati.startswith(mot)), default=0)
        if not longueur:
            continue
        n, cumul = 0, 0
        while n < len(jeton) and cumul < longueur:
            cumul += len(norm[n])
            n += 1
        morceaux.append(str(escape(texte[pos : m.start()])))
        morceaux.append(f"<mark>{escape(jeton[:n])}</mark>")
        pos = m.start() + n
    morceaux.append(str(escape(texte[pos:])))
    return Markup("".join(morceaux))


def hits_json(hits, cat: Catalog) -> list[dict]:
    return [
        {
            "id": h.fiche.id, "nom": h.fiche.nom, "type": h.fiche.type, "quand": h.fiche.quand,
            "installer": h.fiche.installer, "domaines": h.fiche.domaines, "statut": h.fiche.statut,
            "favori": h.fiche.favori, "score": h.score, "chemin": str(cat.dossier(h.fiche.id)),
        }
        for h in hits
    ]
