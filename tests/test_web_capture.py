import asyncio
import io

import pytest
from fastapi.testclient import TestClient

from claude_toolkit.extraction.liens import Extrait, ExtractionError
from claude_toolkit.web import app as appmod
from claude_toolkit.web.app import create_app


def client(root, data_dir=None, depot=None):
    return TestClient(create_app(root, data_dir=data_dir, depot=depot))


def _extrait_github(url, **kw):
    return Extrait(titre="o/r", meta={"description": "un outil pratique", "fichiers": []})


def test_ajouter_sans_param(resources_root):
    r = client(resources_root).get("/ajouter")
    assert r.status_code == 200
    assert "/raccourci" in r.text


def test_ajouter_url_affiche_rangement(resources_root, monkeypatch):
    monkeypatch.setattr(appmod, "extraire_lien", _extrait_github)
    r = client(resources_root).get("/ajouter?url=https://github.com/o/r")
    assert r.status_code == 200
    assert "Choisis la situation" in r.text
    assert 'value="r"' in r.text


def test_ajouter_texte_avec_lien(resources_root, monkeypatch):
    recu = {}

    def faux(url, **kw):
        recu["url"] = url
        return Extrait(titre="Reel", meta={"auteur": "qqn"})

    monkeypatch.setattr(appmod, "extraire_lien", faux)
    r = client(resources_root).get(
        "/ajouter?texte=Regarde%20ce%20reel%20https://www.instagram.com/reel/abc/%20wow"
    )
    assert r.status_code == 200
    assert recu["url"] == "https://www.instagram.com/reel/abc/"


def test_ajouter_extraction_echoue_reste_rangeable(resources_root, monkeypatch):
    def faux(url, **kw):
        raise ExtractionError("Instagram a refusé")

    monkeypatch.setattr(appmod, "extraire_lien", faux)
    r = client(resources_root).get("/ajouter?url=https://www.instagram.com/reel/abc/")
    assert r.status_code == 200
    assert "Instagram a refusé" in r.text
    assert 'name="nom" value=""' in r.text
    assert 'value="reel"' in r.text


def test_ranger_puis_redirection(resources_root, tmp_path):
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post(
        "/ranger",
        data={"nom": "Mon Skill", "situations": ["debug"]},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"].startswith("/s/debug?range=mon-skill")
    assert (resources_root / "resources" / "mon-skill" / "fiche.md").is_file()
    suivi = c.get(r.headers["location"])
    assert "Rangé ✓" in suivi.text


def test_ranger_sans_situation_422(resources_root, tmp_path):
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post("/ranger", data={"nom": "Mon Skill"})
    assert r.status_code == 422


def test_pdf_trop_gros_413(resources_root, tmp_path):
    c = client(resources_root, data_dir=tmp_path / "data")
    gros = b"%PDF-1.4" + b"0" * (21 * 1024 * 1024)
    r = c.post("/ajouter", files={"pdf": ("gros.pdf", io.BytesIO(gros), "application/pdf")})
    assert r.status_code == 413


def test_origin_etrangere_403(resources_root, tmp_path):
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post(
        "/ranger",
        data={"nom": "Mon Skill", "situations": ["debug"]},
        headers={"Origin": "https://evil.example"},
    )
    assert r.status_code == 403


def test_a_completer_liste(resources_root):
    dossier = resources_root / "resources" / "reel-attente"
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / "fiche.md").write_text(
        "---\nnom: Reel en attente\ntype: skill\nquand: x\nstatut: a-completer\n"
        "mot: MIGRATE\nsituations: [insta]\norigine: moi\n---\n",
        encoding="utf-8",
    )
    r = client(resources_root).get("/a-completer")
    assert r.status_code == 200
    assert "MIGRATE" in r.text


def test_raccourci(resources_root):
    r = client(resources_root).get("/raccourci")
    assert r.status_code == 200
    assert "/ajouter?texte=" in r.text


def test_modifier_id_inconnu_404(resources_root):
    assert client(resources_root).get("/r/nexiste-pas/modifier").status_code == 404


