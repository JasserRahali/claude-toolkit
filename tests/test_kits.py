import json
from datetime import date

import pytest

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import FicheError
from claude_toolkit.kits import exporter_kit, importer_kit, kit_markdown, lire_kit
from claude_toolkit.situations import charger_situations


def _kit(root, sid="review"):
    situation = next(s for s in charger_situations(root) if s.id == sid)
    return exporter_kit(situation, Catalog.load(root).fiches)


def test_export_sans_donnees_privees(resources_root):
    kit = _kit(resources_root)
    assert kit["format"] == "toolkit-kit" and kit["version"] == 1
    assert kit["situation"]["id"] == "review"
    f = kit["fiches"][0]
    assert f["nom"] == "PR Reviewer" and f["meilleur"] is True
    assert "note" not in f and "fichiers" not in f and "favori" not in f
    assert f["installer"] == ["/plugin install pr-reviewer@obra"]


def test_markdown(resources_root):
    texte = kit_markdown(_kit(resources_root), "fr")
    assert texte.startswith("# 👀 Relire du code")
    assert "/plugin install pr-reviewer@obra" in texte


def test_lire_kit_refuse_le_n_importe_quoi():
    with pytest.raises(FicheError):
        lire_kit("pas du json")
    with pytest.raises(FicheError):
        lire_kit(json.dumps({"format": "autre"}))


def test_import_dans_un_autre_toolkit(resources_root, tmp_path):
    kit = _kit(resources_root)
    autre = tmp_path / "autre"
    (autre / "resources").mkdir(parents=True)
    (autre / "situations.yaml").write_text("[]\n")
    sid, chemins = importer_kit(autre, lire_kit(json.dumps(kit)), None, date(2026, 10, 23))
    assert sid == "review"
    cat = Catalog.load(autre)
    assert not cat.erreurs
    f = cat.get("pr-reviewer")
    assert f.statut == "a-tester" and f.situations == ["review"] and f.meilleur == ["review"]
    assert f.ajoute_le == date(2026, 10, 23)
    assert [s.id for s in charger_situations(autre)] == ["review"]
    assert autre / "situations.yaml" in chemins


def test_import_choisit_un_id_libre_et_filtre(resources_root):
    kit = _kit(resources_root)
    sid, chemins = importer_kit(resources_root, kit, ["pr-reviewer"], date(2026, 10, 23))
    cat = Catalog.load(resources_root)
    assert cat.get("pr-reviewer-2") is not None
    assert cat.get("pr-reviewer-2").meilleur == []  # le meilleur existant n'est pas volé
    assert not cat.erreurs


def test_lire_kit_assainit_l_id_de_situation():
    fmt = lire_kit.__globals__["FORMAT"]
    kit = lire_kit(json.dumps({"format": fmt, "situation": {"id": "<img src=x onerror=alert(1)>"}, "fiches": []}))
    assert kit["situation"]["id"] == "img-src-x-onerror-alert-1"
    with pytest.raises(FicheError):
        lire_kit(json.dumps({"format": fmt, "situation": {"id": "<>"}, "fiches": []}))


def test_import_evite_les_suffixes_deja_pris_sur_disque(resources_root):
    kit = _kit(resources_root)
    modele = kit["fiches"][0]
    kit["fiches"] = [dict(modele, id="a", nom="Doublon"), dict(modele, id="b", nom="Doublon")]
    (resources_root / "resources" / "doublon-2").mkdir()
    sid, chemins = importer_kit(resources_root, lire_kit(json.dumps(kit)), None, date(2026, 10, 23))
    ids = sorted(p.parent.name for p in chemins)
    assert ids == ["doublon", "doublon-3"]
