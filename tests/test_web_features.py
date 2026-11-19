"""Fonctionnalités du site : annuler, favoris, récents, PWA, ordre, déplacements, guides, palette,
suggestion, veille GitHub, kits, API de capture, aide."""

import json
import re

from fastapi.testclient import TestClient

from claude_toolkit.catalog import Catalog
from claude_toolkit.situations import charger_situations
from claude_toolkit.web.app import create_app


def client(root, **kw):
    return TestClient(create_app(root, data_dir=root / "data", **kw))


def _deux_commandes(root):
    fiche = root / "resources" / "pr-reviewer" / "fiche.md"
    fiche.write_text(
        fiche.read_text().replace(
            "  - /plugin install pr-reviewer@obra\n",
            "  - /plugin marketplace add obra/marketplace\n  - /plugin install pr-reviewer@obra\n",
        )
    )


# 1. Annuler une suppression


def test_supprimer_puis_annuler(resources_root):
    c = client(resources_root)
    r = c.post("/r/pr-reviewer/supprimer", data={"retour": "/s/review"}, follow_redirects=False)
    assert r.status_code == 303
    assert re.fullmatch(r"/s/review\?annule=[0-9a-f]{32}", r.headers["location"])
    page = c.get(r.headers["location"]).text
    jeton = r.headers["location"].rsplit("=", 1)[1]
    assert f'action="/corbeille/{jeton}/restaurer"' in page
    assert "PR Reviewer" in page
    r = c.post(f"/corbeille/{jeton}/restaurer", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/r/pr-reviewer"
    assert (resources_root / "resources" / "pr-reviewer" / "fiche.md").is_file()


def test_supprimer_retour_externe_ignore(resources_root):
    r = client(resources_root).post(
        "/r/pr-reviewer/supprimer", data={"retour": "//evil.example/x"}, follow_redirects=False
    )
    assert r.headers["location"].startswith("/?annule=")


def test_restaurer_jeton_inconnu(resources_root):
    r = client(resources_root).post("/corbeille/" + "0" * 32 + "/restaurer", follow_redirects=False)
    assert r.status_code == 410


def test_plus_de_confirmation_bloquante(resources_root):
    assert "data-confirm" not in client(resources_root).get("/s/review").text


# 2. Favoris et récents


def test_favori_json_et_formulaire(resources_root):
    c = client(resources_root)
    r = c.post("/r/pr-reviewer/favori", headers={"Accept": "application/json"})
    assert r.json() == {"favori": False}
    r = c.post("/r/pr-reviewer/favori", data={"retour": "/s/review"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/s/review"
    assert Catalog.load(resources_root).get("pr-reviewer").favori is True


def test_accueil_montre_les_favoris(resources_root):
    page = client(resources_root).get("/").text
    assert 'aria-labelledby="fav-titre"' in page
    assert 'href="/r/pr-reviewer"' in page


def test_carte_a_une_etoile(resources_root):
    page = client(resources_root).get("/s/review").text
    assert 'action="/r/pr-reviewer/favori"' in page
    assert 'aria-pressed="true"' in page


def test_fragment_recents(resources_root):
    r = client(resources_root).get("/fragments/recents?ids=playwright-mcp,inconnu,pr-reviewer")
    assert r.status_code == 200
    assert r.text.index("/r/playwright-mcp") < r.text.index("/r/pr-reviewer")
    assert "inconnu" not in r.text


# 3. Recherche surlignée


def test_recherche_surligne(resources_root):
    page = client(resources_root).get("/chercher?q=reviewer").text
    assert "<mark>Reviewer</mark>" in page
    assert 'aria-label="Ouvrir PR Reviewer"' in page


# 4. PWA


def test_pwa(resources_root):
    c = client(resources_root)
    sw = c.get("/sw.js")
    assert sw.status_code == 200
    assert "javascript" in sw.headers["content-type"]
    assert sw.headers["service-worker-allowed"] == "/"
    assert c.get("/hors-ligne").status_code == 200
    page = c.get("/").text
    assert 'rel="apple-touch-icon" href="/static/apple-touch-icon.png"' in page
    assert c.get("/static/apple-touch-icon.png").status_code == 200
    manifest = c.get("/static/manifest.webmanifest").json()
    assert any(i["sizes"] == "512x512" for i in manifest["icons"])


# 5. Tout copier


def test_tout_copier(resources_root):
    _deux_commandes(resources_root)
    c = client(resources_root)
    attendu = 'data-copier="/plugin marketplace add obra/marketplace\n/plugin install pr-reviewer@obra"'
    assert attendu in c.get("/s/review").text
    assert attendu in c.get("/r/pr-reviewer").text


# 6. Ordre des situations


def test_reordonner(resources_root):
    c = client(resources_root)
    page = c.get("/situations/ordre").text
    assert "Corriger un bug" in page and 'name="ordre"' in page
    ids = [s.id for s in charger_situations(resources_root)]
    r = c.post("/situations/ordre", data={"ordre": list(reversed(ids))}, follow_redirects=False)
    assert r.status_code == 303
    accueil = c.get("/").text
    assert accueil.index("/s/comprendre") < accueil.index("/s/debug")


def test_reordonner_invalide(resources_root):
    r = client(resources_root).post("/situations/ordre", data={"ordre": ["debug"]})
    assert r.status_code == 422


# 7. Déplacer plusieurs outils


def test_mode_selection(resources_root):
    page = client(resources_root).get("/s/review").text
    assert 'name="ids" value="pr-reviewer"' in page
    assert 'action="/s/review/deplacer"' in page
    assert '<option value="debug">' in page
    assert '<option value="review">' not in page


def test_deplacer_plusieurs(resources_root):
    r = client(resources_root).post(
        "/s/review/deplacer", data={"ids": ["pr-reviewer"], "vers": "debug"}, follow_redirects=False
    )
    assert r.status_code == 303 and r.headers["location"] == "/s/debug?deplaces=1"
    assert Catalog.load(resources_root).get("pr-reviewer").situations == ["debug"]


# 8. Apprendre


def test_apprendre(resources_root):
    c = client(resources_root)
    page = c.get("/apprendre").text
    assert 'href="/apprendre/pr-reviewer"' in page
    assert 'href="/apprendre/t/skill"' in page
    guide = c.get("/apprendre/pr-reviewer").text
    assert "/plugin install pr-reviewer@obra" in guide and "fais relire ma branche" in guide
    assert c.get("/apprendre/t/skill").status_code == 200
    assert c.get("/apprendre/t/inconnu").status_code == 404
    assert c.get("/apprendre/inconnu").status_code == 404


# 9 et 14. Progression et déplacement rapide après une capture


def test_capture_montre_la_progression(resources_root):
    page = client(resources_root).get("/ajouter?texte=un+outil").text
    assert 'class="flux"' in page


def test_range_propose_de_deplacer(resources_root):
    page = client(resources_root).get("/s/review?range=pr-reviewer").text
    assert "Relire du code" in page
    assert 'action="/r/pr-reviewer/deplacer"' in page
    assert 'name="vers" value="debug"' in page


def test_deplacer_une_fiche(resources_root):
    r = client(resources_root).post(
        "/r/pr-reviewer/deplacer", data={"depuis": "review", "vers": "debug"}, follow_redirects=False
    )
    assert r.headers["location"] == "/s/debug?range=pr-reviewer"


# 10. Palette


def test_api_palette(resources_root):
    data = client(resources_root).get("/api/palette").json()
    assert len(data["situations"]) == 7
    assert any(f["u"] == "/r/pr-reviewer" for f in data["fiches"])
    assert any(a["u"] == "/ajouter" for a in data["actions"])


# 11. Suggestion


def test_suggestion_preselectionnee(resources_root):
    page = client(resources_root).get("/ajouter?texte=script+de+reel+instagram").text
    assert re.search(r'value="insta"\s+checked', page)
    assert "Suggéré" in page


def test_pas_de_suggestion_en_modification(resources_root):
    page = client(resources_root).get("/r/pr-reviewer/modifier").text
    assert "Suggéré" not in page


# 12. Veille GitHub


def test_veille(resources_root, monkeypatch):
    from claude_toolkit import veille

    def faux():
        def get(chemin):
            if "/git/trees/" in chemin:
                return {"tree": [{"path": "skills/super-truc/SKILL.md"}]}
            return {"pushed_at": "2026-10-20T00:00:00Z", "default_branch": "main"}

        return get

    monkeypatch.setattr(veille, "client_github", faux)
    c = client(resources_root)
    assert "Vérifier" in c.get("/veille").text
    r = c.post("/veille", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/veille"
    page = c.get("/veille").text
    assert "super-truc" in page
    assert "/ajouter?url=https%3A//github.com/" in page
    assert 'href="/veille"' in c.get("/").text


# 13. Kits


def test_kit_export_import(resources_root):
    c = client(resources_root)
    r = c.get("/s/review/kit.json")
    assert r.headers["content-disposition"].startswith("attachment")
    kit = r.json()
    assert kit["format"] == "toolkit-kit"
    assert "data-partager" in c.get("/s/review").text
    assert c.get("/importer").status_code == 200
    apercu = c.post("/importer", data={"texte": json.dumps(kit)})
    assert apercu.status_code == 200 and "PR Reviewer" in apercu.text
    r = c.post(
        "/importer/confirmer", data={"kit": json.dumps(kit), "ids": ["pr-reviewer"]}, follow_redirects=False
    )
    assert r.status_code == 303 and r.headers["location"] == "/s/review?importes=1"
    assert Catalog.load(resources_root).get("pr-reviewer-2") is not None


def test_import_invalide(resources_root):
    r = client(resources_root).post("/importer", data={"texte": "{}"})
    assert r.status_code == 422


# 14. API de capture


def test_api_capture_suggere(resources_root):
    r = client(resources_root).post("/api/capture", json={"texte": "un skill pour relire les PR github"})
    data = r.json()
    assert r.status_code == 200 and data["range"] is False
    assert data["suggestions"][0]["id"] == "review"
    assert data["ranger_url"].startswith("/ajouter?texte=")


def test_api_capture_range(resources_root):
    r = client(resources_root).post(
        "/api/capture", json={"texte": "Un outil pour relire les PR github", "situation": "auto", "nom": "Super outil"}
    )
    data = r.json()
    assert data["range"] is True
    assert data["url"] == "/r/super-outil"
    assert data["deplacer"] and all("action" in d for d in data["deplacer"])
    assert Catalog.load(resources_root).get("super-outil") is not None


def test_api_capture_sans_contenu(resources_root):
    assert client(resources_root).post("/api/capture", json={}).status_code == 422


# 15. Aide


def test_aide(resources_root):
    c = client(resources_root)
    assert "Bienvenue" in c.get("/aide").text
    page = c.get("/").text
    assert 'href="/aide"' in page and 'id="aide-dialog"' in page
    assert "Welcome" in c.get("/aide?lang=en").text


def test_erreurs_html_echappees(resources_root):
    c = client(resources_root)
    r = c.post("/r/pr-reviewer/deplacer", data={"depuis": "review", "vers": "<script>x</script>"})
    assert "<script>" not in r.text


# Annuaires : listes de référence épinglées sur l'accueil


def test_type_annuaire_valide():
    from claude_toolkit.fiche import TYPES

    assert "annuaire" in TYPES


def test_accueil_montre_les_annuaires(resources_root):
    fiche = resources_root / "resources" / "playwright-mcp" / "fiche.md"
    texte = fiche.read_text()
    fiche.write_text(re.sub(r"(?m)^type: .*$", "type: annuaire", texte, count=1))
    page = client(resources_root).get("/").text
    assert 'aria-labelledby="ann-titre"' in page
    section = page.split('aria-labelledby="ann-titre"', 1)[1].split("</section>", 1)[0]
    assert 'href="/r/playwright-mcp"' in section
    assert 'href="/r/pr-reviewer"' not in section


def test_accueil_sans_annuaire_pas_de_section(resources_root):
    page = client(resources_root).get("/").text
    assert 'aria-labelledby="ann-titre"' not in page