def test_completer_id_inconnu_404(resources_root):
    r = client(resources_root).get("/r/nexiste-pas/completer?url=https://github.com/o/r")
    assert r.status_code == 404


def test_ranger_pdf_temp_malveillant_422(resources_root, tmp_path):
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post(
        "/ranger",
        data={"nom": "Vol", "situations": ["debug"], "source_type": "pdf", "pdf_temp": "../../x.pdf"},
    )
    assert r.status_code == 422


def _hors_event_loop(appel) -> bool:
    """True si `appel()` a tourné sur un thread sans boucle asyncio en cours (donc hors event loop)."""
    try:
        asyncio.get_running_loop()
        return False
    except RuntimeError:
        return True


def test_ranger_post_hors_event_loop(resources_root, tmp_path, monkeypatch):
    """ranger() est bloquant (écrit sur disque) : il doit tourner hors de la boucle asyncio."""
    resultats = {}
    ranger_origine = appmod.ranger

    def espion(*a, **k):
        resultats["ranger"] = _hors_event_loop(lambda: None)
        return ranger_origine(*a, **k)

    monkeypatch.setattr(appmod, "ranger", espion)
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post("/ranger", data={"nom": "Mon Skill", "situations": ["debug"]}, follow_redirects=False)
    assert r.status_code == 303
    assert resultats["ranger"] is True


def test_ranger_post_enregistrer_hors_event_loop(resources_root, tmp_path, monkeypatch):
    """depot.enregistrer() fait du git pull/push (réseau, jusqu'à 30s) : doit tourner hors de la boucle."""

    class FauxDepot:
        def rafraichir(self):
            pass

        def enregistrer(self, chemins, message):
            resultats["enregistrer"] = _hors_event_loop(lambda: None)
            return None

    resultats = {}
    depot = FauxDepot()
    c = client(resources_root, data_dir=tmp_path / "data", depot=depot)
    r = c.post("/ranger", data={"nom": "Mon Skill", "situations": ["debug"]}, follow_redirects=False)
    assert r.status_code == 303
    assert resultats["enregistrer"] is True


def test_ajouter_post_pdf_extraction_hors_event_loop(resources_root, tmp_path, monkeypatch):
    """extraire_pdf() est bloquant (parsing disque) : doit tourner hors de la boucle asyncio."""
    resultats = {}

    def faux_extraire_pdf(chemin):
        resultats["extraire_pdf"] = _hors_event_loop(lambda: None)
        return None

    monkeypatch.setattr(appmod, "extraire_pdf", faux_extraire_pdf)
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post("/ajouter", files={"pdf": ("x.pdf", io.BytesIO(b"%PDF-1.4 x"), "application/pdf")})
    assert r.status_code == 200
    assert resultats["extraire_pdf"] is True


def test_ajouter_post_texte_extraction_hors_event_loop(resources_root, tmp_path, monkeypatch):
    """_brouillon_extraction() peut appeler le réseau (extraction de lien) : doit tourner hors de la boucle."""
    resultats = {}
    brouillon_extraction_origine = appmod._brouillon_extraction

    def espion(*a, **k):
        resultats["brouillon"] = _hors_event_loop(lambda: None)
        return brouillon_extraction_origine(*a, **k)

    monkeypatch.setattr(appmod, "_brouillon_extraction", espion)
    c = client(resources_root, data_dir=tmp_path / "data")
    r = c.post("/ajouter", data={"texte": "un texte sans lien"})
    assert r.status_code == 200
    assert resultats["brouillon"] is True


def test_depot_appele(resources_root, tmp_path):
    class FauxDepot:
        def __init__(self):
            self.appels = []

        def rafraichir(self):
            pass

        def enregistrer(self, chemins, message):
            self.appels.append((list(chemins), message))
            return None

    depot = FauxDepot()
    c = client(resources_root, data_dir=tmp_path / "data", depot=depot)
    r = c.post("/ranger", data={"nom": "Mon Skill", "situations": ["debug"]}, follow_redirects=False)
    assert r.status_code == 303
    assert depot.appels
    chemins, message = depot.appels[0]
    assert message == "toolkit: range mon-skill"
    assert any(str(ch).endswith("mon-skill/fiche.md") for ch in chemins)
