"""Import des skills déjà installés (SKILL.md) sous forme de fiches."""

from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

import yaml

from claude_toolkit.fiche import FRONT_RE, ID_RE, Fiche, Source, render_fiche, slug

QUAND_MAX = 200
FIN_PHRASE = re.compile(r"(?<![.…])[.!?](?:\s+(?=[A-Z0-9])|$)")
PLUGIN_PROPRE = "claude-toolkit"


def _raccourci(fichier: Path) -> str:
    try:
        return "~/" + fichier.relative_to(Path.home()).as_posix()
    except ValueError:
        return str(fichier)


def _kebab(texte: str) -> str:
    return slug(texte)[:64].strip("-")


def _premiere_phrase(description: str) -> str:
    texte = " ".join(description.split())
    m = FIN_PHRASE.search(texte)
    if m:
        texte = texte[: m.end()].strip()
    if len(texte) <= QUAND_MAX:
        return texte
    coupe = texte[: QUAND_MAX - 1]
    if " " in coupe:
        coupe = coupe.rsplit(" ", 1)[0]
    return coupe.rstrip(" ,;:.") + "…"


def _lire_skill(fichier: Path) -> tuple[str, str] | str:
    """Retourne (name, description) ou un message d'erreur."""
    try:
        m = FRONT_RE.match(fichier.read_text(encoding="utf-8"))
        data = yaml.safe_load(m.group(1)) if m else None
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        return f"SKILL.md illisible ({type(e).__name__})"
    if not isinstance(data, dict):
        return "front matter absent ou invalide"
    return str(data.get("name") or ""), str(data.get("description") or "")


def _trouver(dossier: Path) -> list[Path]:
    """SKILL.md sous dossier/*/ et **/skills/*/, en suivant les liens symboliques."""
    if not dossier.is_dir():
        return []
    trouves: set[Path] = set()
    vus: set[Path] = set()
    for racine, sous, fichiers in os.walk(dossier, followlinks=True):
        reel = Path(racine).resolve()
        if reel in vus:
            sous[:] = []
            continue
        vus.add(reel)
        courant = Path(racine)
        if PLUGIN_PROPRE in courant.relative_to(dossier).parts:
            sous[:] = []
            continue
        if "SKILL.md" in fichiers and (
            courant.parent == dossier or courant.parent.name == "skills"
        ):
            trouves.add(courant / "SKILL.md")
    return sorted(trouves)


def importer_installes(
    dossiers: list[Path],
    resources: Path,
    aujourd_hui: date,
    ignores: list[str] | None = None,
) -> list[str]:
    """Crée une fiche par skill trouvé ; retourne les ids créés.

    Les skills ignorés (hors fiches déjà existantes) sont décrits dans `ignores`.
    """
    crees: list[str] = []
    sources: dict[str, Path] = {}

    def ignorer(fichier: Path, raison: str) -> None:
        if ignores is not None:
            ignores.append(f"{fichier}: {raison}")

    for dossier in dossiers:
        for fichier in _trouver(dossier):
            lu = _lire_skill(fichier)
            if isinstance(lu, str):
                ignorer(fichier, lu)
                continue
            name, description = lu
            id = _kebab(name or fichier.parent.name)
            quand = _premiere_phrase(description)
            if not ID_RE.match(id):
                ignorer(fichier, f"identifiant invalide « {id} »")
                continue
            if not quand:
                ignorer(fichier, "description vide")
                continue
            if id in sources:
                ignorer(fichier, f"doublon de « {id} » déjà importé depuis {sources[id]}")
                continue
            cible = resources / id / "fiche.md"
            if cible.exists():
                continue
            sources[id] = fichier
            fiche = Fiche(
                id=id,
                nom=name or fichier.parent.name,
                type="skill",
                quand=quand,
                statut="garde",
                origine="trouve",
                source=[Source(type="autre", url=_raccourci(fichier))],
                note=f"Déjà installé : {_raccourci(fichier)}",
                ajoute_le=aujourd_hui,
            )
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_text(render_fiche(fiche), encoding="utf-8")
            crees.append(id)
    return crees
