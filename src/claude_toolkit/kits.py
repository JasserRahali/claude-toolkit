"""Kits : exporter une situation et ses outils pour la partager, puis l'importer ailleurs."""

from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import ID_RE, SOURCE_TYPES, TYPES, Fiche, FicheError, Source, render_fiche, slug, validate_fiche
from claude_toolkit.rangement import id_libre
from claude_toolkit.situations import Situation, ajouter_situation, charger_situations

FORMAT = "toolkit-kit"
MAX_FICHES = 100
CHAMPS_LISTES = ("fait", "installer", "domaines")


def exporter_kit(situation: Situation, fiches: list[Fiche]) -> dict:
    """La situation et ses outils, sans les données personnelles (note, fichiers, favoris)."""
    membres = [f for f in fiches if situation.id in f.situations and f.statut not in ("ecarte", "a-completer")]
    membres.sort(key=lambda f: (situation.id not in f.meilleur, f.nom.lower()))
    return {
        "format": FORMAT,
        "version": 1,
        "situation": {"id": situation.id, "emoji": situation.emoji, "titre": situation.titre, "sous": situation.sous},
        "fiches": [
            {
                "id": f.id,
                "nom": f.nom,
                "type": f.type,
                "quand": f.quand,
                "fait": f.fait,
                "installer": f.installer,
                "domaines": f.domaines,
                "comment": f.comment,
                "meilleur": situation.id in f.meilleur,
                "source": [{"type": s.type, "url": s.url} for s in f.source if s.url.startswith("http")],
                "corps": f.corps,
            }
            for f in membres
        ],
    }


def kit_markdown(kit: dict, lang: str = "fr") -> str:
    """Version texte du kit, à coller dans un message."""
    s = kit["situation"]
    lignes = [f"# {s['emoji']} {s['titre'].get(lang) or s['titre'].get('fr', '')}", "", s["sous"].get(lang, "")]
    for f in kit["fiches"]:
        lignes += ["", f"## {'⭐ ' if f.get('meilleur') else ''}{f['nom']} ({f['type']})", f["quand"]]
        if f.get("comment"):
            lignes.append(f"→ {f['comment']}")
        if f.get("installer"):
            lignes += ["```", *f["installer"], "```"]
    lignes += ["", "— Toolkit"]
    return "\n".join(lignes).strip() + "\n"


def _texte(v, maxi: int = 2000) -> str:
    return str(v or "")[:maxi]


def lire_kit(texte: str) -> dict:
    """Lit et vérifie un kit JSON. Lève FicheError s'il n'est pas utilisable."""
    try:
        data = json.loads(texte)
    except (ValueError, TypeError) as e:
        raise FicheError("Ce n'est pas un kit Toolkit (JSON illisible).") from e
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise FicheError("Ce n'est pas un kit Toolkit.")
    s = data.get("situation")
    fiches = data.get("fiches")
    if not isinstance(s, dict) or not isinstance(fiches, list) or len(fiches) > MAX_FICHES:
        raise FicheError("Kit incomplet.")
    sid = slug(_texte(s.get("id"), 64))
    if not ID_RE.fullmatch(sid):
        raise FicheError("Kit incomplet : identifiant de situation invalide.")
    situation = {
        "id": sid,
        "emoji": _texte(s.get("emoji"), 8),
        "titre": {k: _texte((s.get("titre") or {}).get(k), 80) for k in ("fr", "en")},
        "sous": {k: _texte((s.get("sous") or {}).get(k), 160) for k in ("fr", "en")},
    }
    propres = []
    for f in fiches:
        if not isinstance(f, dict):
            raise FicheError("Kit incomplet.")
        propre = {
            "id": _texte(f.get("id"), 64),
            "nom": _texte(f.get("nom"), 120),
            "type": f.get("type") if f.get("type") in TYPES else "outil",
            "quand": _texte(f.get("quand"), 200),
            "comment": _texte(f.get("comment"), 300),
            "meilleur": f.get("meilleur") is True,
            "corps": _texte(f.get("corps"), 20000),
            "source": [
                {"type": x.get("type") if x.get("type") in SOURCE_TYPES else "autre", "url": _texte(x.get("url"), 500)}
                for x in (f.get("source") or [])
                if isinstance(x, dict) and str(x.get("url", "")).startswith(("http://", "https://"))
            ],
        }
        for champ in CHAMPS_LISTES:
            valeur = f.get(champ) or []
            propre[champ] = [_texte(v, 300) for v in valeur][:20] if isinstance(valeur, list) else []
        propres.append(propre)
    return {"format": FORMAT, "version": 1, "situation": situation, "fiches": propres}


def importer_kit(root: Path, kit: dict, ids: list[str] | None, aujourd_hui: date) -> tuple[str, list[Path]]:
    """Crée la situation si besoin, puis une fiche « à tester » par outil choisi. Renvoie (situation, fichiers)."""
    root = Path(root)
    s = kit["situation"]
    chemins: list[Path] = []
    a_un_meilleur = any(s["id"] in f.meilleur for f in Catalog.load(root).fiches)
    a_ecrire: list[Fiche] = []
    pris: set[str] = set()
    for k in kit["fiches"]:
        if ids is not None and k["id"] not in ids:
            continue
        id = id_libre(root, k["nom"] or k["id"])
        base, n = id, 2
        while id in pris or (root / "resources" / id).exists():
            id, n = f"{base}-{n}", n + 1
        pris.add(id)
        meilleur = [s["id"]] if k["meilleur"] and not a_un_meilleur else []
        a_un_meilleur = a_un_meilleur or bool(meilleur)
        fiche = Fiche(
            id=id,
            nom=k["nom"],
            type=k["type"],
            quand=k["quand"] or s["titre"]["fr"],
            statut="a-tester",
            fait=k["fait"][:3],
            installer=k["installer"],
            domaines=list(dict.fromkeys(slug(d) for d in k["domaines"] if slug(d))),
            situations=[s["id"]],
            meilleur=meilleur,
            comment=k["comment"],
            source=[Source(type=x["type"], url=x["url"]) for x in k["source"]],
            ajoute_le=aujourd_hui,
            corps=k["corps"],
        )
        erreurs = validate_fiche(fiche)
        if erreurs:
            raise FicheError(f"« {k['nom']} » : " + "; ".join(erreurs))
        a_ecrire.append(fiche)
    if s["id"] not in {x.id for x in charger_situations(root)}:
        chemins.append(
            ajouter_situation(
                root,
                id=s["id"],
                emoji=s["emoji"],
                titre_fr=s["titre"]["fr"] or s["titre"]["en"],
                titre_en=s["titre"]["en"] or s["titre"]["fr"],
                sous_fr=s["sous"]["fr"] or s["sous"]["en"],
                sous_en=s["sous"]["en"] or s["sous"]["fr"],
            )
        )
    crees: list[Path] = []
    try:
        for fiche in a_ecrire:
            dossier = root / "resources" / fiche.id
            dossier.mkdir(parents=True)
            crees.append(dossier)
            (dossier / "fiche.md").write_text(render_fiche(fiche), encoding="utf-8")
            chemins.append(dossier / "fiche.md")
    except OSError as e:
        for dossier in crees:
            shutil.rmtree(dossier, ignore_errors=True)
        raise FicheError(f"Import interrompu : {e.strerror or e}") from e
    return s["id"], chemins

