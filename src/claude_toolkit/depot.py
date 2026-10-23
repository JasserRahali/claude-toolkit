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

    def _pull(self) -> bool:
        """Tire le dépôt (rebase + autostash). Renvoie True si le pull a réussi, False sinon.

        En cas d'échec (y compris conflit de rebase), abandonne un rebase resté bloqué pour
        laisser le dépôt dans un état sain.
        """
        try:
            resultat = self._git("pull", "--rebase", "--autostash")
        except Exception:
            _logger.exception("échec du git pull")
            self._abandonner_rebase_bloque()
            return False
        if resultat.returncode != 0:
            _logger.error("git pull a échoué : %s", resultat.stderr.decode(errors="replace"))
            self._abandonner_rebase_bloque()
            return False
        return True

    def _conflits_presents(self) -> bool:
        """Vrai si le dépôt a des chemins non fusionnés (signe de marqueurs de conflit potentiels)."""
        try:
            resultat = self._git("diff", "--name-only", "--diff-filter=U")
        except Exception:
            _logger.exception("échec de la détection de conflits")
            return True
        return bool(resultat.stdout.decode(errors="replace").strip())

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
        """Committe localement les chemins donnés, tire, puis pousse.

        Committer *avant* de tirer garantit que la fiche qu'on vient d'écrire est toujours
        préservée dans un commit local, et qu'aucun pop d'autostash ne peut laisser de
        marqueurs de conflit dans l'arbre de travail (il n'y a plus rien à stasher : l'arbre
        est propre au moment du pull). Un conflit de rebase (divergence réelle avec le remote)
        est abandonné par _pull() via _abandonner_rebase_bloque(), ce qui restaure le commit
        local tel quel, sans jamais pousser ni committer de marqueurs.
        Renvoie None si poussé, sinon un message d'attente (le commit local reste en place).
        """
        if not self.actif:
            return None
        with self._verrou:
            try:
                self._git("add", "-A", "--", *(str(c) for c in chemins))
                self._git("commit", "-m", f"{message}\n\n{TRAILER}")
            except Exception:
                _logger.exception("échec du commit local git (add/commit)")
                return MESSAGE_NON_ENVOYE
            if not self._pull() or self._conflits_presents():
                return MESSAGE_NON_ENVOYE
            try:
                resultat_push = self._git("push")
            except Exception:
                _logger.exception("échec du push git")
                return MESSAGE_NON_ENVOYE
            if resultat_push.returncode == 0:
                return None
            _logger.error("git push a échoué : %s", resultat_push.stderr.decode(errors="replace"))
            return MESSAGE_NON_ENVOYE
