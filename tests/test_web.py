from fastapi.testclient import TestClient

from claude_toolkit.web import i18n
from claude_toolkit.web.app import create_app

TITRES_FR = [
    "Corriger un bug",
    "Coder une feature",
    "Relire du code",
    "Trouver une mission",
    "Poster sur Instagram",
    "Créer mon skill",
    "Comprendre une app",
]


def client(root):
    return TestClient(create_app(root))


def _ajouter_fiche(root, id, contenu):
    dossier = root / "resources" / id
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "fiche.md").write_text(contenu, encoding="utf-8")


def test_accueil_situations(resources_root):
    r = client(resources_root).get("/")
    assert r.status_code == 200
    assert "Tu veux faire quoi" in r.text
    for titre in TITRES_FR:
        assert titre in r.text
    assert "/s/debug" in r.text


def test_accueil_en_sombre_clair(resources_root):
    c = client(resources_root)
    c.cookies.update({"tk-lang": "en", "tk-theme": "light"})
    r = c.get("/")
    assert '<html lang="en" data-theme="light"' in r.text
    assert "What do you want to do" in r.text


def test_cookie_invalide_defaut(resources_root):
    c = client(resources_root)
    c.cookies.update({"tk-lang": "xx", "tk-theme": "rose"})
    r = c.get("/")
    assert '<html lang="fr" data-theme="dark"' in r.text


def test_situation_meilleur_puis_autres(resources_root):
    _ajouter_fiche(
        resources_root,
        "receiving-review",
        "---\n"
        "nom: Receiving Review\n"
        "type: skill\n"
        'quand: "tu traites les commentaires d\'une review"\n'
        "statut: garde\n"
        "installer:\n"
        "  - /plugin install receiving@obra\n"
        "situations: [review]\n"
        "origine: trouve\n"
        "---\n"
        "# Receiving\n",
    )
    r = client(resources_root).get("/s/review")
    assert r.status_code == 200
    idx_best = r.text.find("PR Reviewer")
    idx_aussi = r.text.find("Aussi utile")
    assert 0 <= idx_best < idx_aussi
    assert 'data-copier="/plugin install pr-reviewer@obra"' in r.text


def test_situation_inconnue_404(resources_root):
    assert client(resources_root).get("/s/nope").status_code == 404


def test_bandeau_a_completer(resources_root):
    assert "à compléter" not in client(resources_root).get("/").text
    _ajouter_fiche(
        resources_root,
        "reel-attente",
        "---\n"
        "nom: Reel en attente\n"
        "type: skill\n"
        'quand: "x"\n'
        "statut: a-completer\n"
        "mot: MIGRATE\n"
        "origine: moi\n"
        "---\n",
    )
    assert "1 reel à compléter" in client(resources_root).get("/").text


def test_chercher(resources_root):
    r = client(resources_root).get("/chercher?q=relire+PR")
    assert r.status_code == 200
    assert "pr-reviewer" in r.text
    assert "ig-reel-writer" not in r.text


def test_textes_bilingues():
    assert i18n.TEXTES
    for cle, valeurs in i18n.TEXTES.items():
        assert "fr" in valeurs and valeurs["fr"].strip(), cle
        assert "en" in valeurs and valeurs["en"].strip(), cle


def test_t_cle_inconnue():
    import pytest

    with pytest.raises(KeyError):
        i18n.t("cle-qui-nexiste-pas", "fr")


def test_fiche(resources_root):
    r = client(resources_root).get("/r/pr-reviewer")
    assert r.status_code == 200
    assert "PR Reviewer" in r.text
    assert "/plugin install pr-reviewer@obra" in r.text
    assert 'href="/r/pr-reviewer/modifier"' in r.text


def test_fiche_inconnue_404(resources_root):
    assert client(resources_root).get("/r/nope").status_code == 404


def test_fichiers_traversal(resources_root):
    dossier = resources_root / "resources" / "pr-reviewer"
    fiche = dossier / "fiche.md"
    fiche.write_text(fiche.read_text().replace("note:", "fichiers:\n  - guide.pdf\nnote:", 1))
    (dossier / "guide.pdf").write_bytes(b"%PDF-1.4 test")
    c = client(resources_root)
    assert c.get("/r/pr-reviewer/fichiers/guide.pdf").status_code == 200
    assert c.get("/r/pr-reviewer/fichiers/..%2F..%2Fpyproject.toml").status_code == 404
    assert c.get("/r/pr-reviewer/fichiers/%2e%2e/%2e%2e/pyproject.toml").status_code == 404
    assert c.get("/r/pr-reviewer/fichiers/absent.pdf").status_code == 404
    assert c.get("/r/pr-reviewer/fichiers/fiche.md").status_code == 404


def test_xss_echappe(resources_root):
    fiche = resources_root / "resources" / "pr-reviewer" / "fiche.md"
    txt = fiche.read_text()
    txt = txt.replace("note: Marche très bien sur les gros diffs.", 'note: "<script>alert(1)</script>"')
    txt += "\n<img src=x onerror=alert(1)>\n"
    fiche.write_text(txt)
    r = client(resources_root).get("/r/pr-reviewer")
    assert "&lt;script&gt;" in r.text
    assert "<script>alert" not in r.text
    assert "<img src=x" not in r.text


def test_api_search(resources_root):
    r = client(resources_root).get("/api/search?q=relire+PR")
    assert r.status_code == 200
    assert r.json()[0]["id"] == "pr-reviewer"


def test_manifest_et_statiques(resources_root):
    c = client(resources_root)
    assert c.get("/static/manifest.webmanifest").json()["name"] == "Toolkit"
    assert c.get("/static/toolkit.css").status_code == 200
