import json
from datetime import date

from claude_toolkit.catalog import Catalog
from claude_toolkit.veille import charger_veille, repos_suivis, verifier


def test_repos_suivis(resources_root):
    fiches = Catalog.load(resources_root).fiches
    fiches[0].installer.append("/plugin marketplace add obra/superpowers-marketplace")
    repos = repos_suivis(fiches)
    assert "obra/pr-reviewer" in repos
    assert "obra/superpowers-marketplace" in repos
    assert fiches[0].id in repos["obra/superpowers-marketplace"]


def _faux_github(arbre, pushed="2026-10-20T10:00:00Z"):
    def get(chemin):
        if chemin.endswith("/git/trees/main?recursive=1"):
            fichiers = arbre if "/obra/pr-reviewer/" in chemin else []
            return {"tree": [{"path": p, "type": "blob"} for p in fichiers]}
        return {"pushed_at": pushed, "default_branch": "main", "html_url": "https://github.com/o/r"}

    return get


def test_verifier_trouve_les_nouveaux_skills_et_les_mises_a_jour(resources_root, tmp_path):
    fiches = Catalog.load(resources_root).fiches
    arbre = ["skills/pr-reviewer/SKILL.md", "skills/nouveau-truc/SKILL.md", "README.md"]
    etat = verifier(fiches, tmp_path, _faux_github(arbre), aujourd_hui=date(2026, 10, 23))
    repo = next(r for r in etat["repos"] if r["repo"] == "obra/pr-reviewer")
    assert [n["nom"] for n in repo["nouveaux"]] == ["nouveau-truc"]
    assert repo["nouveaux"][0]["url"] == "https://github.com/obra/pr-reviewer/tree/main/skills/nouveau-truc"
    assert repo["maj"] is True  # poussé le 20/10, fiche mise à jour le 01/10
    assert etat["nb_nouveaux"] == 1
    assert json.loads((tmp_path / "veille.json").read_text())["verifie_le"] == "2026-10-23"
    assert charger_veille(tmp_path)["nb_nouveaux"] == 1


def test_verifier_garde_les_erreurs_par_repo(resources_root, tmp_path):
    def get(chemin):
        raise RuntimeError("GitHub limite les requêtes")

    etat = verifier(Catalog.load(resources_root).fiches, tmp_path, get, aujourd_hui=date(2026, 10, 23))
    assert all(r["erreur"] for r in etat["repos"])
    assert etat["nb_nouveaux"] == 0


def test_charger_veille_absente(tmp_path):
    assert charger_veille(tmp_path) is None
