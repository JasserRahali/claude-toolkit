"""Synchronisation git des fiches : pull, commit, push."""

from __future__ import annotations

import logging
import os
import subprocess
import threading
import time
from pathlib import Path

TRAILER = "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
MESSAGE_NON_ENVOYE = "Rangé, mais pas encore envoyé sur GitHub. Ce sera fait au prochain rangement."

_logger = logging.getLogger(__name__)


class Depot:
    """Dépôt git local (clone) contenant les fiches, synchronisé avec le remote."""

    def __init__(self, root: Path, actif: bool, intervalle_pull: int = 300) -> None:
        self.root = root
        self.actif = actif
        self.intervalle_pull = intervalle_pull
        self._dernier_pull: float | None = None
        self._verrou = threading.Lock()

    @classmethod
    def depuis_env(cls, root: Path) -> Depot:
        """Construit un Depot actif si la variable d'environnement TOOLKIT_GIT vaut "1"."""
        return cls(root, actif=os.environ.get("TOOLKIT_GIT") == "1")

    def _git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=self.root, timeout=30, capture_output=True)

    def _abandonner_rebase_bloque(self) -> None:
        """Après un pull en échec, détecte un rebase resté en cours (conflit) et l'abandonne."""
        try:
            for nom in ("rebase-merge", "rebase-apply"):
                resultat = self._git("rev-parse", "--git-path", nom)
                if resultat.returncode != 0:
                    continue
                chemin = self.root / resultat.stdout.decode(errors="replace").strip()
                if chemin.exists():
                    _logger.warning("rebase bloqué détecté après un pull en échec, abandon (git rebase --abort)")
                    self._git("rebase", "--abort")
                    return
        except Exception:
            _logger.exception("échec de l'abandon du rebase bloqué")

    def _pull(self) -> None:
        try:
            resultat = self._git("pull", "--rebase", "--autostash")
            if resultat.returncode != 0:
                _logger.error("git pull a échoué : %s", resultat.stderr.decode(errors="replace"))
                self._abandonner_rebase_bloque()
        except Exception:
            _logger.exception("échec du git pull")
            self._abandonner_rebase_bloque()

    def rafraichir(self) -> None:
        """Pull le dépôt si actif et si le dernier pull date de plus de intervalle_pull secondes.

        N'attend pas le verrou : si un enregistrement est en cours, ce rafraîchissement est ignoré.
        """
        if not self.actif:
            return
        maintenant = time.monotonic()
        if self._dernier_pull is not None and maintenant - self._dernier_pull < self.intervalle_pull:
            return
        if not self._verrou.acquire(blocking=False):
            return
        try:
            self._pull()
            self._dernier_pull = maintenant
        finally:
            self._verrou.release()

    def enregistrer(self, chemins: list[Path], message: str) -> str | None:
        """Ajoute, committe et pousse les chemins donnés. Renvoie None si poussé, sinon un message d'attente."""
        if not self.actif:
            return None
        with self._verrou:
            self._pull()
            try:
                self._git("add", "--", *(str(c) for c in chemins))
                self._git("commit", "-m", f"{message}\n\n{TRAILER}")
                resultat_push = self._git("push")
            except Exception:
                _logger.exception("échec de l'enregistrement git (add/commit/push)")
                return MESSAGE_NON_ENVOYE
            if resultat_push.returncode == 0:
                return None
            _logger.error("git push a échoué : %s", resultat_push.stderr.decode(errors="replace"))
            return MESSAGE_NON_ENVOYE
