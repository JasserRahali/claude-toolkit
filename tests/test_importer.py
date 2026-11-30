from datetime import date
from pathlib import Path

from claude_toolkit.fiche import load_fiche, validate_fiche
from claude_toolkit.importer import importer_installes

AUJ = date(2026, 10, 22)


def faux_skill(dossier: Path, name: str, description: str) -> Path:
    dossier.mkdir(parents=True)
    f = dossier / "SKILL.md"
    f.write_text(f'---\nname: {name}\ndescription: "{description}"\n---\n# corps\n', encoding="utf-8")
    return f


def test_cree_fiche_valide(tmp_path):
    skills = tmp_path / "skills"
    faux_skill(skills / "ig-caption", "ig-caption", "Write the Instagram caption. Use when …")
    res = tmp_path / "resources"
    assert importer_installes([skills], res, AUJ) == ["ig-caption"]
    fiche = load_fiche(res / "ig-caption")
    assert validate_fiche(fiche) == []
    assert fiche.quand == "Write the Instagram caption."
    assert fiche.statut == "garde" and fiche.origine == "trouve" and fiche.ajoute_le == AUJ
    assert "Déjà installé" in fiche.note
    assert fiche.source[0].type == "autre"
    assert importer_installes([skills], res, AUJ) == []


def test_description_longue_coupee(tmp_path):
    skills = tmp_path / "skills"
    faux_skill(skills / "long", "long", " ".join(["mot"] * 150))
    res = tmp_path / "resources"
    importer_installes([skills], res, AUJ)
    quand = load_fiche(res / "long").quand
    assert len(quand) <= 200 and quand.endswith("…")


def test_skill_de_plugin_et_nom_bizarre(tmp_path):
    plugins = tmp_path / "installed-plugins"
    faux_skill(plugins / "m" / "p" / "skills" / "x", "My Weird_Skill!", "Fait x.")
    res = tmp_path / "resources"
    assert importer_installes([plugins], res, AUJ) == ["my-weird-skill"]
    assert validate_fiche(load_fiche(res / "my-weird-skill")) == []


def test_doublon_signale(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    faux_skill(a / "dup", "dup", "Fait dup.")
    second = faux_skill(b / "dup", "dup", "Fait dup autrement.")
    ignores: list[str] = []
    assert importer_installes([a, b], tmp_path / "resources", AUJ, ignores=ignores) == ["dup"]
    assert len(ignores) == 1 and str(second) in ignores[0]


def test_skill_invalide_signale(tmp_path):
    skills = tmp_path / "skills"
    (skills / "casse").mkdir(parents=True)
    casse = skills / "casse" / "SKILL.md"
    casse.write_text("pas de front matter", encoding="utf-8")
    faux_skill(skills / "vide", "vide", "")
    ignores: list[str] = []
    assert importer_installes([skills], tmp_path / "resources", AUJ, ignores=ignores) == []
    assert len(ignores) == 2 and any(str(casse) in i for i in ignores)


def test_dossier_skill_lien_symbolique(tmp_path):
    reel = tmp_path / "ailleurs"
    faux_skill(reel / "lie", "lie", "Fait lie.")
    skills = tmp_path / "skills"
    skills.mkdir()
    (skills / "lie").symlink_to(reel / "lie", target_is_directory=True)
    plugins = tmp_path / "plugins"
    faux_skill(reel / "p" / "skills" / "lie2", "lie2", "Fait lie2.")
    (plugins / "m").mkdir(parents=True)
    (plugins / "m" / "p").symlink_to(reel / "p", target_is_directory=True)
    (plugins / "m" / "boucle").symlink_to(plugins, target_is_directory=True)
    res = tmp_path / "resources"
    assert sorted(importer_installes([skills, plugins], res, AUJ)) == ["lie", "lie2"]


def test_phrase_ne_coupe_pas_sur_ellipse_ou_guillemet(tmp_path):
    faux_skill(tmp_path / "s" / "a", "a", 'Write the caption - the line that survives the \\"... more\\" cut. Second sentence.')
    faux_skill(tmp_path / "s" / "b", "b", "Wait… what happens next. Other.")
    res = tmp_path / "res"
    importer_installes([tmp_path / "s"], res, AUJ)
    assert load_fiche(res / "a").quand == 'Write the caption - the line that survives the "... more" cut.'
    assert load_fiche(res / "b").quand == "Wait… what happens next."


def test_ignore_son_propre_plugin(tmp_path):
    faux_skill(tmp_path / "s" / "claude-toolkit" / "skills" / "toolkit", "toolkit", "Search toolkit.")
    faux_skill(tmp_path / "s" / "autre" / "skills" / "x", "x", "Fait x.")
    res = tmp_path / "res"
    assert importer_installes([tmp_path / "s"], res, AUJ) == ["x"]


def test_chemin_sous_home_raccourci(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    skills = tmp_path / ".claude" / "skills"
    faux_skill(skills / "abc", "abc", "Do abc.")
    res = tmp_path / "resources"
    importer_installes([skills], res, AUJ)
    fiche = load_fiche(res / "abc")
    assert fiche.source[0].url == "~/.claude/skills/abc/SKILL.md"
    assert fiche.note == "Déjà installé : ~/.claude/skills/abc/SKILL.md"
