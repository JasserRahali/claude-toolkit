import dataclasses

import pytest

from claude_toolkit.fiche import (
    Source,
    FicheError,
    load_fiche,
    parse_fiche,
    render_fiche,
    validate_fiche,
)

IDS = ["pr-reviewer", "playwright-mcp", "ig-reel-writer"]


def charge(root, id):
    return load_fiche(root / "resources" / id)


def test_parse_fiche_complete(resources_root):
    f = charge(resources_root, "pr-reviewer")
    assert f.type == "skill"
    assert f.favori is True
    assert f.domaines == ["java", "code-review", "github"]
    assert f.source[0].type == "reel"
    assert f.corps.strip()


@pytest.mark.parametrize("id", IDS)
def test_round_trip(resources_root, id):
    f = charge(resources_root, id)
    assert parse_fiche(render_fiche(f), f.id) == f


def test_yaml_invalide_leve_FicheError():
    with pytest.raises(FicheError):
        parse_fiche("---\nnom: [oups\n---\ncorps", "x")


def test_sans_front_matter_leve_FicheError():
    with pytest.raises(FicheError):
        parse_fiche("# juste du texte", "x")


@pytest.mark.parametrize("id", IDS)
def test_validate_ok(resources_root, id):
    assert validate_fiche(charge(resources_root, id)) == []


@pytest.mark.parametrize(
    "changes",
    [
        {"type": "truc"},
        {"statut": "fini"},
        {"quand": ""},
        {"quand": "x" * 201},
        {"fait": ["a", "b", "c", "d"]},
        {"id": "PR_Reviewer"},
        {"domaines": ["Code Review"]},
        {"source": [Source(type="tiktok", url="https://x.y")]},
    ],
)
def test_validate_erreurs(resources_root, changes):
    f = dataclasses.replace(charge(resources_root, "pr-reviewer"), **changes)
    assert validate_fiche(f)


def test_nom_null_signale_par_validation():
    f = parse_fiche("---\nnom:\ntype: skill\nquand: x\nstatut: a-tester\n---\n", "x")
    assert f.nom == ""
    assert "nom obligatoire" in validate_fiche(f)


def test_favori_non_booleen_leve_FicheError():
    with pytest.raises(FicheError):
        parse_fiche('---\nnom: A\nfavori: "non"\n---\n', "x")


def test_source_sans_url_signalee():
    f = parse_fiche("---\nnom: A\nsource:\n  - type: github\n---\n", "x")
    assert "source sans url" in validate_fiche(f)


def test_liste_erreur_nomme_le_champ():
    import pytest

    from claude_toolkit.fiche import FicheError, parse_fiche

    with pytest.raises(FicheError, match="domaines : une liste est attendue"):
        parse_fiche("---\nnom: a\ntype: skill\nquand: x\nstatut: garde\ndomaines: pr\n---\n", "a")


def test_slug():
    from claude_toolkit.fiche import slug

    assert slug("Café Crème") == "cafe-creme"
    assert slug("  --Hello__World!! ") == "hello-world"


def test_champs_v2_aller_retour():
    texte = (
        "---\nnom: A\ntype: skill\nquand: x\nstatut: garde\n"
        "situations: [debug]\nmeilleur: [debug]\ncomment: \"Dis : « debug »\"\n---\n"
    )
    f = parse_fiche(texte, "a")
    assert f.situations == ["debug"]
    assert f.meilleur == ["debug"]
    assert f.comment == "Dis : « debug »"
    f2 = parse_fiche(render_fiche(f), "a")
    assert f2 == f

    sans = parse_fiche("---\nnom: A\ntype: skill\nquand: x\nstatut: garde\n---\n", "a")
    assert sans.situations == []
    assert sans.meilleur == []
    assert sans.comment == ""
    rendu = render_fiche(sans)
    assert "situations" not in rendu
    assert "meilleur" not in rendu
    assert "comment" not in rendu
    assert "mot" not in rendu


def test_statut_a_completer_exige_mot():
    f = parse_fiche("---\nnom: A\ntype: skill\nquand: x\nstatut: a-completer\n---\n", "a")
    assert "« mot » obligatoire quand le statut est a-completer" in validate_fiche(f)


def test_meilleur_hors_situations():
    f = parse_fiche(
        "---\nnom: A\ntype: skill\nquand: x\nstatut: garde\nsituations: [debug]\nmeilleur: [review]\n---\n",
        "a",
    )
    assert "meilleur « review » absent de situations" in validate_fiche(f)


def test_situation_pas_kebab():
    f = parse_fiche(
        '---\nnom: A\ntype: skill\nquand: x\nstatut: garde\nsituations: ["Debug"]\n---\n',
        "a",
    )
    assert "situation « Debug » invalide : kebab-case minuscule" in validate_fiche(f)
