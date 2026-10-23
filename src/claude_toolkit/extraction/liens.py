"""Extraction du contenu d'un lien, sans IA."""

import re
from dataclasses import dataclass, field
from functools import partial
from urllib.parse import parse_qsl, urlencode, urlsplit

import httpx


@dataclass
class Extrait:
    titre: str = ""
    texte: str = ""
    meta: dict = field(default_factory=dict)
    fichiers: list[tuple[str, bytes]] = field(default_factory=list)


class ExtractionError(Exception):
    """Erreur d'extraction, au message lisible en français."""


def _hote(url: str) -> str:
    h = (urlsplit(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def classer_lien(url: str) -> str:
    h = _hote(url)
    if h in ("github.com", "gist.github.com"):
        return "github"
    if h in ("youtube.com", "m.youtube.com", "youtu.be"):
        return "youtube"
    if h == "instagram.com":
        return "instagram"
    return "web"


def urls_dans(texte: str) -> list[str]:
    vues: list[str] = []
    for m in re.finditer(r"https?://[^\s<>\"']+", texte):
        u = m.group(0).rstrip(".,;:!?)]}»…")
        if u not in vues:
            vues.append(u)
    return vues


_SUIVI_PREFIXES = ("utm_",)
_SUIVI_NOMS = {"igsh", "si", "feature"}


def _suivi(cle: str) -> bool:
    cle = cle.lower()
    return cle.startswith(_SUIVI_PREFIXES) or cle in _SUIVI_NOMS


def normaliser_url(url: str) -> str:
    p = urlsplit(url.strip())
    h = _hote(url)
    chemin = p.path
    if h == "github.com":
        morceaux = [s for s in chemin.split("/") if s]
        return "/".join([h, *morceaux[:2]]).lower() if len(morceaux) >= 2 else h
    chemin = chemin.rstrip("/")
    morceaux = [s for s in chemin.split("/") if s]
    if h == "youtu.be" and len(morceaux) == 1:
        return f"youtube.com/watch?v={morceaux[0]}"
    if h in ("youtube.com", "m.youtube.com") and len(morceaux) == 2 and morceaux[0] == "shorts":
        return f"youtube.com/watch?v={morceaux[1]}"
    if h == "m.youtube.com":
        h = "youtube.com"
    q = [(k, v) for k, v in parse_qsl(p.query) if not _suivi(k)]
    res = h + chemin
    return res + "?" + urlencode(q) if q else res


def extraire_lien(url: str, *, client: httpx.Client | None = None, ytdlp=None) -> Extrait:
    from . import client_http, github, video_en_ligne, web

    propre = client is None
    if propre:
        client = client_http()
    try:
        genre = classer_lien(url)
        if genre == "github":
            return github.extraire(url, client)
        if genre in ("youtube", "instagram"):
            return video_en_ligne.extraire(url, ytdlp or partial(video_en_ligne.ytdlp_reel, client=client))
        return web.extraire(url, client)
    finally:
        if propre:
            client.close()
