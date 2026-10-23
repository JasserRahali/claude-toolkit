"""Guides : complète la documentation des fiches avec le SKILL.md installé sur le Mac (sans IA)."""

from __future__ import annotations

from pathlib import Path

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import FRONT_RE, render_fiche

MAX_GUIDE = 6000


def extraire_guide(texte: str, maxi: int = MAX_GUIDE) -> str:
    """Corps d'un SKILL.md, sans front matter ni titre principal, coupé proprement s'il est trop long."""
    m = FRONT_RE.match(texte)
    corps = (m.group(2) if m else texte).strip()
    lignes = corps.splitlines()
    if lignes and lignes[0].startswith("# "):
        corps = "\n".join(lignes[1:]).strip()
    if len(corps) <= maxi:
        return corps
    coupe = corps[:maxi]
    fin = coupe.rfind("\n\n")
    if fin > maxi // 2:
        coupe = coupe[:fin]
    return coupe.rstrip() + "\n\n…"


def _skill_local(source_url: str) -> Path | None:
    if not source_url.endswith("SKILL.md") or source_url.startswith(("http://", "https://")):
        return None
    chemin = Path(source_url).expanduser()
    return chemin if chemin.is_file() else None


def completer_guides(cat: Catalog, *, simuler: bool = False) -> list[str]:
    """Remplit le corps vide des fiches dont la source est un SKILL.md présent sur ce Mac. Renvoie les ids."""
    faits = []
    for f in cat.fiches:
        if f.corps.strip():
            continue
        skill = next((p for s in f.source if (p := _skill_local(s.url))), None)
        if skill is None:
            continue
        try:
            guide = extraire_guide(skill.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if not guide:
            continue
        faits.append(f.id)
        if not simuler:
            f.corps = "\n" + guide + "\n"
            (cat.dossier(f.id) / "fiche.md").write_text(render_fiche(f), encoding="utf-8")
    return faits
