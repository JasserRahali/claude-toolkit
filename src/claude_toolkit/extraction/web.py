import html as html_mod
import re
import time
from urllib.parse import urlsplit

import httpx
import trafilatura

from .liens import ExtractionError, Extrait

MAX_HTML = 5 * 1024 * 1024
MAX_PDF = 20 * 1024 * 1024
DELAI_TOTAL = 60.0
HEADERS = {"User-Agent": "Mozilla/5.0 (Toolkit)"}


def _est_pdf(ctype: str, url: str) -> bool:
    if "application/pdf" in ctype:
        return True
    return "application/octet-stream" in ctype and urlsplit(url).path.lower().endswith(".pdf")


def _supporte(ctype: str) -> bool:
    mime = ctype.split(";")[0].strip()
    return not mime or mime.startswith("text/") or mime == "application/xhtml+xml"


def extraire(url: str, client: httpx.Client) -> Extrait:
    debut = time.monotonic()
    try:
        with client.stream("GET", url, headers=HEADERS, timeout=20, follow_redirects=True) as r:
            if r.status_code >= 400:
                raise ExtractionError(f"La page a répondu {r.status_code}.")
            ctype = r.headers.get("content-type", "").lower()
            pdf = _est_pdf(ctype, url)
            if not pdf and not _supporte(ctype):
                raise ExtractionError(f"Type de contenu non pris en charge : {ctype.split(';')[0].strip()}")
            limite = MAX_PDF if pdf else MAX_HTML
            mo = limite // (1024 * 1024)
            annonce = r.headers.get("content-length", "")
            if annonce.isdigit() and int(annonce) > limite:
                raise ExtractionError(f"Page trop lourde (plus de {mo} Mo).")
            contenu = bytearray()
            for morceau in r.iter_bytes():
                contenu += morceau
                if len(contenu) > limite:
                    raise ExtractionError(f"Page trop lourde (plus de {mo} Mo).")
                if time.monotonic() - debut > DELAI_TOTAL:
                    raise ExtractionError("Page trop lente à télécharger (plus de 60 s).")
            encodage = r.encoding or "utf-8"
    except httpx.HTTPError as e:
        raise ExtractionError(f"La page ne répond pas ({type(e).__name__}).") from e

    if pdf:
        return Extrait(titre=url.rsplit("/", 1)[-1], fichiers=[("page.pdf", bytes(contenu))])

    page = bytes(contenu).decode(encodage, "replace")
    m = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
    titre = html_mod.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""
    try:
        texte = trafilatura.extract(page) or ""
    except Exception as e:
        raise ExtractionError(f"Impossible de lire la page ({type(e).__name__}).") from e
    if not texte.strip() and not titre:
        raise ExtractionError("Aucun contenu lisible dans cette page.")
    return Extrait(titre=titre, texte=texte)
