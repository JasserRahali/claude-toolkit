"""Pré-remplissage d'un brouillon de fiche à partir d'un lien ou d'un texte, sans IA."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .extraction.liens import Extrait, classer_lien

# Source déduite du type de lien, y compris quand l'extraction a échoué.
_SOURCE_PAR_GENRE = {"github": "github", "youtube": "youtube", "instagram": "reel", "web": "article"}

# (?i:...) limite l'insensibilité à la casse au verbe : le mot capturé doit rester en majuscules.
_VERBES = r"comment|commente|commentez"
_AVANT_MOT = r"[\s\"'«“‘]*"
_MOT_RE = re.compile(rf"\b(?i:{_VERBES})\b{_AVANT_MOT}([A-Z0-9]{{3,20}})\b")


@dataclass
class Brouillon:
    nom: str = ""
    type: str = "outil"
    quand: str = ""
    fait: list[str] = field(default_factory=list)
    installer: list[str] = field(default_factory=list)
    source_type: str | None = None
    url: str = ""
    createur: str = ""
    mot: str = ""
    message: str = ""


def trouver_mot(texte: str) -> str:
    """Mot en majuscules qui suit « commente/commentez/comment », sinon ""."""
    m = _MOT_RE.search(texte or "")
    return m.group(1) if m else ""


def _contient(fichiers: list[str], nom: str) -> bool:
    return any(f == nom or f.endswith("/" + nom) for f in fichiers)


def _type_github(nom: str, fichiers: list[str], a_marketplace: bool) -> str:
    if a_marketplace or _contient(fichiers, ".claude-plugin/plugin.json"):
        return "plugin"
    if _contient(fichiers, "SKILL.md"):
        return "skill"
    if "mcp" in nom.lower():
        return "mcp"
    return "outil"


def _brouillon_github(url: str, extrait: Extrait) -> Brouillon:
    owner, _, repo = (extrait.titre or "").partition("/")
    fichiers = extrait.meta.get("fichiers", [])
    a_marketplace = _contient(fichiers, ".claude-plugin/marketplace.json")
    installer = [f"/plugin marketplace add {owner}/{repo}"] if a_marketplace else []
    quand = (extrait.meta.get("description") or "")[:200]
    return Brouillon(
        nom=repo,
        type=_type_github(repo, fichiers, a_marketplace),
        quand=quand,
        installer=installer,
        source_type="github",
        url=url,
        createur=owner,
    )


def _brouillon_youtube(url: str, extrait: Extrait) -> Brouillon:
    return Brouillon(
        nom=extrait.titre,
        type="tuto",
        source_type="youtube",
        url=url,
        createur=extrait.meta.get("chaine", ""),
    )


def _brouillon_instagram(url: str, extrait: Extrait) -> Brouillon:
    texte = extrait.texte or ""
    premiere_ligne = next((l.strip() for l in texte.splitlines() if l.strip()), "")
    return Brouillon(
        nom=premiere_ligne[:80],
        source_type="reel",
        url=url,
        createur=extrait.meta.get("auteur", ""),
        mot=trouver_mot(texte),
    )


def _brouillon_web(url: str, extrait: Extrait) -> Brouillon:
    return Brouillon(nom=extrait.titre, type="article", source_type="article", url=url)


def brouillon_depuis(url: str, extrait: Extrait | None, erreur: str = "") -> Brouillon:
    """Construit un brouillon à partir d'un lien, que l'extraction ait réussi ou non."""
    genre = classer_lien(url)
    if extrait is None:
        return Brouillon(url=url, message=erreur, source_type=_SOURCE_PAR_GENRE.get(genre))
    if genre == "github":
        return _brouillon_github(url, extrait)
    if genre == "youtube":
        return _brouillon_youtube(url, extrait)
    if genre == "instagram":
        return _brouillon_instagram(url, extrait)
    return _brouillon_web(url, extrait)


def brouillon_pdf(nom_fichier: str, extrait: Extrait | None, erreur: str = "") -> Brouillon:
    """Construit un brouillon à partir d'un PDF importé, que l'extraction ait réussi ou non."""
    if extrait is None:
        return Brouillon(message=erreur, source_type="pdf")
    return Brouillon(nom=extrait.titre or nom_fichier, type="tuto", source_type="pdf")


def brouillon_texte(texte: str) -> Brouillon:
    """Construit un brouillon à partir d'un texte libre, sans lien."""
    premiere_ligne = next((l.strip() for l in (texte or "").splitlines() if l.strip()), "")
    return Brouillon(nom=premiere_ligne[:80], mot=trouver_mot(texte), source_type=None)
