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
    "bestPick": {"fr": "Le meilleur choix", "en": "Best pick"},
    "moreActions": {"fr": "Plus d'actions pour", "en": "More actions for"},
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
    "file": {"fr": "Fichier PDF", "en": "PDF file"},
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
    "raccourciLien": {"fr": "Le raccourci iPhone", "en": "The iPhone shortcut"},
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
    "dmQ": {"fr": "Le lien arrive par DM ?", "en": "Link coming by DM?"},
    "dmLabel": {"fr": "Le lien arrive par DM", "en": "The link comes by DM"},
    "range": {"fr": "Rangé ✓", "en": "Filed ✓"},
    "aCompleterT": {"fr": "À compléter", "en": "To complete"},
    "aCompleterSub": {
        "fr": "Ces reels attendent leur lien. Colle-le quand tu le reçois.",
        "en": "These reels are waiting for their link. Paste it when you get it.",
    },
    "aCompleterVide": {"fr": "Rien à compléter, tout est rangé.", "en": "Nothing to complete, all filed."},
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
    "skip": {"fr": "Aller au contenu", "en": "Skip to content"},
    "theme": {"fr": "Changer de thème", "en": "Switch theme"},
    "langue": {"fr": "Langue", "en": "Language"},
    "paste": {"fr": "Coller", "en": "Paste"},
    "busy": {"fr": "Un instant…", "en": "One moment…"},
    "deleteConfirm": {"fr": "Supprimer « {nom} » ?", "en": "Delete “{nom}”?"},
    "whatT": {"fr": "Ce que ça fait", "en": "What it does"},
    "installT": {"fr": "Installer", "en": "Install"},
    "sourcesT": {"fr": "Sources", "en": "Sources"},
    "noteT": {"fr": "Ma note", "en": "My note"},
    "seenOn": {"fr": "Vu sur", "en": "Seen on"},
    "docT": {"fr": "Documentation", "en": "Documentation"},
    "raccourciSubCourt": {
        "fr": "Range depuis la feuille de partage",
        "en": "File straight from the share sheet",
    },
    "chercherAide": {
        "fr": "Tape un mot : nom, usage, situation…",
        "en": "Type a word: name, use, situation…",
    },
    "resultats": {"fr": "résultats", "en": "results"},
    "resultat": {"fr": "résultat", "en": "result"},
    "outilsT": {"fr": "Outils", "en": "Tools"},
    "videSituation": {
        "fr": "Aucun outil ici pour l'instant.",
        "en": "No tools here yet.",
    },
    "videSituationCta": {"fr": "Ajouter un outil", "en": "Add a tool"},
    "sectionEmojiAide": {"fr": "Un seul emoji", "en": "A single emoji"},
    "sectionIdAide": {
        "fr": "minuscules et tirets, ex. mon-idee",
        "en": "lowercase and dashes, e.g. my-idea",
    },
    "dmAide": {"fr": "Mot à commenter pour recevoir le lien", "en": "Word to comment to get the link"},
    "sectionCreate": {"fr": "Créer la section", "en": "Create section"},
}

