"""Import des skills déjà installés (SKILL.md) sous forme de fiches."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import yaml

from claude_toolkit.fiche import FRONT_RE, ID_RE, Fiche, Source, render_fiche

QUAND_MAX = 200


def _kebab(texte: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", texte.lower()).strip("-")[:64].strip("-")


def _premiere_phrase(description: str) -> str:
    texte = " ".join(description.split())
    m = re.search(r"[.!?](?:\s|$)", texte)
    if m:
        texte = texte[: m.end()].strip()
    if len(texte) <= QUAND_MAX:
        return texte
    coupe = texte[: QUAND_MAX - 1]
    if " " in coupe:
        coupe = coupe.rsplit(" ", 1)[0]
    return coupe.rstrip(" ,;:.") + "…"


def _lire_skill(fichier: Path) -> tuple[str, str] | None:
    try:
        m = FRONT_RE.match(fichier.read_text(encoding="utf-8"))
        data = yaml.safe_load(m.group(1)) if m else None
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    if not isinstance(data, dict):
        return None
    return str(data.get("name") or ""), str(data.get("description") or "")


def _trouver(dossier: Path) -> list[Path]:
    if not dossier.is_dir():
        return []
    trouves = set(dossier.glob("*/SKILL.md"))
    trouves.update(dossier.glob("**/skills/*/SKILL.md"))
    return sorted(trouves)


def importer_installes(dossiers: list[Path], resources: Path, aujourd_hui: date) -> list[str]:
    crees: list[str] = []
    for dossier in dossiers:
        for fichier in _trouver(dossier):
            lu = _lire_skill(fichier)
            if lu is None:
                continue
            name, description = lu
            id = _kebab(name or fichier.parent.name)
            quand = _premiere_phrase(description)
            if not ID_RE.match(id) or not quand:
                continue
            cible = resources / id / "fiche.md"
            if cible.exists():
                continue
            fiche = Fiche(
                id=id,
                nom=name or fichier.parent.name,
                type="skill",
                quand=quand,
                statut="garde",
                origine="trouve",
                source=[Source(type="autre", url=str(fichier))],
                note=f"Déjà installé : {fichier}",
                ajoute_le=aujourd_hui,
            )
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_text(render_fiche(fiche), encoding="utf-8")
            crees.append(id)
    return crees
