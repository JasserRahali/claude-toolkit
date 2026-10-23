"""Rangement : transforme un formulaire de capture en fiche écrite dans resources/."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from claude_toolkit.fiche import (
    Fiche,
    FicheError,
    ID_RE,
    Source,
    load_fiche,
    render_fiche,
    slug,
    validate_fiche,
)
from claude_toolkit.extraction.liens import normaliser_url
from claude_toolkit.situations import charger_situations

# Un PDF temporaire est nommé « <uuid4.hex>.pdf » (voir web/app.py) : 32 caractères hexadécimaux.
PDF_TEMP_RE = re.compile(r"[0-9a-f]{32}\.pdf")


@dataclass
class Formulaire:
    """Ce que l'utilisateur remplit (ou laisse pré-rempli) sur l'écran de rangement."""

    nom: str = ""
    type: str = "outil"
    quand: str = ""
    comment: str = ""
    installer: list[str] = field(default_factory=list)
    situations: list[str] = field(default_factory=list)
    meilleur: bool = False
    lien_par_dm: bool = False
    mot: str = ""
    source_type: str | None = None
    url: str = ""
    createur: str = ""
    pdf_temp: str = ""
    id_existant: str = ""


def id_libre(root: Path, nom: str) -> str:
    """slug(nom), puis -2, -3… tant que resources/<id> existe."""
    base = slug(nom)
    if not base:
        return base
    resources = root / "resources"
    candidat = base
    n = 2
    while (resources / candidat).exists():
        candidat = f"{base}-{n}"
        n += 1
    return candidat


def ranger(root: Path, data_dir: Path, f: Formulaire, aujourd_hui: date) -> tuple[str, list[Path]]:
    """Écrit (ou met à jour) une fiche depuis le formulaire. Renvoie l'id et les fichiers modifiés."""
    root = Path(root)
    data_dir = Path(data_dir)
    if not f.situations:
        raise FicheError("Choisis au moins une situation")

    if f.pdf_temp:
        tmp = (data_dir / "tmp").resolve()
        if not PDF_TEMP_RE.fullmatch(f.pdf_temp) or (tmp / f.pdf_temp).resolve().parent != tmp:
            raise FicheError("fichier temporaire invalide")

    titres = {s.id: s.titre.get("fr", "") for s in charger_situations(root)}

    existante: Fiche | None = None
    if f.id_existant:
        if not ID_RE.match(f.id_existant) or not (root / "resources" / f.id_existant / "fiche.md").is_file():
            raise FicheError(f"fiche « {f.id_existant} » introuvable")
        id = f.id_existant
        existante = load_fiche(root / "resources" / id)
    else:
        id = id_libre(root, f.nom)

    nom_resolu = f.nom.strip() or (existante.nom if existante else "")
    quand = f.quand.strip() or titres.get(f.situations[0], "")

    if f.lien_par_dm:
        statut = "a-completer"
    elif existante is None or existante.statut == "a-completer":
        statut = "a-tester"
    else:
        statut = existante.statut

    mot = f.mot.strip() if statut == "a-completer" else ""

    sources = list(existante.source) if existante else []
    if f.url.strip():
        nouvelle = Source(
            type=f.source_type or "autre",
            url=f.url.strip(),
            createur=f.createur.strip() or None,
        )
        if existante is None:
            sources = [nouvelle]
        else:
            connues = {normaliser_url(s.url) for s in sources}
            if normaliser_url(nouvelle.url) not in connues:
                sources.append(nouvelle)

    meilleur = [f.situations[0]] if f.meilleur else (list(existante.meilleur) if existante else [])
    meilleur = [m for m in meilleur if m in f.situations]

    fichiers = list(existante.fichiers) if existante else []
    pdf_cible_nom = ""
    if f.pdf_temp:
        pdf_cible_nom = f"{slug(nom_resolu) or id}.pdf"
        if pdf_cible_nom not in fichiers:
            fichiers.append(pdf_cible_nom)

    fiche = Fiche(
        id=id,
        nom=nom_resolu,
        type=(f.type or "").strip() or (existante.type if existante else "outil"),
        quand=quand,
        statut=statut,
        fait=list(existante.fait) if existante else [],
        installer=list(f.installer),
        domaines=list(existante.domaines) if existante else [],
        situations=list(f.situations),
        meilleur=meilleur,
        comment=f.comment.strip() or (existante.comment if existante else ""),
        mot=mot,
        favori=existante.favori if existante else False,
        origine=existante.origine if existante else "trouve",
        source=sources,
        fichiers=fichiers,
        note=existante.note if existante else "",
        ajoute_le=existante.ajoute_le if existante else aujourd_hui,
        maj_le=aujourd_hui if existante else None,
        corps=existante.corps if existante else "",
    )

    erreurs = validate_fiche(fiche)
    if erreurs:
        raise FicheError("; ".join(erreurs))

    source_pdf = data_dir / "tmp" / f.pdf_temp if pdf_cible_nom else None
    if source_pdf is not None and not source_pdf.exists():
        raise FicheError("Le PDF temporaire a expiré, renvoie-le")

    dossier = root / "resources" / id
    dossier.mkdir(parents=True, exist_ok=True)
    chemin_fiche = dossier / "fiche.md"
    chemin_fiche.write_text(render_fiche(fiche), encoding="utf-8")
    chemins = [chemin_fiche]

    if source_pdf is not None:
        cible_pdf = dossier / pdf_cible_nom
        shutil.move(str(source_pdf), str(cible_pdf))
        chemins.append(cible_pdf)

    if f.meilleur:
        sid = f.situations[0]
        for autre_md in sorted((root / "resources").glob("*/fiche.md")):
            if autre_md.parent.name == id:
                continue
            try:
                autre = load_fiche(autre_md.parent)
            except FicheError:
                continue
            if sid in autre.meilleur:
                autre.meilleur = [m for m in autre.meilleur if m != sid]
                autre_md.write_text(render_fiche(autre), encoding="utf-8")
                chemins.append(autre_md)

    return id, chemins
