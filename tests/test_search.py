from claude_toolkit.catalog import Catalog
from claude_toolkit.search import normaliser, search


def _f(root):
    return Catalog.load(root).fiches


def test_requete_naturelle(resources_root):
    assert search(_f(resources_root), "Je veux relire une PR")[0].fiche.id == "pr-reviewer"


def test_relire_pr_exclut_les_autres(resources_root):
    assert [h.fiche.id for h in search(_f(resources_root), "relire PR")] == ["pr-reviewer"]


def test_accents(resources_root):
    f = _f(resources_root)
    assert search(f, "créer script reel")[0].fiche.id == "ig-reel-writer"
    assert search(f, "creer script réel")[0].fiche.id == "ig-reel-writer"


def test_faute(resources_root):
    assert "pr-reviewer" in [h.fiche.id for h in search(_f(resources_root), "reveiw")]


def test_rien_ne_correspond(resources_root):
    assert search(_f(resources_root), "zzzz") == []


def test_requete_vide_tout(resources_root):
    hits = search(_f(resources_root))
    assert len(hits) == 3
    assert hits[0].fiche.id == "pr-reviewer"


def test_filtre_type(resources_root):
    assert [h.fiche.id for h in search(_f(resources_root), types={"mcp"})] == ["playwright-mcp"]


def test_ecarte_cache_par_defaut(resources_root):
    f = _f(resources_root)
    next(x for x in f if x.id == "ig-reel-writer").statut = "ecarte"
    assert "ig-reel-writer" not in [h.fiche.id for h in search(f)]
    assert "ig-reel-writer" in [h.fiche.id for h in search(f, statuts={"ecarte"})]


def test_normaliser():
    assert normaliser("Écrire, une Légende!") == "ecrire une legende"


def test_mot_court_exact_seulement():
    from datetime import date

    from claude_toolkit.fiche import Fiche
    from claude_toolkit.search import search

    def f(id, quand, domaines=()):
        return Fiche(id=id, nom=id, type="skill", quand=quand, statut="garde", domaines=list(domaines),
                     ajoute_le=date(2026, 1, 1))

    fiches = [f("prof", "Score a profile"), f("rev", "Review", ["pr"]), f("rev2", "Relire la PR")]
    assert {h.fiche.id for h in search(fiches, "pr")} == {"rev", "rev2"}


def test_catalogue_reel():
    from pathlib import Path

    import pytest

    from claude_toolkit.catalog import Catalog
    from claude_toolkit.search import search

    racine = Path(__file__).resolve().parent.parent
    if not (racine / "resources").is_dir():
        pytest.skip("pas de catalogue réel")
    cat = Catalog.load(racine)
    top = [h.fiche.id for h in search(cat.fiches, "relire une PR")[:3]]
    assert {"requesting-code-review", "receiving-code-review"} & set(top)
    assert search(cat.fiches, "caption insta")[0].fiche.id == "ig-caption"
