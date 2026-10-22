"""Catalogue : lecture de toutes les fiches de resources/."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from claude_toolkit.fiche import Fiche, FicheError, load_fiche, validate_fiche


@dataclass
class Catalog:
    root: Path
    fiches: list[Fiche] = field(default_factory=list)
    erreurs: list[tuple[Path, str]] = field(default_factory=list)

    @classmethod
    def load(cls, root: Path) -> Catalog:
        cat = cls(root=root)
        resources = root / "resources"
        if not resources.is_dir():
            return cat
        for fichier in sorted(resources.glob("*/fiche.md")):
            try:
                fiche = load_fiche(fichier.parent)
            except (FicheError, OSError, UnicodeDecodeError) as e:
                cat.erreurs.append((fichier, str(e)))
                continue
            problemes = validate_fiche(fiche)
            if problemes:
                cat.erreurs.append((fichier, "; ".join(problemes)))
            else:
                cat.fiches.append(fiche)
        cat.fiches.sort(key=lambda f: f.id)
        return cat

    def get(self, id: str) -> Fiche | None:
        return next((f for f in self.fiches if f.id == id), None)

    def domaines(self) -> list[tuple[str, int]]:
        compte = Counter(d for f in self.fiches for d in f.domaines)
        return sorted(compte.items(), key=lambda t: (-t[1], t[0]))

    def dossier(self, id: str) -> Path:
        return self.root / "resources" / id
