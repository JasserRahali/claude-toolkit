"""Veille GitHub : repos des outils rangés, mises à jour et nouveaux skills (sans IA).

Le résultat est mis en cache dans data/veille.json : la page l'affiche sans rappeler GitHub,
et la vérification ne se fait que sur demande.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

import httpx

from claude_toolkit.fiche import Fiche, slug

API = "https://api.github.com"
MAX_REPOS = 25
REPO_RE = r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
MARKETPLACE_RE = re.compile(rf"marketplace add\s+({REPO_RE})")
GITHUB_URL_RE = re.compile(rf"^https?://(?:www\.)?github\.com/({REPO_RE})")


def _repo_propre(repo: str) -> str:
    return repo.removesuffix(".git").strip("/").lower()


def repos_suivis(fiches: list[Fiche]) -> dict[str, list[str]]:
    """{owner/repo: [ids des fiches qui en viennent]} d'après les commandes d'install et les sources GitHub."""
    repos: dict[str, list[str]] = {}
    for f in fiches:
        trouves = [m.group(1) for cmd in f.installer for m in MARKETPLACE_RE.finditer(cmd)]
        trouves += [m.group(1) for s in f.source if (m := GITHUB_URL_RE.match(s.url))]
        for r in dict.fromkeys(_repo_propre(r) for r in trouves):
            if r.count("/") == 1:
                repos.setdefault(r, []).append(f.id)
    return repos


def client_github() -> Callable[[str], dict]:
    """Petit client GitHub (GITHUB_TOKEN facultatif) : get(chemin) -> JSON."""
    entetes = {"Accept": "application/vnd.github+json", "User-Agent": "Toolkit"}
    if os.environ.get("GITHUB_TOKEN"):
        entetes["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

    def get(chemin: str) -> dict:
        r = httpx.get(API + chemin, headers=entetes, timeout=15, follow_redirects=True)
        if r.status_code in (403, 429):
            raise RuntimeError("GitHub limite les requêtes : réessaie plus tard (ou définis GITHUB_TOKEN).")
        if r.status_code == 404:
            raise RuntimeError("Repo introuvable ou privé.")
        r.raise_for_status()
        return r.json()

    return get


def _connus(fiches: list[Fiche]) -> set[str]:
    return {slug(x) for f in fiches for x in (f.id, f.nom)}


def _derniere_maj(fiches: list[Fiche], ids: list[str]) -> date | None:
    dates = [d for f in fiches if f.id in ids for d in (f.maj_le, f.ajoute_le) if d]
    return max(dates) if dates else None


def verifier(
    fiches: list[Fiche],
    data_dir: Path,
    get: Callable[[str], dict] | None = None,
    aujourd_hui: date | None = None,
) -> dict:
    """Interroge GitHub pour chaque repo suivi, écrit data/veille.json et renvoie l'état."""
    get = get or client_github()
    connus = _connus(fiches)
    resultats = []
    vus: set[str] = set()
    for repo, ids in list(repos_suivis(fiches).items())[:MAX_REPOS]:
        ligne = {"repo": repo, "fiches": ids, "pousse_le": "", "maj": False, "nouveaux": [], "erreur": ""}
        try:
            info = get(f"/repos/{repo}")
            branche = info.get("default_branch") or "main"
            pousse = str(info.get("pushed_at") or "")
            ligne["pousse_le"] = pousse[:10]
            reference = _derniere_maj(fiches, ids)
            if pousse and reference:
                ligne["maj"] = datetime.fromisoformat(pousse.replace("Z", "+00:00")).date() > reference
            arbre = get(f"/repos/{repo}/git/trees/{branche}?recursive=1").get("tree") or []
            for noeud in arbre:
                chemin = str(noeud.get("path") or "")
                if not chemin.endswith("SKILL.md") or "/" not in chemin:
                    continue
                dossier = chemin.rsplit("/", 1)[0]
                nom = dossier.rsplit("/", 1)[-1]
                if slug(nom) in connus or slug(nom) in vus:
                    continue
                vus.add(slug(nom))
                ligne["nouveaux"].append(
                    {"nom": nom, "url": f"https://github.com/{repo}/tree/{branche}/{dossier}"}
                )
        except Exception as e:  # noqa: BLE001 — une erreur sur un repo ne doit pas bloquer les autres
            ligne["erreur"] = str(e) or type(e).__name__
        resultats.append(ligne)
    etat = {
        "verifie_le": (aujourd_hui or date.today()).isoformat(),
        "repos": resultats,
        "nb_nouveaux": sum(len(r["nouveaux"]) for r in resultats),
        "nb_maj": sum(1 for r in resultats if r["maj"]),
    }
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    (Path(data_dir) / "veille.json").write_text(json.dumps(etat, ensure_ascii=False, indent=1), encoding="utf-8")
    return etat


def charger_veille(data_dir: Path) -> dict | None:
    """Dernier état connu (data/veille.json), ou None si jamais vérifié."""
    try:
        return json.loads((Path(data_dir) / "veille.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
