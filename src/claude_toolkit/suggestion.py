"""Suggestion de situation pour une nouvelle trouvaille, par mots-clés (sans IA)."""

from __future__ import annotations

from claude_toolkit.fiche import Fiche
from claude_toolkit.search import MOTS_VIDES, normaliser
from claude_toolkit.situations import Situation

# Mots ajoutés selon le type de source : un reel parle d'Instagram même si le texte ne le dit pas.
INDICES_SOURCE = {"reel": "reel reels instagram insta", "youtube": "video tuto", "github": "github code"}
MOTS_GENERIQUES = set("outil outils tool tools claude skill skills code tu veux quand use when".split())


def _mots(texte: str) -> set[str]:
    return {m for m in normaliser(texte).split() if len(m) >= 3 and m not in MOTS_VIDES and m not in MOTS_GENERIQUES}


def _vocabulaire(situation: Situation, fiches: list[Fiche]) -> dict[str, float]:
    poids: dict[str, float] = {}

    def ajouter(texte: str, p: float) -> None:
        for m in _mots(texte):
            poids[m] = max(poids.get(m, 0.0), p)

    ajouter(" ".join([situation.id, *situation.titre.values()]), 3)
    ajouter(" ".join(situation.sous.values()), 2)
    for f in fiches:
        if situation.id in f.situations and f.statut != "ecarte":
            ajouter(" ".join(f.domaines), 2)
            ajouter(f.nom, 1.5)
            ajouter(" ".join([f.quand, *f.fait]), 1)
    return poids


def _correspond(mot: str, candidat: str) -> bool:
    if mot == candidat:
        return True
    court, long_ = sorted((mot, candidat), key=len)
    return len(court) >= 4 and long_.startswith(court)


def suggerer(
    fiches: list[Fiche], situations: list[Situation], texte: str, source_type: str | None = None
) -> list[tuple[str, float]]:
    """Situations classées par pertinence pour ce texte : [(id, score)], les nulles exclues."""
    mots = _mots(f"{texte} {INDICES_SOURCE.get(source_type or '', '')}")
    if not mots:
        return []
    resultats = []
    for s in situations:
        vocab = _vocabulaire(s, fiches)
        score = sum(max((p for c, p in vocab.items() if _correspond(m, c)), default=0.0) for m in mots)
        if score > 0:
            resultats.append((s.id, round(score, 2)))
    resultats.sort(key=lambda r: -r[1])
    return resultats
