import json

from claude_toolkit.cli import main


def test_search_json(resources_root, capsys):
    assert main(["--root", str(resources_root), "search", "relire PR", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data[0]["id"] == "pr-reviewer"
    assert {"nom", "type", "quand", "installer", "domaines", "statut", "favori", "score", "chemin"} <= data[0].keys()


def test_search_texte(resources_root, capsys):
    assert main(["--root", str(resources_root), "search", "relire PR"]) == 0
    assert "[SKILL] pr-reviewer — " in capsys.readouterr().out


def test_show(resources_root, capsys):
    assert main(["--root", str(resources_root), "show", "pr-reviewer"]) == 0
    assert "🎯 Utilise-le quand…" in capsys.readouterr().out
    assert main(["--root", str(resources_root), "show", "pr-reviewer", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["id"] == "pr-reviewer"


def test_show_inconnu(resources_root):
    assert main(["--root", str(resources_root), "show", "inconnu"]) == 1


def test_check_ok(resources_root, capsys):
    assert main(["--root", str(resources_root), "check"]) == 0
    assert "✅ 3 fiches valides" in capsys.readouterr().out


def test_check_fiche_cassee(resources_root, capsys):
    casse = resources_root / "resources" / "casse"
    casse.mkdir()
    (casse / "fiche.md").write_text("pas de front matter", encoding="utf-8")
    assert main(["--root", str(resources_root), "check"]) == 1
    assert "casse" in capsys.readouterr().out


def test_repo_vide(tmp_path, capsys):
    assert main(["--root", str(tmp_path), "search", "x"]) == 0
    assert "Aucun résultat" in capsys.readouterr().out


def test_import_installed(tmp_path, capsys):
    s = tmp_path / "skills" / "foo"
    s.mkdir(parents=True)
    (s / "SKILL.md").write_text("---\nname: foo\ndescription: Fait foo.\n---\n", encoding="utf-8")
    assert main(["--root", str(tmp_path), "import-installed", "--dir", str(tmp_path / "skills")]) == 0
    assert "foo" in capsys.readouterr().out
    assert (tmp_path / "resources" / "foo" / "fiche.md").exists()
