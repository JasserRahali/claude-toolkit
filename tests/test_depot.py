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


def test_enregistrer_tolere_exception_git(remote_et_clone: tuple[Path, Path]) -> None:
    """Une exception (timeout) pendant add/commit/push ne doit jamais s'échapper de enregistrer()."""
    remote, clone = remote_et_clone
    dossier = clone / "resources" / "x"
    dossier.mkdir(parents=True)
    fiche = dossier / "fiche.md"
    fiche.write_text("contenu\n", encoding="utf-8")
    depot = Depot(clone, actif=True)

    git_origine = depot._git

    def _git_qui_timeout(*args: str):
        if args and args[0] == "commit":
            raise subprocess.TimeoutExpired(cmd=["git", *args], timeout=30)
        return git_origine(*args)

    depot._git = _git_qui_timeout  # type: ignore[method-assign]

    resultat = depot.enregistrer([Path("resources/x/fiche.md")], "ajoute x")

    assert resultat == MESSAGE_NON_ENVOYE
    assert fiche.exists()  # le fichier reste sur disque, rien n'est perdu
    assert "ajoute x" not in _log_messages(remote)


def test_rafraichir_ignore_si_verrou_pris(remote_et_clone: tuple[Path, Path]) -> None:
    """rafraichir() ne doit jamais bloquer ni tirer si un enregistrer() tient déjà le verrou."""
    remote, clone = remote_et_clone
    depot = Depot(clone, actif=True, intervalle_pull=0)
    appels: list[int] = []
    pull_origine = depot._pull

    def _pull_trace() -> None:
        appels.append(1)
        pull_origine()

    depot._pull = _pull_trace  # type: ignore[method-assign]

    assert depot._verrou.acquire(blocking=False)
    try:
        depot.rafraichir()
    finally:
        depot._verrou.release()

    assert appels == []


def test_rebase_bloque_est_abandonne(remote_et_clone: tuple[Path, Path]) -> None:
    """Un rebase laissé en cours par un pull en conflit est abandonné, et le dépôt reste utilisable."""
    remote, clone = remote_et_clone
    autre_clone = clone.parent / "autre-clone"
    _git(clone.parent, "clone", str(remote), str(autre_clone))
    _configurer_identite(autre_clone)

    # Même fichier ajouté avec un contenu différent des deux côtés : conflit "add/add" au rebase.
    (clone / "conflit.md").write_text("local\n", encoding="utf-8")
    _git(clone, "add", "--", "conflit.md")
    _git(clone, "commit", "-m", "clone : conflit")

    (autre_clone / "conflit.md").write_text("distant\n", encoding="utf-8")
    _git(autre_clone, "add", "--", "conflit.md")
    _git(autre_clone, "commit", "-m", "autre-clone : conflit")
    _git(autre_clone, "push", "origin", "main")

    depot = Depot(clone, actif=True, intervalle_pull=0)
    depot.rafraichir()  # le pull --rebase entre en conflit et s'arrête en plein rebase

    assert not (clone / ".git" / "rebase-merge").exists()
    assert not (clone / ".git" / "rebase-apply").exists()

    dossier_c = clone / "resources" / "c"
    dossier_c.mkdir(parents=True)
    (dossier_c / "fiche.md").write_text("c\n", encoding="utf-8")

    depot.enregistrer([Path("resources/c/fiche.md")], "ajoute c")

    assert "ajoute c" in _log_messages(clone)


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


def test_enregistrer_conflit_distant_ne_committe_pas_de_marqueurs(remote_et_clone: tuple[Path, Path]) -> None:
    """Le remote et le clone modifient tous les deux fiche.md : jamais de marqueurs de conflit committés,
    et le contenu local (celui qu'on vient d'écrire) doit rester préservé dans un commit."""
    remote, clone = remote_et_clone
    dossier = clone / "resources" / "x"
    dossier.mkdir(parents=True)
    (dossier / "fiche.md").write_text("contenu initial\n", encoding="utf-8")
    _git(clone, "add", "--", "resources/x/fiche.md")
    _git(clone, "commit", "-m", "fiche initiale")
    _git(clone, "push", "origin", "main")

    autre_clone = clone.parent / "autre-clone"
    _git(clone.parent, "clone", str(remote), str(autre_clone))
    _configurer_identite(autre_clone)
    (autre_clone / "resources" / "x" / "fiche.md").write_text("contenu distant\n", encoding="utf-8")
    _git(autre_clone, "add", "--", "resources/x/fiche.md")
    _git(autre_clone, "commit", "-m", "modif distante")
    _git(autre_clone, "push", "origin", "main")

    depot = Depot(clone, actif=True)
    (dossier / "fiche.md").write_text("contenu local\n", encoding="utf-8")

    resultat = depot.enregistrer([Path("resources/x/fiche.md")], "range x")

    assert resultat == MESSAGE_NON_ENVOYE
    assert (dossier / "fiche.md").read_text(encoding="utf-8") == "contenu local\n"
    assert "<<<<<<<" not in (dossier / "fiche.md").read_text(encoding="utf-8")
    assert "range x" in _log_messages(clone)
    assert "range x" not in _log_messages(remote)
    assert "modif distante" not in (dossier / "fiche.md").read_text(encoding="utf-8")

    statut = subprocess.run(
        ["git", "status", "--porcelain"], cwd=clone, capture_output=True, text=True, check=True
    ).stdout
    assert statut.strip() == ""
