from pathlib import Path

from claude_toolkit.catalog import Catalog


def _ecrire(root: Path, id: str, contenu: str) -> None:
    d = root / "resources" / id
    d.mkdir(parents=True)
    (d / "fiche.md").write_text(contenu, encoding="utf-8")


def test_charge_les_fixtures(resources_root):
    c = Catalog.load(resources_root)
    assert [f.id for f in c.fiches] == sorted(f.id for f in c.fiches)
    assert len(c.fiches) == 3
    assert c.erreurs == []


def test_fiche_cassee_ignoree(resources_root):
    _ecrire(resources_root, "casse", "---\ntype: [\n---\n")
    c = Catalog.load(resources_root)
    assert len(c.fiches) == 3
    assert len(c.erreurs) == 1
    assert str(c.erreurs[0][0]).endswith("casse/fiche.md")


def test_fiche_invalide_ignoree(resources_root):
    _ecrire(resources_root, "invalide", "---\nnom: X\ntype: skill\nquand: Quand.\nstatut: fini\n---\n")
    c = Catalog.load(resources_root)
    assert len(c.fiches) == 3
    assert len(c.erreurs) == 1
    assert "statut" in c.erreurs[0][1]


def test_repo_vide(tmp_path):
    c = Catalog.load(tmp_path)
    assert c.fiches == []
    assert c.erreurs == []


def test_get(resources_root):
    c = Catalog.load(resources_root)
    assert c.get("pr-reviewer").id == "pr-reviewer"
    assert c.get("inconnu") is None


def test_dossier(resources_root):
    c = Catalog.load(resources_root)
    assert c.dossier("pr-reviewer") == resources_root / "resources" / "pr-reviewer"


def test_domaines_comptes(resources_root):
    c = Catalog.load(resources_root)
    attendu = {}
    for f in c.fiches:
        for d in f.domaines:
            attendu[d] = attendu.get(d, 0) + 1
    res = c.domaines()
    assert dict(res) == attendu
    assert res == sorted(res, key=lambda t: (-t[1], t[0]))
