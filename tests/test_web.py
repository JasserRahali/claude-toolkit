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


def _avec_fichiers(root, *noms):
    dossier = root / "resources" / "pr-reviewer"
    fiche = dossier / "fiche.md"
    liste = "".join(f"  - {n}\n" for n in noms)
    fiche.write_text(fiche.read_text().replace("note:", f"fichiers:\n{liste}note:", 1))
    for n in noms:
        (dossier / n).write_bytes(b"<svg onload=alert(1)>")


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


def test_lang_query_renders_language_and_persists_cookie(resources_root):
    r = client(resources_root).get("/?lang=en")
    assert r.status_code == 200
    assert '<html lang="en"' in r.text
    assert "What do you want to do" in r.text
    assert "tk-lang=en" in r.headers["set-cookie"]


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


def test_carte_entièrement_cliquable(resources_root):
    r = client(resources_root).get("/s/review")
    assert 'data-card-href="/r/pr-reviewer"' in r.text
    assert 'aria-label="Ouvrir PR Reviewer"' in r.text


def test_supprimer_fiche(resources_root):
    r = client(resources_root).post("/r/pr-reviewer/supprimer", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/?annule=")
    assert not (resources_root / "resources" / "pr-reviewer").exists()


def test_ajouter_situation(resources_root):
    r = client(resources_root).post(
        "/situations",
        data={
            "id": "ship",
            "emoji": "🚢",
            "titre_fr": "Livrer une app",
            "titre_en": "Ship an app",
            "sous_fr": "Déployer sans stress",
            "sous_en": "Deploy without stress",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"] == "/"
    contenu = (resources_root / "situations.yaml").read_text(encoding="utf-8")
    assert "id: ship" in contenu
    assert "Ship an app" in contenu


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
    html = c.get("/").text
    assert "/static/toolkit.css?v=7" in html
    assert "/static/toolkit.js?v=7" in html


def test_fichiers_entetes_et_inline(resources_root):
    _avec_fichiers(resources_root, "a.pdf", "b.svg", "c.html")
    c = client(resources_root)
    r = c.get("/r/pr-reviewer/fichiers/a.pdf")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["content-security-policy"] == "sandbox"
    assert "attachment" not in r.headers.get("content-disposition", "")
    for nom in ("b.svg", "c.html"):
        r = c.get(f"/r/pr-reviewer/fichiers/{nom}")
        assert r.headers["content-disposition"].startswith("attachment")
        assert r.headers["x-content-type-options"] == "nosniff"


def test_api_n_invalide(resources_root):
    c = client(resources_root)
    assert c.get("/api/search?n=0").status_code == 422
    assert c.get("/api/search?n=101").status_code == 422


def test_signature_fiche_supprimee(resources_root, monkeypatch):
    from pathlib import Path

    from claude_toolkit.web import app as appmod

    reel = Path.stat

    def stat(self, *a, **k):
        if self.parent.name == "pr-reviewer" and self.name == "fiche.md":
            raise FileNotFoundError
        return reel(self, *a, **k)

    monkeypatch.setattr(Path, "stat", stat)
    appmod._signature(resources_root)


def test_situations_yaml_malformee_page_erreur_lisible(resources_root):
    (resources_root / "situations.yaml").write_text(
        "- id: debug\n  emoji: \"🐛\"\n", encoding="utf-8"
    )
    r = client(resources_root).get("/")
    assert r.status_code == 500
    assert "Traceback" not in r.text
    assert "titre" in r.text