TEXTES.update(
    {
        # Annuler, favoris, récents
        "supprime": {"fr": "supprimé", "en": "deleted"},
        "annuler": {"fr": "Annuler", "en": "Undo"},
        "fermer": {"fr": "Fermer", "en": "Close"},
        "favorisT": {"fr": "Favoris", "en": "Favourites"},
        "favoriOn": {"fr": "Retirer des favoris", "en": "Remove from favourites"},
        "favoriOff": {"fr": "Ajouter aux favoris", "en": "Add to favourites"},
        "toutCopier": {"fr": "Tout copier", "en": "Copy all"},
        "commandes": {"fr": "commandes", "en": "commands"},
        # Sélection et déplacement
        "selectionner": {"fr": "Sélectionner", "en": "Select"},
        "selectionnes": {"fr": "sélectionné(s)", "en": "selected"},
        "deplacerVers": {"fr": "Déplacer vers…", "en": "Move to…"},
        "deplacer": {"fr": "Déplacer", "en": "Move"},
        "deplaces": {"fr": "outil(s) déplacé(s) ici", "en": "tool(s) moved here"},
        "importes": {"fr": "outil(s) importé(s) ici", "en": "tool(s) imported here"},
        "rangeDans": {"fr": "dans", "en": "in"},
        "voirFiche": {"fr": "Voir la fiche", "en": "Open it"},
        "pasLaBonne": {"fr": "Pas la bonne ? Déplace-le :", "en": "Wrong place? Move it:"},
        "plusSituations": {"fr": "Autres situations", "en": "Other situations"},
        # Kits
        "partager": {"fr": "Partager", "en": "Share"},
        "partagerKit": {"fr": "Partager le kit", "en": "Share the kit"},
        "telechargerKit": {"fr": "Télécharger (.json)", "en": "Download (.json)"},
        "kitCopie": {"fr": "Kit copié ✓", "en": "Kit copied ✓"},
        "importerT": {"fr": "Importer un kit", "en": "Import a kit"},
        "importerSub": {
            "fr": "Un ami t'a envoyé son kit ? Ajoute ses outils à ta boîte.",
            "en": "A friend sent you their kit? Add their tools to your box.",
        },
        "importerColler": {"fr": "Colle le contenu du kit (.json)", "en": "Paste the kit content (.json)"},
        "importerFichier": {"fr": "ou choisis le fichier", "en": "or pick the file"},
        "importerVoir": {"fr": "Voir le contenu", "en": "Preview"},
        "importerBtn": {"fr": "Importer la sélection", "en": "Import selection"},
        "importerNouvelle": {
            "fr": "Nouvelle situation : elle sera créée.",
            "en": "New situation: it will be created.",
        },
        "importerExiste": {
            "fr": "Tu as déjà cette situation : les outils y seront ajoutés.",
            "en": "You already have this situation: tools will be added to it.",
        },
        "importerDeja": {"fr": "déjà dans ta boîte", "en": "already in your box"},
        "importerAide": {
            "fr": "Les outils importés arrivent « à tester ». Tes notes et favoris ne sont jamais exportés.",
            "en": "Imported tools arrive as “to test”. Your notes and favourites are never exported.",
        },
        # Ordre
        "ordreT": {"fr": "Réorganiser", "en": "Reorder"},
        "ordreSub": {
            "fr": "Glisse les situations, ou utilise les flèches.",
            "en": "Drag the situations, or use the arrows.",
        },
        "ordreSave": {"fr": "Enregistrer l'ordre", "en": "Save order"},
        "monter": {"fr": "Monter", "en": "Move up"},
        "descendre": {"fr": "Descendre", "en": "Move down"},
        "glisser": {"fr": "Glisser pour déplacer", "en": "Drag to reorder"},
        # Veille
        "veilleT": {"fr": "Veille GitHub", "en": "GitHub watch"},
        "veilleSub": {
            "fr": "Les repos de tes outils : mises à jour et nouveaux skills.",
            "en": "Your tools' repos: updates and new skills.",
        },
        "veilleVerifier": {"fr": "Vérifier maintenant", "en": "Check now"},
        "veilleJamais": {"fr": "Pas encore vérifié.", "en": "Never checked yet."},
        "veilleLe": {"fr": "Vérifié le", "en": "Checked on"},
        "veilleSuivis": {"fr": "repos suivis", "en": "repos watched"},
        "veilleNouveaux": {"fr": "nouveaux skills", "en": "new skills"},
        "veilleMaj": {"fr": "Mis à jour depuis ta fiche", "en": "Updated since your card"},
        "veilleAJour": {"fr": "À jour", "en": "Up to date"},
        "veilleRien": {
            "fr": "Aucun repo GitHub trouvé dans tes fiches.",
            "en": "No GitHub repo found in your cards.",
        },
        "veilleBanner": {"fr": "nouveaux skills chez tes créateurs", "en": "new skills from your creators"},
        "veilleBannerSub": {"fr": "Veille GitHub · Toucher pour voir", "en": "GitHub watch · Tap to see"},
        "veilleAjouter": {"fr": "Ajouter", "en": "Add"},
        "veillePousse": {"fr": "Dernier push", "en": "Last push"},
        # Capture
        "fluxRecu": {"fr": "Reçu", "en": "Received"},
        "fluxAnalyse": {"fr": "Analysé", "en": "Analysed"},
        "fluxRanger": {"fr": "À ranger", "en": "File it"},
        "suggere": {"fr": "Suggéré", "en": "Suggested"},
        # Palette
        "palettePh": {"fr": "Aller à… situation, outil, action", "en": "Go to… situation, tool, action"},
        "paletteVide": {"fr": "Rien ne correspond.", "en": "No match."},
        "paletteSituations": {"fr": "Situations", "en": "Situations"},
        "paletteOutils": {"fr": "Outils", "en": "Tools"},
        "paletteActions": {"fr": "Actions", "en": "Actions"},
        "paletteAide": {"fr": "↑↓ choisir · ↵ ouvrir · Échap fermer", "en": "↑↓ pick · ↵ open · Esc close"},
        "paletteOuvrir": {"fr": "Aller à… (⌘K)", "en": "Go to… (⌘K)"},
        # Apprendre
        "demarrerT": {"fr": "Bien démarrer", "en": "Getting started"},
        "demarrerSub": {"fr": "Toolkit en 30 secondes", "en": "Toolkit in 30 seconds"},
        "tutosT": {"fr": "Fabriquer tes outils", "en": "Build your own tools"},
        "guidesT": {"fr": "Guides de tes outils", "en": "Guides for your tools"},
        "guidesSub": {
            "fr": "Installer, dire, obtenir : chaque outil en 3 gestes.",
            "en": "Install, say, get: every tool in 3 moves.",
        },
        "etape": {"fr": "Étape", "en": "Step"},
        "guideBtn": {"fr": "Guide pas à pas", "en": "Step-by-step guide"},
        "etapeInstaller": {"fr": "Installe-le", "en": "Install it"},
        "etapeInstallerSans": {
            "fr": "Pas de commande : ouvre la source pour l'installer.",
            "en": "No command: open the source to install it.",
        },
        "etapeQuand": {"fr": "Quand t'en servir", "en": "When to use it"},
        "etapeDire": {"fr": "Dis-le à Claude", "en": "Tell Claude"},
        "etapeObtenir": {"fr": "Ce que tu obtiens", "en": "What you get"},
        "etapePlus": {"fr": "Pour aller plus loin", "en": "Go further"},
        "voirSource": {"fr": "Ouvrir la source", "en": "Open the source"},
        "tutoSuivant": {"fr": "Tuto suivant", "en": "Next tutorial"},
        "minutes": {"fr": "min", "en": "min"},
        # Aide
        "aideT": {"fr": "Aide", "en": "Help"},
        "aideBtn": {"fr": "Comment ça marche ?", "en": "How does it work?"},
        "aideOk": {"fr": "C'est parti", "en": "Let's go"},
        # Hors ligne, divers
        "horsLigneT": {"fr": "Pas de connexion", "en": "You're offline"},
        "horsLigneSub": {
            "fr": "Les pages déjà ouvertes restent disponibles. Réessaie quand le réseau revient.",
            "en": "Pages you already opened stay available. Try again when you're back online.",
        },
        "reessayer": {"fr": "Réessayer", "en": "Try again"},
        "plusT": {"fr": "Plus", "en": "More"},
    }
)

