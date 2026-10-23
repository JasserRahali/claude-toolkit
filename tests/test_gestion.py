import os
import time

import pytest

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import FicheError, load_fiche
from claude_toolkit.gestion import (
    basculer_favori,
    deplacer,
    infos_corbeille,
    mettre_a_la_corbeille,
    purger_corbeille,
    restaurer,
)
from claude_toolkit.situations import charger_situations, reordonner_situations


def test_corbeille_puis_restauration(resources_root, tmp_path):
    data = tmp_path / "data"
    jeton = mettre_a_la_corbeille(resources_root, data, "pr-reviewer")
    assert not (resources_root / "resources" / "pr-reviewer").exists()
    assert infos_corbeille(data, jeton) == ("pr-reviewer", "PR Reviewer")
    id, chemins = restaurer(resources_root, data, jeton)
    assert id == "pr-reviewer"
    assert (resources_root / "resources" / "pr-reviewer" / "fiche.md").is_file()
    assert chemins == [resources_root / "resources" / "pr-reviewer"]
    assert infos_corbeille(data, jeton) is None


def test_corbeille_jeton_invalide(resources_root, tmp_path):
    assert infos_corbeille(tmp_path, "../../etc") is None
    with pytest.raises(FicheError):
        restaurer(resources_root, tmp_path, "../x")


def test_restaurer_refuse_si_id_repris(resources_root, tmp_path):
    jeton = mettre_a_la_corbeille(resources_root, tmp_path, "pr-reviewer")
    (resources_root / "resources" / "pr-reviewer").mkdir()
    with pytest.raises(FicheError):
        restaurer(resources_root, tmp_path, jeton)


def test_purger_corbeille(resources_root, tmp_path):
    jeton = mettre_a_la_corbeille(resources_root, tmp_path, "pr-reviewer")
    vieux = time.time() - 3 * 86400
    os.utime(tmp_path / "corbeille" / jeton, (vieux, vieux))
    purger_corbeille(tmp_path)
    assert infos_corbeille(tmp_path, jeton) is None


def test_basculer_favori(resources_root):
    dossier = resources_root / "resources" / "pr-reviewer"
    assert load_fiche(dossier).favori is True
    etat, chemin = basculer_favori(resources_root, "pr-reviewer")
    assert etat is False and chemin == dossier / "fiche.md"
    assert load_fiche(dossier).favori is False
    assert basculer_favori(resources_root, "pr-reviewer")[0] is True


def test_basculer_favori_inconnu(resources_root):
    with pytest.raises(FicheError):
        basculer_favori(resources_root, "../nope")


def test_deplacer_remplace_la_situation_et_perd_le_meilleur(resources_root):
    chemins = deplacer(resources_root, ["pr-reviewer"], "review", "debug")
    f = load_fiche(resources_root / "resources" / "pr-reviewer")
    assert f.situations == ["debug"]
    assert f.meilleur == []
    assert chemins == [resources_root / "resources" / "pr-reviewer" / "fiche.md"]


def test_deplacer_vers_situation_deja_presente(resources_root):
    dossier = resources_root / "resources" / "pr-reviewer"
    texte = (dossier / "fiche.md").read_text().replace("situations: [review]", "situations: [review, debug]")
    (dossier / "fiche.md").write_text(texte)
    deplacer(resources_root, ["pr-reviewer"], "review", "debug")
    assert load_fiche(dossier).situations == ["debug"]


def test_deplacer_situation_inconnue(resources_root):
    with pytest.raises(FicheError):
        deplacer(resources_root, ["pr-reviewer"], "review", "inconnue")


def test_deplacer_ignore_les_fiches_hors_situation(resources_root):
    assert deplacer(resources_root, ["playwright-mcp"], "insta", "review") == []
    assert Catalog.load(resources_root).get("playwright-mcp").situations == ["debug"]


def test_reordonner_situations(resources_root):
    ids = [s.id for s in charger_situations(resources_root)]
    nouvel_ordre = list(reversed(ids))
    reordonner_situations(resources_root, nouvel_ordre)
    assert [s.id for s in charger_situations(resources_root)] == nouvel_ordre


def test_reordonner_refuse_une_liste_incomplete(resources_root):
    with pytest.raises(FicheError):
        reordonner_situations(resources_root, ["debug", "review"])
