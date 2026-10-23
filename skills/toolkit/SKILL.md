---
name: toolkit
description: >-
  Search the user's personal toolkit of AI resources (skills, agents, MCP
  servers, plugins, hooks, prompts, tutorials) and recommend what they already
  have for a task. Use when the user asks what tool, skill, agent, MCP or plugin
  they have for something, says "/toolkit cherche", "qu'est-ce que j'ai pour…",
  "quel skill pour…", "j'ai un outil pour…", or describes a task and wonders
  whether a resource from their toolkit fits.
---

# toolkit cherche

Retrouve dans les fiches de la toolkit (`resources/<id>/fiche.md`) ce que l'utilisateur a déjà pour un besoin.

## Marche à suivre

1. **Reformuler le besoin** en 2 à 5 mots-clés (français ou anglais, sans mots vides).
2. **Chercher** : `toolkit search "<mots>" --json -n 5`.
   Si `toolkit` est introuvable, utiliser le repo directement :
   `TOOLKIT_ROOT=<repo> <repo>/.venv/bin/python -m claude_toolkit.cli search "<mots>" --json -n 5`
   (`<repo>` = la racine du plugin, soit deux dossiers au-dessus de ce `SKILL.md` : le dossier qui contient `.claude-plugin/plugin.json`).
   Pour le détail d'une fiche : `toolkit show <id> --json`.
3. **Proposer 1 à 3 fiches**, pas plus : nom, type, pourquoi elle correspond, la phrase `quand` citée telle quelle, et la commande `installer` si elle existe.
4. **Proposer d'installer** la ressource retenue. Ne lancer la commande `installer` qu'après un accord explicite.
5. **Si rien ne correspond**, le dire franchement (ne rien inventer) et suggérer d'ajouter une ressource à la toolkit.

## À venir

`/toolkit new` (générer une ressource) arrivera dans un plan suivant. Si l'utilisateur le demande, dire que ce
n'est pas encore disponible.

## Ajouter une ressource

Pas de tri ni de commande côté agent : l'utilisateur range lui-même depuis le site (`toolkit serve`, hébergé en
continu sur `toolkit.jasser.fr`). En un geste depuis son téléphone : raccourci iOS **« → Toolkit »** (recette sur
`/raccourci`) pour un lien, dépôt de fichier dans l'onglet **➕** pour un PDF. Si l'utilisateur demande comment
ajouter quelque chose, le rediriger vers le site plutôt que de proposer une action de l'agent.
