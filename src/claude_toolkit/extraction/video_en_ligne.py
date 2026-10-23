import json

import httpx

from .liens import ExtractionError, Extrait, classer_lien

MAX_SOUS_TITRES = 2 * 1024 * 1024
BORNES = {"noplaylist": True, "playlist_items": "1", "socket_timeout": 20, "retries": 1,
          "quiet": True, "no_warnings": True}


def _corps_borne(client: httpx.Client, url: str) -> str:
    contenu = bytearray()
    with client.stream("GET", url) as r:
        r.raise_for_status()
        for morceau in r.iter_bytes():
            contenu += morceau
            if len(contenu) > MAX_SOUS_TITRES:
                return ""
    return bytes(contenu).decode("utf-8", "replace")


def ytdlp_reel(url: str, options: dict, client: httpx.Client | None = None) -> dict:
    """Enveloppe yt-dlp ; télécharge si `skip_download` n'est pas demandé.

    yt-dlp gère lui-même TLS : on ne désactive pas la vérification des certificats.
    """
    import yt_dlp

    from . import client_http

    telecharger = not options.get("skip_download", False)
    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=telecharger)
    info = _info(info)
    # Les sous-titres sont des URL : on récupère le contenu json3 ici.
    propre = client is None
    client = client or client_http()
    try:
        for cle in ("subtitles", "automatic_captions"):
            for langue, formats in (info.get(cle) or {}).items():
                if langue.split("-")[0] not in ("fr", "en"):
                    continue
                for f in formats:
                    if f.get("ext") == "json3" and f.get("url") and "data" not in f:
                        try:
                            f["data"] = _corps_borne(client, f["url"])
                        except httpx.HTTPError:
                            pass
    finally:
        if propre:
            client.close()
    return info


def _info(info) -> dict:
    """yt-dlp peut rendre None ou une playlist : on garde la première entrée."""
    if info and info.get("entries") is not None:
        entrees = [e for e in info["entries"] if e]
        info = entrees[0] if entrees else None
    if not info:
        raise ValueError("aucune information")
    return info


def _texte_sous_titres(formats: list) -> str:
    for f in formats:
        if f.get("ext") == "json3" and f.get("data"):
            try:
                events = json.loads(f["data"]).get("events", [])
            except ValueError:
                continue
            lignes = ("".join(s.get("utf8", "") for s in e.get("segs", [])).strip() for e in events)
            return " ".join(l for l in lignes if l)
    return ""


def _sous_titres(info: dict) -> str:
    for cle in ("subtitles", "automatic_captions"):
        dispo = info.get(cle) or {}
        for langue in ("fr", "en"):
            cles = [k for k in dispo if k == langue or k.startswith(langue + "-")]
            for k in cles:
                t = _texte_sous_titres(dispo[k])
                if t:
                    return t
    return ""


def _youtube(url: str, ytdlp) -> Extrait:
    options = {**BORNES, "skip_download": True}
    try:
        info = _info(ytdlp(url, options))
        titre = info.get("title", "")
        description = info.get("description")
        chapitres = [f"{int(c.get('start_time', 0))} s : {c.get('title', '')}" for c in info.get("chapters") or []]
        st = _sous_titres(info)
        chaine = info.get("channel") or info.get("uploader") or ""
    except Exception as e:
        raise ExtractionError("YouTube a refusé l'accès à la vidéo (réessaie plus tard ou envoie une autre source).") from e
    parts = []
    if description:
        parts.append(description)
    if chapitres:
        parts.append("## Chapitres\n\n" + "\n".join(chapitres))
    if st:
        parts.append("## Sous-titres\n\n" + st)
    return Extrait(titre=titre, texte="\n\n".join(parts), meta={"chaine": chaine})


def _instagram(url: str, ytdlp) -> Extrait:
    """Métadonnées seulement : pas de téléchargement de la vidéo."""
    try:
        info = _info(ytdlp(url, {**BORNES, "skip_download": True}))
        meta = {"auteur": info.get("uploader") or info.get("channel") or ""}
        titre = (info.get("title") or "").strip()
        description = info.get("description") or titre
    except Exception as e:
        raise ExtractionError("Instagram a refusé l'accès (normal, c'est souvent bloqué)") from e
    return Extrait(titre=titre, texte=description, meta=meta)


def extraire(url: str, ytdlp) -> Extrait:
    return _instagram(url, ytdlp) if classer_lien(url) == "instagram" else _youtube(url, ytdlp)
