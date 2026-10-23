"""Internationalisation : textes bilingues (fr/en) repris de la maquette B (window.UI)."""

from __future__ import annotations

LANGUES = ("fr", "en")

# Clés et valeurs reprises telles quelles de window.UI de la maquette (data-i18n.js).
TEXTES: dict[str, dict[str, str]] = {
    "hello": {"fr": "Salut Jasser 👋", "en": "Hi Jasser 👋"},
    "q": {"fr": "Tu veux faire quoi\u00a0?", "en": "What do you want to do?"},
    "search": {"fr": "Ex. « relire ma PR », « reel »…", "en": "e.g. “review my PR”, “reel”…"},
    "banner": {"fr": "reel à compléter", "en": "reel to complete"},
    "bannerSub": {
        "fr": "Il manque le lien · Toucher pour l'ajouter",
        "en": "Link missing · Tap to add it",
    },
    "outil": {"fr": "outil", "en": "tool"},
    "outils": {"fr": "outils", "en": "tools"},
    "foot": {"fr": "outils rangés", "en": "tools filed"},
    "box": {"fr": "Ma boîte", "en": "My toolbox"},
    "learn": {"fr": "Apprendre", "en": "Learn"},
    "back": {"fr": "‹ Retour", "en": "‹ Back"},
    "best": {"fr": "⭐ Le meilleur choix", "en": "⭐ Best pick"},
    "also": {"fr": "Aussi utile", "en": "Also useful"},
    "how": {"fr": "Comment", "en": "How"},
    "copy": {"fr": "Copier", "en": "Copy"},
    "copied": {"fr": "Copié ✓", "en": "Copied ✓"},
    "modifier": {"fr": "Modifier", "en": "Edit"},
    "chercherT": {"fr": "Rechercher", "en": "Search"},
    "chercherVide": {"fr": "Rien trouvé.", "en": "Nothing found."},
    "chercherSituations": {"fr": "Situations", "en": "Situations"},
    "addT": {"fr": "Ajouter", "en": "Add"},
    "addSub": {
        "fr": "Colle n'importe quoi : je range tout seul.",
        "en": "Paste anything: I'll file it for you.",
    },
    "addPh": {
        "fr": "Colle un lien, un texte, ou le nom du reel…",
        "en": "Paste a link, some text, or the reel's name…",
    },
    "file": {"fr": "📎 Fichier / capture", "en": "📎 File / screenshot"},
    "reelQ": {"fr": "📸 Un reel sans lien ?", "en": "📸 A reel with no link?"},
    "reelP": {
        "fr": "Note le mot à commenter. Je te le rappelle, et tu ajoutes le lien quand tu le reçois.",
        "en": "Note the word to comment. I'll remind you, and you add the link when you get it.",
    },
    "reelPh": {"fr": "Mot à commenter, ex. MIGRATE", "en": "Word to comment, e.g. MIGRATE"},
    "recents": {"fr": "Récents", "en": "Recent"},
    "plusLien": {"fr": "+ lien", "en": "+ link"},
    "learnSub": {"fr": "Fabrique tes propres outils.", "en": "Build your own tools."},
    "bientot": {"fr": "Bientôt", "en": "Soon"},
}

# Les 4 tutos de l'écran « Apprendre » (emoji, titre, sous-titre), bilingues.
TUTOS: list[dict[str, dict[str, str]]] = [
    {
        "emoji": "🧩",
        "titre": {"fr": "Créer un skill en 5 minutes", "en": "Build a skill in 5 minutes"},
        "sous": {
            "fr": "Générateur : réponds à 4 questions, je crée le dossier",
            "en": "Generator: answer 4 questions, I create the folder",
        },
    },
    {
        "emoji": "🤖",
        "titre": {"fr": "Créer un agent", "en": "Build an agent"},
        "sous": {
            "fr": "Pas à pas, avec un exemple qui marche",
            "en": "Step by step, with a working example",
        },
    },
    {
        "emoji": "🔌",
        "titre": {"fr": "Brancher un MCP", "en": "Connect an MCP"},
        "sous": {
            "fr": "Connecter Claude à un outil externe",
            "en": "Hook Claude up to an external tool",
        },
    },
    {
        "emoji": "📦",
        "titre": {"fr": "Publier un plugin", "en": "Publish a plugin"},
        "sous": {"fr": "Regrouper tes skills et les partager", "en": "Bundle your skills and share them"},
    },
]


def t(cle: str, lang: str) -> str:
    """Texte dans la langue demandée ; lève KeyError si la clé est inconnue."""
    return TEXTES[cle][lang]
