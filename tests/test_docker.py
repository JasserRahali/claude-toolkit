"""Tests de l'image Docker."""

from __future__ import annotations

import json
import re
from pathlib import Path

DOCKERFILE = Path(__file__).resolve().parent.parent / "Dockerfile"


def test_serveur_lance_derriere_un_init_qui_recolte_les_zombies():
    """Le serveur lance git (et git lance ssh) : sans init en PID 1, les orphelins restent zombies,
    s'accumulent jusqu'à la limite de PID du conteneur, et plus aucun git ne peut démarrer."""
    contenu = DOCKERFILE.read_text(encoding="utf-8")
    assert re.search(r"apt-get install[^\n]*\btini\b", contenu)
    entrypoint = re.search(r"^ENTRYPOINT\s+(\[.*\])\s*$", contenu, re.MULTILINE)
    assert entrypoint, "ENTRYPOINT manquant"
    assert json.loads(entrypoint.group(1))[0] in ("tini", "/usr/bin/tini")
