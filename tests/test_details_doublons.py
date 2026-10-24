"""Détails éditables (comment multiligne, « ce que ça fait », documentation) et détection des doublons."""

from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient

from claude_toolkit.catalog import Catalog
from claude_toolkit.extraction.liens import Extrait
from claude_toolkit.fiche import load_fiche, parse_fiche, render_fiche
from claude_toolkit.rangement import Formulaire, ranger, trouver_doublons
from claude_toolkit.web import app as appmod
from claude_toolkit.web.app import create_app

AUJ = date(2026, 1, 15)


def _data(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    (d / "tmp").mkdir(parents=True, exist_ok=True)
    return d


def client(root, data_dir=None):
    return TestClient(create_app(root, data_dir=data_dir))


# ── Modèle ──────────────────────────────────────────────────────────────


def test_comment_multiligne_survit_aller_retour(resources_root, tmp_path):
    f = Formulaire(nom="Multi", situations=["debug"], comment="ligne 1\r\n  ligne 2\r\nligne 3")
    id, _ = ranger(resources_root, _data(tmp_path), f, AUJ)
    texte = (resources_root / "resources" / id / "fiche.md").read_text()
    assert "comment: |" in texte
    fiche = load_fiche(resources_root / "resources" / id)
    assert fiche.comment == "ligne 1\n  ligne 2\nligne 3"
    assert parse_fiche(render_fiche(fiche), id).comment == fiche.comment


def test_ranger_ecrit_fait_et_documentation(resources_root, tmp_path):
    f = Formulaire(nom="Docu", situations=["debug"], fait=["Fait A", "Fait B"], corps="# Titre\r\n\r\nTexte")
    id, _ = ranger(resources_root, _data(tmp_path), f, AUJ)
    fiche = load_fiche(resources_root / "resources" / id)
    assert fiche.fait == ["Fait A", "Fait B"]
    assert fiche.corps == "# Titre\n\nTexte\n"


def test_modifier_sans_champs_fait_corps_garde_existant(resources_root, tmp_path):
    avant = load_fiche(resources_root / "resources" / "pr-reviewer")
    f = Formulaire(nom="PR Reviewer", situations=["review"], id_existant="pr-reviewer")
    ranger(resources_root, _data(tmp_path), f, AUJ)
    apres = load_fiche(resources_root / "resources" / "pr-reviewer")
    assert apres.fait == avant.fait
    assert apres.corps == avant.corps


def test_modifier_peut_vider_fait_et_corps(resources_root, tmp_path):
    f = Formulaire(nom="PR Reviewer", situations=["review"], id_existant="pr-reviewer", fait=[], corps="")
    ranger(resources_root, _data(tmp_path), f, AUJ)
    apres = load_fiche(resources_root / "resources" / "pr-reviewer")
    assert apres.fait == []
    assert apres.corps == ""


def test_fusion_garde_l_existant_et_ajoute_le_nouveau(resources_root, tmp_path):
    f = Formulaire(
        nom="autre nom",
        type="outil",
        situations=["debug"],
        installer=["npm i truc"],
        url="https://github.com/o/nouveau",
        source_type="github",
        id_existant="pr-reviewer",
        fusion=True,
    )
    ranger(resources_root, _data(tmp_path), f, AUJ)
    apres = load_fiche(resources_root / "resources" / "pr-reviewer")
    assert apres.nom == "PR Reviewer"
    assert apres.type == "skill"
    assert apres.situations == ["review", "debug"]
    assert apres.installer == ["/plugin install pr-reviewer@obra", "npm i truc"]
    assert apres.fait and apres.comment
    assert "https://github.com/o/nouveau" in [s.url for s in apres.source]


def test_trouver_doublons_par_lien_normalise(resources_root):
    cat = Catalog.load(resources_root)
    trouves = trouver_doublons(cat.fiches, "", "https://www.github.com/obra/pr-reviewer/?utm_source=x")
    assert [(d.id, raison) for d, raison in trouves] == [("pr-reviewer", "lien")]


def test_trouver_doublons_par_nom(resources_root):
    cat = Catalog.load(resources_root)
    trouves = trouver_doublons(cat.fiches, "pr reviewer", "")
    assert [(d.id, raison) for d, raison in trouves] == [("pr-reviewer", "nom")]


def test_trouver_doublons_exclut_la_fiche_modifiee(resources_root):
    cat = Catalog.load(resources_root)
    assert trouver_doublons(cat.fiches, "PR Reviewer", "", exclure="pr-reviewer") == []


def test_trouver_doublons_rien(resources_root):
    cat = Catalog.load(resources_root)
    assert trouver_doublons(cat.fiches, "Tout nouveau", "https://exemple.org/x") == []


# ── Web ─────────────────────────────────────────────────────────────────


def test_formulaire_modifier_expose_tous_les_details(resources_root):
    r = client(resources_root).get("/r/pr-reviewer/modifier")
    assert r.status_code == 200
    html = r.text
    assert "Modifier la fiche" in html
    assert '<textarea name="comment"' in html
    assert '<textarea id="champ-fait" name="fait"' in html
    assert '<textarea id="champ-corps" name="corps"' in html
    assert '<textarea id="champ-quand" name="quand"' in html
    assert "Lit le diff et repère les bugs\nSignale les oublis de tests" in html
    assert "# PR Reviewer" in html
    assert '<details class="acc" open' in html


def test_post_modifier_enregistre_fait_doc_comment(resources_root, tmp_path):
    r = client(resources_root, data_dir=_data(tmp_path)).post(
        "/ranger",
        data={
            "nom": "PR Reviewer",
            "type": "skill",
            "quand": "relire une PR",
            "comment": "étape 1\r\nétape 2",
            "fait": "- Un\n• Deux\n\n",
            "corps": "Doc **gras**",
            "situations": "review",
            "id_existant": "pr-reviewer",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    f = load_fiche(resources_root / "resources" / "pr-reviewer")
    assert f.comment == "étape 1\nétape 2"
    assert f.fait == ["Un", "Deux"]
    assert f.corps.strip() == "Doc **gras**"
    assert f.quand == "relire une PR"


def test_fiche_affiche_comment_multiligne_en_bloc_code(resources_root, tmp_path):
    ranger(
        resources_root,
        _data(tmp_path),
        Formulaire(nom="Bloc", situations=["debug"], comment="cmd un\ncmd deux"),
        AUJ,
    )
    html = client(resources_root).get("/r/bloc").text
    assert 'class="usage"' in html
    assert "cmd un\ncmd deux" in html


def test_ajouter_signale_doublon_par_lien(resources_root, monkeypatch):
    monkeypatch.setattr(appmod, "extraire_lien", lambda url, **kw: Extrait(titre="obra/pr-reviewer", meta={}))
    html = client(resources_root).get("/ajouter?url=https://github.com/obra/pr-reviewer").text
    assert "Déjà dans ta boîte" in html
    assert 'href="/r/pr-reviewer"' in html
    assert 'name="fusionner" value="pr-reviewer"' in html


def test_ranger_doublon_sans_confirmation_refuse(resources_root, tmp_path):
    c = client(resources_root, data_dir=_data(tmp_path))
    r = c.post(
        "/ranger",
        data={"nom": "Copie", "situations": "debug", "url": "https://github.com/obra/pr-reviewer"},
        follow_redirects=False,
    )
    assert r.status_code == 409
    assert "Déjà dans ta boîte" in r.text
    assert not (resources_root / "resources" / "copie").exists()


def test_ranger_doublon_confirme_cree(resources_root, tmp_path):
    c = client(resources_root, data_dir=_data(tmp_path))
    r = c.post(
        "/ranger",
        data={
            "nom": "Copie",
            "situations": "debug",
            "url": "https://github.com/obra/pr-reviewer",
            "doublon_ok": "on",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert (resources_root / "resources" / "copie" / "fiche.md").is_file()


def test_ranger_fusionner_met_a_jour_l_existante(resources_root, tmp_path):
    c = client(resources_root, data_dir=_data(tmp_path))
    r = c.post(
        "/ranger",
        data={
            "nom": "pr-reviewer",
            "situations": "debug",
            "url": "https://github.com/obra/pr-reviewer",
            "fusionner": "pr-reviewer",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert "range=pr-reviewer" in r.headers["location"]
    f = load_fiche(resources_root / "resources" / "pr-reviewer")
    assert f.situations == ["review", "debug"]
    assert not (resources_root / "resources" / "pr-reviewer-2").exists()


def test_api_capture_doublon_ne_range_pas(resources_root, tmp_path, monkeypatch):
    monkeypatch.setattr(appmod, "extraire_lien", lambda url, **kw: Extrait(titre="obra/pr-reviewer", meta={}))
    c = client(resources_root, data_dir=_data(tmp_path))
    r = c.post("/api/capture", json={"url": "https://github.com/obra/pr-reviewer", "situation": "debug"})
    assert r.status_code == 200
    j = r.json()
    assert j["range"] is False
    assert j["doublon"]["id"] == "pr-reviewer"
    assert j["doublon"]["url"] == "/r/pr-reviewer"
