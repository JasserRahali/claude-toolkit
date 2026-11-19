"""Modèle de fiche : lecture, validation et rendu de resources/<id>/fiche.md."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

TYPES = ("skill", "agent", "plugin", "mcp", "hook", "commande", "prompt", "tuto", "article", "annuaire", "outil")
STATUTS = ("a-tester", "garde", "ecarte", "a-completer")
ORIGINES = ("trouve", "moi")
SOURCE_TYPES = ("reel", "github", "pdf", "article", "youtube", "autre")

ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KEBAB_RE = ID_RE
FRONT_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)(.*)\Z", re.DOTALL)


class FicheError(ValueError):
    pass


@dataclass
class Source:
    type: str
    url: str
    createur: str | None = None
    date: date | None = None


@dataclass
class Fiche:
    id: str
    nom: str
    type: str
    quand: str
    statut: str
    fait: list[str] = field(default_factory=list)
    installer: list[str] = field(default_factory=list)
    domaines: list[str] = field(default_factory=list)
    situations: list[str] = field(default_factory=list)
    meilleur: list[str] = field(default_factory=list)
    comment: str = ""
    mot: str = ""
    favori: bool = False
    origine: str = "trouve"
    source: list[Source] = field(default_factory=list)
    fichiers: list[str] = field(default_factory=list)
    note: str = ""
    ajoute_le: date | None = None
    maj_le: date | None = None
    corps: str = ""


def slug(texte: str) -> str:
    sans_accents = "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", sans_accents.lower()).strip("-")


def _liste(valeur, champ: str = "champ") -> list[str]:
    if valeur is None:
        return []
    if not isinstance(valeur, list):
        raise FicheError(f"{champ} : une liste est attendue")
    return [str(v) for v in valeur]


def _date(valeur) -> date | None:
    if valeur is None or isinstance(valeur, date):
        return valeur
    raise FicheError(f"date invalide : {valeur!r}")


def _str(valeur) -> str:
    return "" if valeur is None else str(valeur)


def _bool(valeur) -> bool:
    if valeur is None:
        return False
    if isinstance(valeur, bool):
        return valeur
    raise FicheError(f"favori doit être un booléen (true/false), reçu : {valeur!r}")


def parse_fiche(text: str, id: str) -> Fiche:
    m = FRONT_RE.match(text)
    if not m:
        raise FicheError("front matter manquant (la fiche doit commencer par ---)")
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        raise FicheError(f"YAML invalide : {e}") from e
    if not isinstance(data, dict):
        raise FicheError("le front matter doit être un dictionnaire YAML")
    try:
        sources = []
        for s in data.get("source") or []:
            if not isinstance(s, dict):
                raise FicheError("chaque source doit être un dictionnaire")
            sources.append(
                Source(
                    type=_str(s.get("type")),
                    url=_str(s.get("url")),
                    createur=None if s.get("createur") is None else str(s["createur"]),
                    date=_date(s.get("date")),
                )
            )
        return Fiche(
            id=id,
            nom=_str(data.get("nom")),
            type=_str(data.get("type")),
            quand=str(data.get("quand", "") or ""),
            statut=_str(data.get("statut")),
            fait=_liste(data.get("fait"), "fait"),
            installer=_liste(data.get("installer"), "installer"),
            domaines=_liste(data.get("domaines"), "domaines"),
            situations=_liste(data.get("situations"), "situations"),
            meilleur=_liste(data.get("meilleur"), "meilleur"),
            comment=str(data.get("comment", "") or ""),
            mot=str(data.get("mot", "") or ""),
            favori=_bool(data.get("favori")),
            origine=_str(data.get("origine", "trouve")),
            source=sources,
            fichiers=_liste(data.get("fichiers"), "fichiers"),
            note=str(data.get("note", "") or ""),
            ajoute_le=_date(data.get("ajoute_le")),
            maj_le=_date(data.get("maj_le")),
            corps=m.group(2),
        )
    except FicheError:
        raise
    except (TypeError, ValueError) as e:
        raise FicheError(f"fiche invalide : {e}") from e


def validate_fiche(f: Fiche) -> list[str]:
    erreurs: list[str] = []
    if not ID_RE.match(f.id) or len(f.id) > 64:
        erreurs.append(f"id « {f.id} » invalide : kebab-case minuscule, 64 caractères max")
    if not f.nom.strip():
        erreurs.append("nom obligatoire")
    if f.type not in TYPES:
        erreurs.append(f"type « {f.type} » inconnu (attendu : {', '.join(TYPES)})")
    if f.statut not in STATUTS:
        erreurs.append(f"statut « {f.statut} » inconnu (attendu : {', '.join(STATUTS)})")
    if f.origine not in ORIGINES:
        erreurs.append(f"origine « {f.origine} » inconnue (attendu : {', '.join(ORIGINES)})")
    if not f.quand.strip():
        erreurs.append("« quand » est obligatoire")
    elif len(f.quand) > 200:
        erreurs.append(f"« quand » fait {len(f.quand)} caractères (200 max)")
    if len(f.fait) > 3:
        erreurs.append(f"« fait » a {len(f.fait)} puces (3 max)")
    for d in f.domaines:
        if not KEBAB_RE.match(d):
            erreurs.append(f"domaine « {d} » invalide : kebab-case minuscule")
    for s in f.situations:
        if not KEBAB_RE.match(s):
            erreurs.append(f"situation « {s} » invalide : kebab-case minuscule")
    for m in f.meilleur:
        if m not in f.situations:
            erreurs.append(f"meilleur « {m} » absent de situations")
    if f.statut == "a-completer" and not f.mot.strip():
        erreurs.append("« mot » obligatoire quand le statut est a-completer")
    for s in f.source:
        if not s.url.strip():
            erreurs.append("source sans url")
        if s.type not in SOURCE_TYPES:
            erreurs.append(f"type de source « {s.type} » inconnu (attendu : {', '.join(SOURCE_TYPES)})")
    return erreurs


def render_fiche(f: Fiche) -> str:
    data: dict = {"nom": f.nom, "type": f.type, "quand": f.quand, "statut": f.statut}
    if f.fait:
        data["fait"] = f.fait
    if f.installer:
        data["installer"] = f.installer
    if f.domaines:
        data["domaines"] = f.domaines
    if f.situations:
        data["situations"] = f.situations
    if f.meilleur:
        data["meilleur"] = f.meilleur
    if f.comment:
        data["comment"] = f.comment
    if f.mot:
        data["mot"] = f.mot
    data["favori"] = f.favori
    data["origine"] = f.origine
    if f.source:
        data["source"] = [
            {k: v for k, v in (("type", s.type), ("url", s.url), ("createur", s.createur), ("date", s.date)) if v is not None}
            for s in f.source
        ]
    if f.fichiers:
        data["fichiers"] = f.fichiers
    if f.note:
        data["note"] = f.note
    if f.ajoute_le:
        data["ajoute_le"] = f.ajoute_le
    if f.maj_le:
        data["maj_le"] = f.maj_le
    front = yaml.dump(data, Dumper=_Dumper, allow_unicode=True, sort_keys=False, default_flow_style=False)
    return f"---\n{front}---\n{f.corps}"


class _Dumper(yaml.SafeDumper):
    """SafeDumper qui écrit les textes multilignes en bloc « | », lisible dans fiche.md."""


def _representer_str(dumper: yaml.SafeDumper, valeur: str):
    if "\n" in valeur:
        return dumper.represent_scalar("tag:yaml.org,2002:str", valeur, style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", valeur)


_Dumper.add_representer(str, _representer_str)


def load_fiche(dossier: Path) -> Fiche:
    return parse_fiche((dossier / "fiche.md").read_text(encoding="utf-8"), dossier.name)
