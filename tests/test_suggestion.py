from claude_toolkit.catalog import Catalog
from claude_toolkit.situations import charger_situations
from claude_toolkit.suggestion import suggerer


def _ctx(root):
    return Catalog.load(root).fiches, charger_situations(root)


def test_reel_instagram_va_dans_insta(resources_root):
    fiches, situations = _ctx(resources_root)
    res = suggerer(fiches, situations, "Script de reel pour Instagram", source_type="reel")
    assert res[0][0] == "insta"


def test_relecture_de_pr(resources_root):
    fiches, situations = _ctx(resources_root)
    assert suggerer(fiches, situations, "un outil pour relire les PR github")[0][0] == "review"


def test_vocabulaire_des_fiches_existantes(resources_root):
    fiches, situations = _ctx(resources_root)
    # « navigateur » n'apparaît que dans la fiche playwright-mcp, rangée dans debug.
    assert suggerer(fiches, situations, "piloter un navigateur")[0][0] == "debug"


def test_rien_a_suggerer(resources_root):
    fiches, situations = _ctx(resources_root)
    assert suggerer(fiches, situations, "zzz qqq") == []
    assert suggerer(fiches, situations, "") == []
