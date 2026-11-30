# Claude Toolkit

**English** — A searchable catalogue of AI tooling: skills, agents, MCP servers, plugins, hooks, prompts and tutorials,
each stored as a small Markdown *fiche* (`resources/<id>/fiche.md`). Find the right tool from one sentence
(e.g. "I want to review a PR") via a local website, the `toolkit` CLI, or the `/toolkit` plugin for Claude Code and
GitHub Copilot CLI. Requires Python 3.12+; see installation below. Documentation is mostly in French. Licensed under MIT.

---

Ma boîte à outils IA : skills, agents, MCP, plugins, hooks, prompts et tutos trouvés ou créés, rangés en **fiches**
(`resources/<id>/fiche.md`). On les retrouve en une phrase (« Je veux relire une PR ») depuis un site, un terminal
ou Claude Code / Copilot CLI (`/toolkit cherche`).

Conception complète : [`docs/superpowers/specs/2026-10-22-claude-toolkit-design.md`](docs/superpowers/specs/2026-10-22-claude-toolkit-design.md).

## Installation sur un nouveau Mac

```bash
git clone <url-du-repo> ~/IdeaProjects/Claude_Toolkit
cd ~/IdeaProjects/Claude_Toolkit
brew install python@3.12              # macOS fournit python3 3.9 ; il faut Python >= 3.12
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"      # ou: .venv/bin/pip install -e .
source .venv/bin/activate              # met la commande `toolkit` dans le PATH
toolkit import-installed               # crée des fiches pour les skills/plugins déjà installés
```

Tests : `.venv/bin/pytest -q`.

**IntelliJ** : le dossier `.run/` fournit trois configurations prêtes (menu Run, en haut à droite), avec
l'interpréteur `.venv` : **Toolkit : site local** (`http://127.0.0.1:8080`, debug possible), **Toolkit : tests** et
**Toolkit : check fiches**. En local, la synchro git est désactivée (`TOOLKIT_GIT` non défini).

## Plugin `/toolkit` (Claude Code et Copilot CLI)

Le repo est lui-même un plugin (`.claude-plugin/plugin.json`, `skills/toolkit/`). Copilot CLI lit le même manifeste.
Le skill appelle la commande `toolkit` : activez le venv (ou mettez `.venv/bin` dans le PATH) avant de lancer l'agent,
sinon il se rabat sur `TOOLKIT_ROOT=<repo> <repo>/.venv/bin/python -m claude_toolkit.cli`.

**Essai sans rien installer** (testé avec Copilot CLI) :

```bash
export TOOLKIT_ROOT=~/IdeaProjects/Claude_Toolkit
claude  --plugin-dir ~/IdeaProjects/Claude_Toolkit     # Claude Code
copilot --plugin-dir ~/IdeaProjects/Claude_Toolkit     # Copilot CLI
```

Puis : `/toolkit cherche qu'est-ce que j'ai pour écrire une caption Insta ?`

**Installation durable** (une fois le repo poussé sur GitHub, avec le compte `JasserRahali`) :

```bash
copilot plugin install JasserRahali/claude-toolkit     # Copilot CLI
```

Pour Claude Code, `claude plugin install` passe par un marketplace : ajoutez le repo comme marketplace
(`claude plugin marketplace add <chemin-ou-repo>`) quand un `marketplace.json` y sera publié ; d'ici là,
utilisez `--plugin-dir`.

En mode non interactif (`-p`), l'agent doit avoir le droit d'exécuter `toolkit` ; sinon il lit directement les fiches.

## Commandes CLI

| Commande | Rôle |
|---|---|
| `toolkit search "<texte>" [--json] [-n 5]` | recherche « Je veux… » (tolère accents et fautes) |
| `toolkit show <id> [--json]` | affiche une fiche |
| `toolkit check` | valide toutes les fiches (code 1 s'il y en a de cassées, avec leur chemin) |
| `toolkit import-installed` | crée des fiches `garde` pour ce qui est déjà installé (`~/.claude`, `~/.copilot/installed-plugins`) |
| `toolkit serve [--host] [--port]` | lance le site en local (ou en conteneur, voir `deploy/`) |

La racine est trouvée par `--root` (avant ou après la sous-commande), sinon `TOOLKIT_ROOT`, sinon en remontant
jusqu'au dossier contenant `resources/` ou `.claude-plugin/plugin.json`. `toolkit serve` lit aussi `TOOLKIT_GIT=1`
(synchro git des fiches, pull/commit/push automatiques) et `TOOLKIT_DATA` (dossier d'état runtime, par défaut
`<root>/data`).

## Le site : `toolkit serve`

Mobile d'abord, trois onglets en bas : **🧰 Ma boîte** (« Tu veux faire quoi ? », grille de situations, recherche),
**➕ Ajouter** et **📚 Apprendre**. Une situation ouverte montre **⭐ le meilleur choix** puis les autres outils
utiles, chacun avec « comment l'utiliser » et la commande à copier. Il relit les fiches depuis le disque.

**Ajouter depuis le téléphone**, en un geste, sans terminal ni bot :
- un lien (repo GitHub, reel, article, vidéo) : raccourci iOS **« → Toolkit »** dans la feuille de partage, voir
  `/raccourci` sur le site (pas à pas) ;
- un PDF : dépôt de fichier dans l'onglet **➕** ;
- un lien reçu par DM (qu'on ne peut pas partager vers un raccourci) : la fiche est rangée en `a-completer` et
  listée sur `/a-completer`, à compléter plus tard.

Hébergé en continu sur `toolkit.jasser.fr` (VPS, Docker, Cloudflare Access) : voir `deploy/README.md`.

## Format d'une fiche

`resources/<id>/fiche.md` : front matter YAML puis corps Markdown libre. `<id>` est en kebab-case, ≤ 64 caractères,
identique au nom du dossier.

| Champ | Contenu |
|---|---|
| `nom` | nom court (ex. `pr-reviewer`) |
| `type` | `skill` · `agent` · `plugin` · `mcp` · `hook` · `commande` · `prompt` · `tuto` · `article` · `annuaire` · `outil` |
| `quand` | **une phrase** (≤ 200 caractères), « Utilise-le quand… » |
| `fait` | 1 à 3 puces : ce que ça fait |
| `installer` | commande(s) exacte(s), si applicable |
| `domaines` | ex. `java`, `insta`, `ecriture`, `devops`, `code-review` (kebab-case, liste ouverte) |
| `statut` | `a-tester` · `garde` · `ecarte` |
| `favori` | booléen |
| `origine` | `trouve` ou `moi` (Mes créations) |
| `source` | liste de `{type: reel/github/pdf/article/youtube/autre, url, createur, date}` |
| `fichiers` | PDF, transcription, miniature présents dans le dossier |
| `note` | note perso courte |
| `ajoute_le`, `maj_le` | dates |

## Feuille de route

1. **Fondations** (livré) : fiches, recherche, site, CLI, plugin `/toolkit cherche`, import de l'existant.
2. **Capture et rangement depuis le téléphone** (livré) : extraction de liens et PDF, pré-remplissage de fiche,
   raccourci iOS, fiches `a-completer` pour les liens reçus par DM.
3. **Mise en ligne** (livré) : Docker, CI GHCR, `toolkit.jasser.fr` + Cloudflare Access, synchro git des fiches
   (voir `deploy/README.md`).
4. **Générateur** : `toolkit new`, assistant web, vérifications, cibles Claude Code et Copilot CLI.
5. **Tutos** : leçons interactives (Skill, Agent, Plugin, MCP, Hooks et commandes).
