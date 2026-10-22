import shutil

from fastapi.testclient import TestClient

from claude_toolkit.web.app import create_app


def client(root):
    return TestClient(create_app(root))


def test_accueil_liste(resources_root):
    r = client(resources_root).get("/")
    assert r.status_code == 200
    assert "pr-reviewer" in r.text and "ig-reel-writer" in r.text
    assert "Je veux…" in r.text


def test_accueil_recherche(resources_root):
    r = client(resources_root).get("/?q=relire+PR")
    assert "pr-reviewer" in r.text
    assert "ig-reel-writer" not in r.text


def test_cartes_fragment(resources_root):
    r = client(resources_root).get("/cartes?type=mcp")
    assert "<html" not in r.text
    assert "playwright-mcp" in r.text


def test_fiche(resources_root):
    r = client(resources_root).get("/r/pr-reviewer")
    assert r.status_code == 200
    for attendu in ("🎯 Utilise-le quand…", "Installer", "/plugin install pr-reviewer@obra", "📋 copier"):
        assert attendu in r.text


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


def test_catalogue_vide(tmp_path):
    r = client(tmp_path).get("/")
    assert r.status_code == 200
    assert "Ta boîte est vide" in r.text


def test_recherche_sans_resultat(resources_root):
    r = client(resources_root).get("/?q=zzzqqq")
    assert "Rien pour" in r.text


def test_rechargement(resources_root):
    c = client(resources_root)
    assert "phrase modifiée" not in c.get("/").text
    fiche = resources_root / "resources" / "pr-reviewer" / "fiche.md"
    txt = fiche.read_text().replace("tu veux qu'une PR soit relue avant de la merger", "phrase modifiée")
    fiche.write_text(txt)
    assert "phrase modifiée" in c.get("/").text


def test_api_search(resources_root):
    r = client(resources_root).get("/api/search?q=relire+PR")
    assert r.status_code == 200
    assert r.json()[0]["id"] == "pr-reviewer"


def test_manifest_et_statiques(resources_root):
    c = client(resources_root)
    assert c.get("/static/manifest.webmanifest").json()["name"] == "Toolkit"
    assert c.get("/static/atelier.css").status_code == 200
