"""Rangement : transforme un formulaire de capture en fiche écrite dans resources/."""

from __future__ import annotations

import re
import shutil
from difflib import SequenceMatcher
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
SEUIL_PROCHE = 0.85
SEUIL_PROCHE_LONGUEUR = 5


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
    # None : champ absent du formulaire, on garde la valeur de la fiche existante.
    fait: list[str] | None = None
    corps: str | None = None
    # Fusion d'une capture dans une fiche existante (doublon) : on complète sans rien écraser.
    fusion: bool = False


def _texte(valeur: str) -> str:
    """Texte saisi dans un textarea : fins de ligne normalisées, blancs de bord retirés."""
    return (valeur or "").replace("\r\n", "\n").replace("\r", "\n").strip()


def puces(texte: str) -> list[str]:
    """Une puce par ligne non vide ; les marqueurs « - », « * », « • » en tête sont retirés."""
    lignes = (re.sub(r"^\s*(?:[-*•]\s+)?", "", l).strip() for l in _texte(texte).split("\n"))
    return [l for l in lignes if l]


def _union(*listes: list[str]) -> list[str]:
    return list(dict.fromkeys(x for l in listes for x in l))


def trouver_doublons(fiches: list[Fiche], nom: str, url: str, exclure: str = "") -> list[tuple[Fiche, str]]:
    """Fiches qui semblent déjà décrire cette capture : même lien (normalisé) ou même nom.

    Renvoie des paires (fiche, raison) : « lien » ou « nom » (doublon presque sûr), puis « proche »
    (nom ressemblant, simple avertissement).
    """
    cle_url = normaliser_url(url) if url.strip() else ""
    cle_nom = slug(nom)
    par_lien: list[tuple[Fiche, str]] = []
    par_nom: list[tuple[Fiche, str]] = []
    proches: list[tuple[Fiche, str]] = []
    for fiche in fiches:
        if fiche.id == exclure:
            continue
        if cle_url and any(s.url.strip() and normaliser_url(s.url) == cle_url for s in fiche.source):
            par_lien.append((fiche, "lien"))
        elif cle_nom and cle_nom in (fiche.id, slug(fiche.nom)):
            par_nom.append((fiche, "nom"))
        elif len(cle_nom) >= SEUIL_PROCHE_LONGUEUR and any(
            SequenceMatcher(None, cle_nom, c).ratio() >= SEUIL_PROCHE for c in {fiche.id, slug(fiche.nom)}
        ):
            proches.append((fiche, "proche"))
    return par_lien + par_nom + proches[:3]


def doublon_bloquant(doublons: list[tuple[Fiche, str]]) -> bool:
    """Un doublon par lien ou par nom demande confirmation ; un nom proche n'est qu'un avertissement."""
    return any(raison in ("lien", "nom") for _, raison in doublons)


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
    if not f.situations and not (f.fusion and f.id_existant):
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

    fusion = f.fusion and existante is not None
    if fusion:
        nom_resolu = existante.nom
        quand = existante.quand
        situations = _union(existante.situations, f.situations)
        installer = _union(existante.installer, f.installer)
        type_ = existante.type
    else:
        nom_resolu = f.nom.strip() or (existante.nom if existante else "")
        quand = _texte(f.quand) or titres.get(f.situations[0], "")
        situations = list(f.situations)
        installer = list(f.installer)
        type_ = (f.type or "").strip() or (existante.type if existante else "outil")

    comment = _texte(f.comment)
    if existante and (fusion or not comment):
        comment = existante.comment or comment

    fait_saisi = [p for p in f.fait if p.strip()] if f.fait is not None else None
    corps_saisi = _texte(f.corps) if f.corps is not None else None
    fait = list(existante.fait) if existante else []
    if fait_saisi is not None and not (fusion and not fait_saisi):
        fait = fait_saisi
    corps = existante.corps if existante else ""
    if corps_saisi is not None and not (fusion and not corps_saisi):
        corps = corps_saisi + "\n" if corps_saisi else ""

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

    meilleur = [f.situations[0]] if f.meilleur and f.situations else []
    if existante and (fusion or not f.meilleur):
        meilleur = _union(existante.meilleur, meilleur)
    meilleur = [m for m in meilleur if m in situations]

    fichiers = list(existante.fichiers) if existante else []
    pdf_cible_nom = ""
    if f.pdf_temp:
        pdf_cible_nom = f"{slug(nom_resolu) or id}.pdf"
        if pdf_cible_nom not in fichiers:
            fichiers.append(pdf_cible_nom)

    fiche = Fiche(
        id=id,
        nom=nom_resolu,
        type=type_,
        quand=quand,
        statut=statut,
        fait=fait,
        installer=installer,
        domaines=list(existante.domaines) if existante else [],
        situations=situations,
        meilleur=meilleur,
        comment=comment,
        mot=mot,
        favori=existante.favori if existante else False,
        origine=existante.origine if existante else "trouve",
        source=sources,
        fichiers=fichiers,
        note=existante.note if existante else "",
        ajoute_le=existante.ajoute_le if existante else aujourd_hui,
        maj_le=aujourd_hui if existante else None,
        corps=corps,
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

    if meilleur and f.meilleur and f.situations:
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
