import base64
import binascii
import fnmatch
import os
import re
from urllib.parse import quote, urlsplit

import httpx

from .liens import ExtractionError, Extrait

API = "https://api.github.com"
MAX_FICHIERS_LUS = 10
MAX_CARACTERES = 20_000
MAX_LISTE = 200
MOTIFS = ("SKILL.md", "plugin.json", ".claude-plugin/plugin.json", "agents/*.md")


class _Limite(ExtractionError):
    """Limite de requêtes GitHub atteinte : inutile de continuer."""


def _get(client: httpx.Client, chemin: str, params: dict | None = None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "Mozilla/5.0 (Toolkit)"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    try:
        r = client.get(API + chemin, headers=headers, params=params, timeout=20)
    except httpx.HTTPError as e:
        raise ExtractionError(f"GitHub ne répond pas ({type(e).__name__}).") from e
    if r.status_code in (403, 429) and r.headers.get("x-ratelimit-remaining") == "0":
        raise _Limite("GitHub limite les requêtes (60 par heure sans clé). Définis GITHUB_TOKEN et réessaie plus tard.")
    if r.status_code != 200:
        raise ExtractionError(f"GitHub a répondu {r.status_code} pour {chemin}.")
    try:
        return r.json()
    except ValueError as e:
        raise ExtractionError("GitHub a rendu une réponse illisible.") from e


def _decode(d) -> str:
    if not isinstance(d, dict):
        return ""
    if d.get("encoding") == "base64":
        try:
            return base64.b64decode(d.get("content", "")).decode("utf-8", "replace")
        except (binascii.Error, ValueError):
            return ""
    return d.get("content") or ""


def _gist(url: str, client: httpx.Client) -> Extrait:
    gid = [s for s in urlsplit(url).path.split("/") if s][-1]
    d = _get(client, f"/gists/{gid}")
    texte = "".join(f"## {f.get('filename', nom)}\n\n{f.get('content', '')}\n\n" for nom, f in d.get("files", {}).items())
    return Extrait(titre=d.get("description") or f"gist {gid}", texte=texte[:MAX_CARACTERES].strip(),
                   meta={"fichiers": list(d.get("files", {}))[:MAX_LISTE]})


def _pertinent(chemin: str) -> bool:
    return any(chemin == m or chemin.endswith("/" + m) or fnmatch.fnmatch(chemin, m) or fnmatch.fnmatch(chemin, "*/" + m)
               for m in MOTIFS)


def extraire(url: str, client: httpx.Client) -> Extrait:
    p = urlsplit(url)
    if (p.hostname or "").lower() == "gist.github.com":
        return _gist(url, client)
    morceaux = [s for s in p.path.split("/") if s]
    if len(morceaux) < 2:
        raise ExtractionError("Lien GitHub sans dépôt (attendu github.com/<owner>/<repo>).")
    owner, repo = morceaux[0], re.sub(r"\.git$", "", morceaux[1])
    sous, ref = "", ""
    if len(morceaux) > 3 and morceaux[2] in ("tree", "blob"):
        ref = morceaux[3]
    if len(morceaux) > 4 and morceaux[2] in ("tree", "blob"):
        sous = "/".join(morceaux[4:])

    info = _get(client, f"/repos/{owner}/{repo}")
    branche = ref or info.get("default_branch") or "main"
    meta = {
        "description": info.get("description") or "",
        "etoiles": info.get("stargazers_count", 0),
        "licence": (info.get("license") or {}).get("spdx_id") or "",
    }
    arbre = _get(client, f"/repos/{owner}/{repo}/git/trees/{quote(branche, safe='')}", {"recursive": "1"}).get("tree", [])
    chemins = [n["path"] for n in arbre if n.get("type") == "blob"]
    if sous:
        chemins = [c for c in chemins if c == sous or c.startswith(sous.rstrip("/") + "/")]
    meta["fichiers"] = chemins[:MAX_LISTE]

    parts: list[str] = []
    if not sous:
        try:
            readme = _decode(_get(client, f"/repos/{owner}/{repo}/readme", {"ref": branche}))
            parts.append(("## README.md\n\n" + readme)[: MAX_CARACTERES // 2])
        except _Limite:
            raise
        except ExtractionError:
            pass
    lus = 0
    for c in chemins:
        if lus >= MAX_FICHIERS_LUS:
            break
        if c == "README.md" or not _pertinent(c):
            continue
        lus += 1
        try:
            d = _get(client, f"/repos/{owner}/{repo}/contents/{quote(c)}", {"ref": branche})
        except _Limite:
            raise
        except ExtractionError:
            continue
        parts.append(f"## {c}\n\n" + _decode(d))
    return Extrait(titre=f"{owner}/{repo}", texte="\n\n".join(parts)[:MAX_CARACTERES], meta=meta)
