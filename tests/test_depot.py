"""Tests de la synchronisation git (Depot) : pull, commit, push."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from claude_toolkit.depot import MESSAGE_NON_ENVOYE, Depot


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)


def _configurer_identite(repo: Path) -> None:
    _git(repo, "config", "user.name", "Test Toolkit")
    _git(repo, "config", "user.email", "test@example.com")


@pytest.fixture
def remote_et_clone(tmp_path: Path) -> tuple[Path, Path]:
    """Un dépôt nu + un clone avec un commit initial déjà poussé, prêts pour les tests."""
    remote = tmp_path / "remote.git"
    clone = tmp_path / "clone"
    _git(tmp_path, "init", "--bare", "-b", "main", str(remote))
    _git(tmp_path, "clone", str(remote), str(clone))
    _configurer_identite(clone)
    (clone / "README.md").write_text("init\n", encoding="utf-8")
    _git(clone, "add", "--", "README.md")
    _git(clone, "commit", "-m", "init")
    _git(clone, "push", "origin", "main")
    return remote, clone


def _log_messages(repo: Path) -> str:
    """Historique des messages de commit. `--git-dir` contourne safe.bareRepository pour le dépôt nu."""
    if (repo / ".git").exists():
        return _git(repo, "log", "--format=%B").stdout
    return subprocess.run(
        ["git", "--git-dir", str(repo), "log", "--format=%B"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_inactif_ne_fait_rien(remote_et_clone: tuple[Path, Path]) -> None:
    remote, clone = remote_et_clone
    depot = Depot(clone, actif=False)

    resultat = depot.enregistrer([Path("resources/x/fiche.md")], "ajoute x")

    assert resultat is None
    assert "ajoute x" not in _log_messages(clone)
    assert "ajoute x" not in _log_messages(remote)


def test_enregistrer_commit_et_push(remote_et_clone: tuple[Path, Path]) -> None:
    remote, clone = remote_et_clone
    dossier = clone / "resources" / "x"
    dossier.mkdir(parents=True)
    (dossier / "fiche.md").write_text("contenu\n", encoding="utf-8")
    depot = Depot(clone, actif=True)

    resultat = depot.enregistrer([Path("resources/x/fiche.md")], "ajoute x")

    assert resultat is None
    assert "ajoute x" in _log_messages(remote)


def test_depot_push_echoue_puis_rattrape(remote_et_clone: tuple[Path, Path]) -> None:
    remote, clone = remote_et_clone
    depot = Depot(clone, actif=True)

    dossier_a = clone / "resources" / "a"
    dossier_a.mkdir(parents=True)
    (dossier_a / "fiche.md").write_text("a\n", encoding="utf-8")

    remote_deplacee = remote.with_name("remote-absente.git")
    remote.rename(remote_deplacee)
    try:
        resultat = depot.enregistrer([Path("resources/a/fiche.md")], "ajoute a")
    finally:
        remote_deplacee.rename(remote)

    assert resultat == MESSAGE_NON_ENVOYE
    assert "ajoute a" in _log_messages(clone)
    assert "ajoute a" not in _log_messages(remote)

    dossier_b = clone / "resources" / "b"
    dossier_b.mkdir(parents=True)
    (dossier_b / "fiche.md").write_text("b\n", encoding="utf-8")

    resultat2 = depot.enregistrer([Path("resources/b/fiche.md")], "ajoute b")

    assert resultat2 is None
    log_remote = _log_messages(remote)
    assert "ajoute a" in log_remote
    assert "ajoute b" in log_remote


def test_rafraichir_respecte_intervalle(remote_et_clone: tuple[Path, Path]) -> None:
    remote, clone = remote_et_clone
    autre_clone = clone.parent / "autre-clone"
    _git(clone.parent, "clone", str(remote), str(autre_clone))
    _configurer_identite(autre_clone)

    depot = Depot(clone, actif=True, intervalle_pull=300)
    depot.rafraichir()  # premier pull, établit la date de référence

    (autre_clone / "ailleurs.md").write_text("ailleurs\n", encoding="utf-8")
    _git(autre_clone, "add", "--", "ailleurs.md")
    _git(autre_clone, "commit", "-m", "ajoute ailleurs")
    _git(autre_clone, "push", "origin", "main")

    depot.rafraichir()  # immédiat : intervalle non écoulé, ne doit rien tirer

    assert not (clone / "ailleurs.md").exists()

    depot_sans_intervalle = Depot(clone, actif=True, intervalle_pull=0)
    depot_sans_intervalle.rafraichir()

    assert (clone / "ailleurs.md").exists()
