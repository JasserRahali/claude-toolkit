"""Internationalisation : textes bilingues (fr/en) repris de la maquette B (window.UI)."""

from __future__ import annotations

LANGUES = ("fr", "en")

# Clés et valeurs reprises telles quelles de window.UI de la maquette (data-i18n.js).
TEXTES: dict[str, dict[str, str]] = {
    "hello": {"fr": "Salut Jasser 👋", "en": "Hi Jasser 👋"},
    "q": {"fr": "Tu veux faire quoi\u00a0?", "en": "What do you want to do?"},
    "search": {"fr": "Ex. « relire ma PR », « reel »…", "en": "e.g. “review my PR”, “reel”…"},
    "banner": {"fr": "à compléter", "en": "to complete"},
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
    "delete": {"fr": "Supprimer", "en": "Delete"},
    "open": {"fr": "Ouvrir", "en": "Open"},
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
    "raccourciLien": {"fr": "📱 Le raccourci iPhone", "en": "📱 The iPhone shortcut"},
    "rangeChoix": {"fr": "Choisis la situation", "en": "Pick the situation"},
    "rangeBtn": {"fr": "Ranger", "en": "File it"},
    "plusDetails": {"fr": "Plus de détails", "en": "More details"},
    "champNom": {"fr": "Nom", "en": "Name"},
    "champType": {"fr": "Type", "en": "Type"},
    "champComment": {"fr": "Comment l'utiliser", "en": "How to use it"},
    "champInstaller": {
        "fr": "Installer (une commande par ligne)",
        "en": "Install (one command per line)",
    },
    "champMeilleur": {
        "fr": "⭐ Le meilleur pour cette situation",
        "en": "⭐ Best pick for this situation",
    },
    "dmQ": {"fr": "📩 Le lien arrive par DM ?", "en": "📩 Link coming by DM?"},
    "dmLabel": {"fr": "Le lien arrive par DM", "en": "The link comes by DM"},
    "range": {"fr": "Rangé ✓", "en": "Filed ✓"},
    "aCompleterT": {"fr": "À compléter", "en": "To complete"},
    "aCompleterSub": {
        "fr": "Ces reels attendent leur lien. Colle-le quand tu le reçois.",
        "en": "These reels are waiting for their link. Paste it when you get it.",
    },
    "aCompleterVide": {"fr": "Rien à compléter 🎉", "en": "Nothing to complete 🎉"},
    "colleLien": {"fr": "Colle le lien", "en": "Paste the link"},
    "pdfGros": {"fr": "Ce PDF dépasse 20 Mo.", "en": "This PDF is over 20 MB."},
    "raccourciT": {"fr": "Le raccourci iPhone", "en": "The iPhone shortcut"},
    "raccourciSub": {
        "fr": "Pour ranger depuis la feuille de partage, en 5 étapes.",
        "en": "To file from the share sheet, in 5 steps.",
    },
    "apercu": {"fr": "Aperçu", "en": "Preview"},
    "addSection": {"fr": "Ajouter une section", "en": "Add a section"},
    "addSectionSub": {
        "fr": "Crée une nouvelle situation avec son icône.",
        "en": "Create a new situation with its icon.",
    },
    "sectionId": {"fr": "Identifiant", "en": "Identifier"},
    "sectionIcon": {"fr": "Icône", "en": "Icon"},
    "sectionTitleFr": {"fr": "Titre français", "en": "French title"},
    "sectionTitleEn": {"fr": "Titre anglais", "en": "English title"},
    "sectionSubFr": {"fr": "Description française", "en": "French description"},
    "sectionSubEn": {"fr": "Description anglaise", "en": "English description"},
    "sectionCreate": {"fr": "Créer la section", "en": "Create section"},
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
