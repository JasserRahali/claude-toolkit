"""Formulaire de rangement et fiche : type en puces, erreurs par champ, doublons en direct, aperçu, tags."""

from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from claude_toolkit.catalog import Catalog
from claude_toolkit.rangement import Formulaire, ranger, trouver_doublons
from claude_toolkit.web.app import create_app

AUJ = date(2026, 1, 15)


def client(root):
    return TestClient(create_app(root, data_dir=root / "data"))


def _deux_commandes(root):
    fiche = root / "resources" / "pr-reviewer" / "fiche.md"
    fiche.write_text(
        fiche.read_text().replace(
            "  - /plugin install pr-reviewer@obra\n",
            "  - /plugin marketplace add obra/marketplace\n  - /plugin install pr-reviewer@obra\n",
        )
    )


def test_type_en_puces_radio(resources_root):
    html = client(resources_root).get("/r/pr-reviewer/modifier").text
    assert 'type="radio" name="type" value="skill" checked' in html
    assert 'type="radio" name="type" value="mcp"' in html
    assert 'list="types"' not in html


def test_erreur_rattachee_au_champ(resources_root):
    r = client(resources_root).post("/ranger", data={"nom": "", "type": "skill", "situations": "debug"})
    assert r.status_code == 422
    assert 'aria-invalid="true"' in r.text
    assert 'aria-describedby="err-nom"' in r.text
    assert 'id="err-nom"' in r.text
    assert 'href="#champ-nom"' in r.text


def test_erreur_situation_rattachee(resources_root):
    r = client(resources_root).post("/ranger", data={"nom": "Truc", "type": "skill"})
    assert r.status_code == 422
    assert 'id="err-situations"' in r.text


def test_compteur_fait_et_garde(resources_root):
    html = client(resources_root).get("/r/pr-reviewer/modifier").text
    assert 'data-lignes-max="3"' in html
    assert "data-garde" in html


def test_meilleur_nomme_la_situation(resources_root):
    html = client(resources_root).get("/r/pr-reviewer/modifier").text
    assert "data-meilleur-sit" in html
    assert "Relire du code" in html.split("data-meilleur-sit", 1)[1][:200]


def test_doublon_proche_ne_bloque_pas(resources_root):
    cat = Catalog.load(resources_root)
    trouves = trouver_doublons(cat.fiches, "PR Review", "")
    assert [(d.id, r) for d, r in trouves] == [("pr-reviewer", "proche")]
    assert trouver_doublons(cat.fiches, "abc", "") == []
    r = client(resources_root).post(
        "/ranger", data={"nom": "PR Review", "type": "skill", "situations": "debug"}, follow_redirects=False
    )
    assert r.status_code == 303


def test_fragment_doublons_en_direct(resources_root):
    c = client(resources_root)
    html = c.get("/fragments/doublons", params={"nom": "pr reviewer"}).text
    assert 'href="/r/pr-reviewer"' in html
    assert 'name="fusionner" value="pr-reviewer"' in html
    assert c.get("/fragments/doublons", params={"nom": "rien du tout"}).text.strip() == ""


def test_apercu_markdown(resources_root):
    r = client(resources_root).post("/api/apercu", data={"corps": "# Titre\n\n<script>x</script> **gras**"})
    assert r.status_code == 200
    assert "<h1>Titre</h1>" in r.text
    assert "<strong>gras</strong>" in r.text
    assert "<script>" not in r.text


def test_formulaire_a_l_onglet_apercu(resources_root):
    html = client(resources_root).get("/r/pr-reviewer/modifier").text
    assert "data-apercu" in html


def test_tags_cliquables_et_filtre(resources_root):
    c = client(resources_root)
    assert 'href="/chercher?domaine=java"' in c.get("/r/pr-reviewer").text
    html = c.get("/chercher?domaine=java").text
    assert "PR Reviewer" in html
    assert 'name="domaine" value="java"' in html
    assert "playwright" not in html.lower().split('id="resultats"', 1)[1]


def test_carte_plusieurs_commandes_repliees(resources_root):
    _deux_commandes(resources_root)
    html = client(resources_root).get("/s/review").text
    carte = html.split('data-id="pr-reviewer"', 1)[1].split("</article>", 1)[0]
    assert '<details class="c-cmds">' in carte
    assert 'data-copier="/plugin marketplace add obra/marketplace\n/plugin install pr-reviewer@obra"' in carte


def test_source_fichier_local(resources_root, tmp_path):
    f = Formulaire(nom="Local", situations=["debug"], url=str(Path.home() / "x" / "SKILL.md"))
    ranger(resources_root, resources_root / "data", f, AUJ)
    html = client(resources_root).get("/r/local").text
    assert "fichier local" in html
    assert "~/x/SKILL.md" in html


def test_page_ranger_sans_barre_du_bas(resources_root):
    html = client(resources_root).get("/r/pr-reviewer/modifier").text
    assert 'class="narrow page-form"' in html
