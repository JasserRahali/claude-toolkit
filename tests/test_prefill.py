from claude_toolkit.extraction.liens import Extrait
from claude_toolkit.prefill import (
    Brouillon,
    brouillon_depuis,
    brouillon_pdf,
    brouillon_texte,
    trouver_mot,
)


def test_github_plugin():
    e = Extrait(titre="obra/superpowers", meta={"description": "Skills X", "fichiers": [".claude-plugin/marketplace.json"]})
    b = brouillon_depuis("https://github.com/obra/superpowers", e)
    assert b.nom == "superpowers"
    assert b.type == "plugin"
    assert b.installer == ["/plugin marketplace add obra/superpowers"]
    assert b.createur == "obra"
    assert b.source_type == "github"


def test_github_skill():
    e = Extrait(titre="obra/superpowers", meta={"description": "d", "fichiers": ["skills/x/SKILL.md"]})
    b = brouillon_depuis("https://github.com/obra/superpowers", e)
    assert b.type == "skill"
    assert b.installer == []


def test_github_pas_skill_faux_positif_suffixe():
    """MYNOTSKILL.md ne doit pas être pris pour un SKILL.md (juste un endswith trop permissif)."""
    e = Extrait(titre="obra/outil", meta={"description": "d", "fichiers": ["docs/MYNOTSKILL.md"]})
    b = brouillon_depuis("https://github.com/obra/outil", e)
    assert b.type != "skill"


def test_github_mcp_quand_rien_ne_correspond():
    e = Extrait(titre="obra/mon-mcp", meta={"description": "d", "fichiers": ["src/index.ts"]})
    b = brouillon_depuis("https://github.com/obra/mon-mcp", e)
    assert b.type == "mcp"


def test_github_outil_par_defaut():
    e = Extrait(titre="obra/truc", meta={"description": "d", "fichiers": ["src/index.ts"]})
    b = brouillon_depuis("https://github.com/obra/truc", e)
    assert b.type == "outil"


def test_youtube():
    e = Extrait(titre="Un tuto", meta={"chaine": "Chaîne X"})
    b = brouillon_depuis("https://youtu.be/x", e)
    assert b.nom == "Un tuto"
    assert b.type == "tuto"
    assert b.source_type == "youtube"
    assert b.createur == "Chaîne X"


def test_reel_mot():
    e = Extrait(texte="Commente MIGRATE pour recevoir le lien", meta={"auteur": "quelqu'un"})
    b = brouillon_depuis("https://www.instagram.com/reel/abc/", e)
    assert b.mot == "MIGRATE"
    assert b.source_type == "reel"
    assert b.createur == "quelqu'un"
    assert b.nom == "Commente MIGRATE pour recevoir le lien"


def test_trouver_mot_variantes():
    assert trouver_mot("comment \u201cSKILL\u201d") == "SKILL"
    assert trouver_mot("commentez \u00ab AGENT \u00bb") == "AGENT"
    assert trouver_mot("super commentaire") == ""


def test_web():
    e = Extrait(titre="Un article")
    b = brouillon_depuis("https://exemple.fr/a", e)
    assert b.nom == "Un article"
    assert b.type == "article"
    assert b.source_type == "article"


def test_echec_reste_utilisable():
    b = brouillon_depuis("https://www.instagram.com/reel/abc/", None, "bloqué")
    assert b.nom == ""
    assert b.source_type == "reel"
    assert b.url == "https://www.instagram.com/reel/abc/"
    assert b.message == "bloqué"


def test_quand_tronque():
    e = Extrait(titre="o/r", meta={"description": "x" * 500, "fichiers": []})
    b = brouillon_depuis("https://github.com/o/r", e)
    assert len(b.quand) == 200


def test_brouillon_pdf():
    e = Extrait(titre="Mon guide")
    b = brouillon_pdf("guide.pdf", e)
    assert b.nom == "Mon guide"
    assert b.type == "tuto"
    assert b.source_type == "pdf"


def test_brouillon_pdf_echec():
    b = brouillon_pdf("guide.pdf", None, "PDF illisible")
    assert b.nom == ""
    assert b.source_type == "pdf"
    assert b.message == "PDF illisible"


def test_brouillon_texte():
    b = brouillon_texte("Commente AGENT pour le lien\nsuite du message")
    assert b.nom == "Commente AGENT pour le lien"
    assert b.mot == "AGENT"
    assert b.source_type is None


def test_brouillon_listes_independantes():
    """Les listes par défaut ne doivent pas être partagées entre instances."""
    a = Brouillon()
    b = Brouillon()
    a.fait.append("x")
    a.installer.append("y")
    assert b.fait == [] and b.installer == []
