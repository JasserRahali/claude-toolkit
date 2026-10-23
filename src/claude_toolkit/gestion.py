"""Gestion des fiches depuis le site : corbeille (annuler une suppression), favoris, déplacements."""

from __future__ import annotations

import re
import shutil
import time
import uuid
from pathlib import Path

from claude_toolkit.fiche import ID_RE, FicheError, load_fiche, render_fiche, validate_fiche
from claude_toolkit.situations import charger_situations

JETON_RE = re.compile(r"[0-9a-f]{32}")
DUREE_CORBEILLE = 86400


def _dossier_fiche(root: Path, id: str) -> Path:
    if not ID_RE.fullmatch(id or ""):
        raise FicheError(f"fiche « {id} » introuvable")
    dossier = Path(root) / "resources" / id
    if not (dossier / "fiche.md").is_file():
        raise FicheError(f"fiche « {id} » introuvable")
    return dossier


def _case(data_dir: Path, jeton: str) -> Path | None:
    if not JETON_RE.fullmatch(jeton or ""):
        return None
    case = Path(data_dir) / "corbeille" / jeton
    return case if case.is_dir() else None


def purger_corbeille(data_dir: Path) -> None:
    """Oublie les suppressions de plus d'un jour : elles ne sont plus annulables."""
    corbeille = Path(data_dir) / "corbeille"
    if not corbeille.is_dir():
        return
    limite = time.time() - DUREE_CORBEILLE
    for case in corbeille.iterdir():
        try:
            if case.stat().st_mtime < limite:
                shutil.rmtree(case, ignore_errors=True)
        except OSError:
            continue


def mettre_a_la_corbeille(root: Path, data_dir: Path, id: str) -> str:
    """Retire la fiche de resources/ en la gardant un jour dans data/corbeille. Renvoie le jeton d'annulation."""
    dossier = _dossier_fiche(root, id)
    purger_corbeille(data_dir)
    jeton = uuid.uuid4().hex
    case = Path(data_dir) / "corbeille" / jeton
    case.mkdir(parents=True)
    shutil.move(str(dossier), str(case / id))
    return jeton


def infos_corbeille(data_dir: Path, jeton: str) -> tuple[str, str] | None:
    """(id, nom) de la fiche mise à la corbeille sous ce jeton, ou None."""
    case = _case(data_dir, jeton)
    if case is None:
        return None
    for dossier in case.iterdir():
        if dossier.is_dir() and ID_RE.fullmatch(dossier.name):
            try:
                return dossier.name, load_fiche(dossier).nom
            except (FicheError, OSError):
                return dossier.name, dossier.name
    return None


def restaurer(root: Path, data_dir: Path, jeton: str) -> tuple[str, list[Path]]:
    """Remet la fiche en place. Renvoie son id et le dossier restauré."""
    infos = infos_corbeille(data_dir, jeton)
    if infos is None:
        raise FicheError("Cette suppression ne peut plus être annulée.")
    id = infos[0]
    cible = Path(root) / "resources" / id
    if cible.exists():
        raise FicheError(f"Une fiche « {id} » existe déjà.")
    case = Path(data_dir) / "corbeille" / jeton
    cible.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(case / id), str(cible))
    shutil.rmtree(case, ignore_errors=True)
    return id, [cible]


def basculer_favori(root: Path, id: str) -> tuple[bool, Path]:
    """Inverse le favori d'une fiche. Renvoie le nouvel état et le fichier modifié."""
    dossier = _dossier_fiche(root, id)
    fiche = load_fiche(dossier)
    fiche.favori = not fiche.favori
    chemin = dossier / "fiche.md"
    chemin.write_text(render_fiche(fiche), encoding="utf-8")
    return fiche.favori, chemin


def deplacer(root: Path, ids: list[str], depuis: str, vers: str) -> list[Path]:
    """Déplace des fiches d'une situation vers une autre. Renvoie les fichiers modifiés.

    La fiche perd son titre de « meilleur choix » dans la situation quittée et ne le prend pas
    dans la nouvelle : c'est un choix qu'on fait à la main.
    """
    connues = {s.id for s in charger_situations(Path(root))}
    if vers not in connues:
        raise FicheError(f"situation « {vers} » inconnue")
    if depuis == vers:
        return []
    chemins: list[Path] = []
    for id in dict.fromkeys(ids):
        dossier = _dossier_fiche(root, id)
        fiche = load_fiche(dossier)
        if depuis not in fiche.situations:
            continue
        nouvelles: list[str] = []
        for s in fiche.situations:
            s = vers if s == depuis else s
            if s not in nouvelles:
                nouvelles.append(s)
        fiche.situations = nouvelles
        fiche.meilleur = [m for m in fiche.meilleur if m != depuis and m in nouvelles]
        erreurs = validate_fiche(fiche)
        if erreurs:
            raise FicheError("; ".join(erreurs))
        chemin = dossier / "fiche.md"
        chemin.write_text(render_fiche(fiche), encoding="utf-8")
        chemins.append(chemin)
    return chemins