# Les 4 tutos de l'écran « Apprendre » : de vrais pas-à-pas, bilingues.
TUTOS: list[dict] = [
    {
        "id": "skill",
        "emoji": "🧩",
        "type": "skill",
        "duree": 5,
        "titre": {"fr": "Créer un skill en 5 minutes", "en": "Build a skill in 5 minutes"},
        "sous": {
            "fr": "Un dossier, un fichier SKILL.md, et Claude sait faire un truc de plus",
            "en": "One folder, one SKILL.md file, and Claude knows one more trick",
        },
        "etapes": {
            "fr": [
                ("Crée le dossier", "Un skill personnel vit dans ~/.claude/skills (ou .claude/skills dans un projet pour le partager avec l'équipe).", "mkdir -p ~/.claude/skills/mon-skill"),
                ("Écris SKILL.md", "La description dit à Claude QUAND utiliser le skill : sois précis, c'est elle qui le déclenche.", "---\nname: mon-skill\ndescription: Utilise ce skill quand je demande de préparer une release.\n---\n# Préparer une release\n\n1. Vérifie que les tests passent.\n2. Mets à jour le CHANGELOG.\n3. Propose le tag de version."),
                ("Teste-le", "Ouvre une nouvelle session Claude Code et demande quelque chose qui correspond à la description. Claude charge le skill tout seul.", "prépare la release"),
                ("Améliore-le", "Ajoute des scripts ou des fichiers de référence dans le dossier et cite-les dans SKILL.md. Garde le fichier court : les détails vont dans les annexes.", ""),
                ("Range-le ici", "Touche + dans Toolkit et colle le chemin ou le lien GitHub : il rejoint ta boîte.", ""),
            ],
            "en": [
                ("Create the folder", "A personal skill lives in ~/.claude/skills (or .claude/skills inside a project to share it with your team).", "mkdir -p ~/.claude/skills/my-skill"),
                ("Write SKILL.md", "The description tells Claude WHEN to use the skill: be specific, it's what triggers it.", "---\nname: my-skill\ndescription: Use this skill when I ask to prepare a release.\n---\n# Prepare a release\n\n1. Check the tests pass.\n2. Update the CHANGELOG.\n3. Suggest the version tag."),
                ("Try it", "Start a new Claude Code session and ask for something that matches the description. Claude loads the skill on its own.", "prepare the release"),
                ("Improve it", "Add scripts or reference files to the folder and mention them in SKILL.md. Keep the file short: details go in the extras.", ""),
                ("File it here", "Tap + in Toolkit and paste the path or the GitHub link: it joins your box.", ""),
            ],
        },
    },
    {
        "id": "agent",
        "emoji": "🤖",
        "type": "agent",
        "duree": 5,
        "titre": {"fr": "Créer un agent", "en": "Build an agent"},
        "sous": {
            "fr": "Un sous-agent spécialisé, avec ses propres outils",
            "en": "A specialised subagent with its own tools",
        },
        "etapes": {
            "fr": [
                ("Ouvre le gestionnaire", "Dans Claude Code, la commande /agents crée et modifie tes sous-agents, pas à pas.", "/agents"),
                ("Ou écris le fichier", "Un agent est un fichier Markdown dans ~/.claude/agents (perso) ou .claude/agents (projet).", "---\nname: relecteur\ndescription: Relit le diff courant et signale bugs et tests manquants. À utiliser après chaque modification.\ntools: Read, Grep, Glob, Bash\n---\nTu es un relecteur exigeant mais bienveillant.\nLis le diff, liste les bugs probables, puis les tests manquants."),
                ("Délègue-lui", "Demande-le par son nom, ou laisse Claude choisir grâce à la description.", "utilise l'agent relecteur sur mes changements"),
                ("Garde-le focalisé", "Un agent = un métier. Limite ses outils au strict nécessaire : il sera plus rapide et plus sûr.", ""),
            ],
            "en": [
                ("Open the manager", "In Claude Code, the /agents command creates and edits your subagents step by step.", "/agents"),
                ("Or write the file", "An agent is a Markdown file in ~/.claude/agents (personal) or .claude/agents (project).", "---\nname: reviewer\ndescription: Reviews the current diff and flags bugs and missing tests. Use after every change.\ntools: Read, Grep, Glob, Bash\n---\nYou are a demanding but kind reviewer.\nRead the diff, list likely bugs, then missing tests."),
                ("Delegate to it", "Ask for it by name, or let Claude pick it from the description.", "use the reviewer agent on my changes"),
                ("Keep it focused", "One agent = one job. Limit its tools to what it needs: faster and safer.", ""),
            ],
        },
    },
    {
        "id": "mcp",
        "emoji": "🔌",
        "type": "mcp",
        "duree": 3,
        "titre": {"fr": "Brancher un MCP", "en": "Connect an MCP"},
        "sous": {
            "fr": "Donner à Claude un accès à un outil externe",
            "en": "Give Claude access to an external tool",
        },
        "etapes": {
            "fr": [
                ("Ajoute le serveur", "Un serveur MCP local se lance avec une commande. Exemple avec Playwright, pour piloter un navigateur :", "claude mcp add playwright -- npx @playwright/mcp@latest"),
                ("Ou un serveur distant", "Certains services exposent une URL MCP : branche-la en HTTP.", "claude mcp add --transport http mon-service https://exemple.com/mcp"),
                ("Choisis la portée", "--scope user le rend dispo partout ; --scope project l'écrit dans .mcp.json pour l'équipe.", "claude mcp add --scope user playwright -- npx @playwright/mcp@latest"),
                ("Vérifie", "Liste les serveurs, puis tape /mcp dans une session pour voir leur état.", "claude mcp list"),
                ("Utilise-le", "Demande simplement : Claude appelle les outils du serveur quand c'est utile.", "ouvre localhost:8080 et fais une capture de la page d'accueil"),
            ],
            "en": [
                ("Add the server", "A local MCP server starts with a command. Example with Playwright, to drive a browser:", "claude mcp add playwright -- npx @playwright/mcp@latest"),
                ("Or a remote server", "Some services expose an MCP URL: connect it over HTTP.", "claude mcp add --transport http my-service https://example.com/mcp"),
                ("Pick the scope", "--scope user makes it available everywhere; --scope project writes it to .mcp.json for the team.", "claude mcp add --scope user playwright -- npx @playwright/mcp@latest"),
                ("Check it", "List the servers, then type /mcp in a session to see their status.", "claude mcp list"),
                ("Use it", "Just ask: Claude calls the server's tools when useful.", "open localhost:8080 and screenshot the home page"),
            ],
        },
    },
    {
        "id": "plugin",
        "emoji": "📦",
        "type": "plugin",
        "duree": 8,
        "titre": {"fr": "Publier un plugin", "en": "Publish a plugin"},
        "sous": {"fr": "Regrouper tes skills et les partager", "en": "Bundle your skills and share them"},
        "etapes": {
            "fr": [
                ("Structure le dossier", "Un plugin regroupe skills, agents, commandes et hooks, avec un manifeste.", "mon-plugin/\n  .claude-plugin/plugin.json\n  skills/mon-skill/SKILL.md\n  agents/relecteur.md\n  commands/release.md"),
                ("Écris le manifeste", "Le nom, une version et une description suffisent.", '{\n  "name": "mon-plugin",\n  "version": "1.0.0",\n  "description": "Mes skills de release"\n}'),
                ("Crée une marketplace", "À la racine du repo, .claude-plugin/marketplace.json liste tes plugins.", '{\n  "name": "mes-outils",\n  "owner": {"name": "Jasser"},\n  "plugins": [\n    {"name": "mon-plugin", "source": "./mon-plugin"}\n  ]\n}'),
                ("Teste en local", "Ajoute la marketplace depuis le dossier, puis installe le plugin.", "/plugin marketplace add ./mes-outils\n/plugin install mon-plugin@mes-outils"),
                ("Partage", "Pousse le repo sur GitHub : n'importe qui l'installe avec ces deux lignes.", "/plugin marketplace add jasser/mes-outils\n/plugin install mon-plugin@mes-outils"),
            ],
            "en": [
                ("Lay out the folder", "A plugin bundles skills, agents, commands and hooks, with a manifest.", "my-plugin/\n  .claude-plugin/plugin.json\n  skills/my-skill/SKILL.md\n  agents/reviewer.md\n  commands/release.md"),
                ("Write the manifest", "A name, a version and a description are enough.", '{\n  "name": "my-plugin",\n  "version": "1.0.0",\n  "description": "My release skills"\n}'),
                ("Create a marketplace", "At the repo root, .claude-plugin/marketplace.json lists your plugins.", '{\n  "name": "my-tools",\n  "owner": {"name": "Jasser"},\n  "plugins": [\n    {"name": "my-plugin", "source": "./my-plugin"}\n  ]\n}'),
                ("Test locally", "Add the marketplace from the folder, then install the plugin.", "/plugin marketplace add ./my-tools\n/plugin install my-plugin@my-tools"),
                ("Share it", "Push the repo to GitHub: anyone installs it with these two lines.", "/plugin marketplace add jasser/my-tools\n/plugin install my-plugin@my-tools"),
            ],
        },
    },
]


def t(cle: str, lang: str) -> str:
    """Texte dans la langue demandée ; lève KeyError si la clé est inconnue."""
    return TEXTES[cle][lang]
