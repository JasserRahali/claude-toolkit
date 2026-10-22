# Claude Toolkit : plan 1/5 « Fondations » (fiches, recherche, site, CLI, /toolkit cherche)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** une boîte à outils locale qui marche : les fiches sont dans `resources/`, on les cherche en CLI, sur un site
style Atelier et depuis Claude Code ou Copilot CLI (`/toolkit cherche`). Les skills déjà installés sur le Mac
servent de premier contenu.

**Architecture :** un package Python `claude_toolkit` lit les fiches Markdown + YAML du repo (source de vérité). Il
cherche en mémoire (le catalogue reste petit, quelques centaines de fiches) et sert un site FastAPI rendu côté
serveur (Jinja2 + un peu de JS vanilla, aucune étape de build). Le repo est aussi un plugin installable dans
Claude Code et Copilot CLI.

**Tech Stack :** Python ≥ 3.12, FastAPI, Jinja2, uvicorn, PyYAML, markdown-it-py, rapidfuzz, pytest, httpx
(TestClient).

**Spec :** `docs/superpowers/specs/2026-10-22-claude-toolkit-design.md`

## Feuille de route (5 plans, chacun livre un logiciel utilisable)

1. **Fondations** (ce plan) : fiches, recherche, site, CLI, plugin `/toolkit cherche`, import des skills installés.
2. **Capture et tri** : inbox, extracteurs (GitHub, web, YouTube, PDF, image, texte, vidéo + Whisper), bot Telegram,
   onglets À trier et Ajouter, rappel hebdo, `/toolkit trier`.
3. **Mise en ligne** : Docker, CI GHCR, cloudflared partagé, `toolkit.jasser.fr` + Access, synchro repo ↔ VPS,
   écriture depuis le site (statut, favori, note), sauvegardes, test mobile (Playwright).
4. **Générateur** : modèles communs, CLI `toolkit new`, assistant web → zip, vérifications, fiche « Mes créations »,
   cibles Claude Code et Copilot CLI.
5. **Tutos** : moteur de leçons et composants interactifs, parcours Skill (repris du cours existant), Agent, Plugin,
   MCP, Hooks et commandes, progression.

Chaque plan suivant s'écrit une fois le précédent livré.

## Global Constraints

- Repo privé, compte gh perso `JasserRahali` (jamais `j-rahali-ext_bycn`). Commits avec le trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.
- Fiche = `resources/<id>/fiche.md` : front matter YAML puis corps Markdown. `<id>` = `^[a-z0-9]+(-[a-z0-9]+)*$`, ≤ 64 caractères, égal au nom du dossier.
- `type` ∈ `skill, agent, plugin, mcp, hook, commande, prompt, tuto, article, outil`.
- `statut` ∈ `a-tester, garde, ecarte`. `origine` ∈ `trouve, moi`. `source[].type` ∈ `reel, github, pdf, article, youtube, autre`.
- `quand` : obligatoire, une phrase, ≤ 200 caractères. `fait` : 0 à 3 puces. `domaines` : kebab-case minuscule.
- Textes fixes de l'interface (français) : « 🎯 Utilise-le quand… », « Ce que ça fait », « Installer », « 📋 copier », « ✅ copié », barre de recherche « Je veux… », onglet « 🧰 Ma boîte ».
- Style Atelier : fond `#f4efe6`, encre `#2b2420`, bordures 2 px `#2b2420`, ombre `3px 3px 0 #2b2420`, encadré « quand » jaune `#fff3b0`. Couleur par type : skill `#3a86ff`, agent `#8338ec`, mcp `#2b9348`, plugin `#ff6b35`, hook et commande `#ff006e`, prompt `#00a6a6`, tuto `#ffbe0b` (texte encre), article et outil `#6c757d`.
- Mobile d'abord : utilisable dès 360 px, cibles tactiles ≥ 40 px, aucun défilement horizontal.
- Aucun HTML venant d'une fiche n'est interprété (Markdown rendu avec `html=False`, Jinja2 autoescape).
- Pas de base de données dans ce plan : le catalogue est relu depuis le disque.

## Review Focus

1. **Fiche cassée** (YAML invalide, champ obligatoire manquant, id ≠ dossier) : elle est ignorée, le site et la recherche continuent, `toolkit check` la liste avec son chemin et sort en code 1. → tests Task 2 et Task 4.
2. **Requête « naturelle »** (« Je veux relire une PR », accents absents ou en trop, petite faute « reveiw ») : la bonne fiche sort en tête. → tests Task 3.
3. **Chemin malveillant** sur `/r/<id>/fichiers/<nom>` (`../`, `%2e%2e`, nom absent de `fichiers`) : 404, jamais de fichier hors du dossier. → test Task 5.
4. **Catalogue vide** (repo neuf) : l'accueil affiche un état vide amical, la CLI ne plante pas. → tests Task 4 et Task 5.
5. **Contenu hostile** dans note, corps ou commande (`<script>`, `<img onerror>`) : affiché comme texte. → test Task 5.

---

### Task 1 : squelette du projet et modèle de fiche

**Files :**
- Create : `pyproject.toml`, `src/claude_toolkit/__init__.py`, `src/claude_toolkit/fiche.py`, `tests/test_fiche.py`, `tests/conftest.py`, `tests/fixtures/resources/pr-reviewer/fiche.md`, `tests/fixtures/resources/playwright-mcp/fiche.md`, `tests/fixtures/resources/ig-reel-writer/fiche.md`
- Modify : `.gitignore` (ajouter `.venv/`, `__pycache__/`, `*.egg-info/`, `.pytest_cache/`)

**Interfaces :**
- Produces :
  - `@dataclass Source(type: str, url: str, createur: str | None = None, date: datetime.date | None = None)`
  - `@dataclass Fiche(id: str, nom: str, type: str, quand: str, statut: str, fait: list[str], installer: list[str], domaines: list[str], favori: bool, origine: str, source: list[Source], fichiers: list[str], note: str, ajoute_le: date | None, maj_le: date | None, corps: str)` (valeurs par défaut : listes vides, `favori=False`, `origine="trouve"`, `note=""`, `corps=""`, dates `None`)
  - constantes `TYPES`, `STATUTS`, `ORIGINES`, `SOURCE_TYPES` (tuples, dans l'ordre de la section Global Constraints)
  - `class FicheError(ValueError)`
  - `parse_fiche(text: str, id: str) -> Fiche` : lève `FicheError` si le front matter manque ou si le YAML est invalide
  - `validate_fiche(f: Fiche) -> list[str]` : messages en français, liste vide si OK
  - `render_fiche(f: Fiche) -> str` : inverse de `parse_fiche` (ordre des clés : celui du dataclass, sans `id` ni `corps` ; listes vides et `None` omis)
  - `load_fiche(dossier: pathlib.Path) -> Fiche` : lit `dossier/"fiche.md"`, `id = dossier.name`

- [ ] **Step 1 : `pyproject.toml`** : projet `claude-toolkit`, `requires-python = ">=3.12"`, layout `src/`, dépendances `fastapi`, `jinja2`, `uvicorn`, `pyyaml`, `markdown-it-py`, `rapidfuzz` ; extra `dev` = `pytest`, `httpx` ; script `toolkit = "claude_toolkit.cli:main"` ; `[tool.pytest.ini_options] testpaths = ["tests"]`. Créer `.venv` (`python3 -m venv .venv`) puis `.venv/bin/pip install -e '.[dev]'`.
- [ ] **Step 2 : fixtures** : trois fiches réalistes qui reprennent la maquette :
  - `pr-reviewer` : skill, `garde`, favori, `quand: "tu veux qu'une PR soit relue avant de la merger"`, `fait` (dont « Lit le diff et repère les bugs »), domaines `java, code-review, github`, installer `/plugin install pr-reviewer@obra`, source reel `@claude.tips` + github.
  - `playwright-mcp` : mcp, `a-tester`, `quand: "tu veux que Claude pilote un navigateur pour tester une page"`, domaine `tests`.
  - `ig-reel-writer` : agent, `garde`, `quand: "tu veux créer le script d'un reel à partir d'une idée"`, domaine `insta`.

  `conftest.py` expose la fixture `resources_root` : copie de `tests/fixtures` dans `tmp_path`, renvoie la racine (qui contient `resources/`).
- [ ] **Step 3 : tests qui échouent** dans `tests/test_fiche.py` :
  - `test_parse_fiche_complete` : `load_fiche(root/"resources"/"pr-reviewer")` donne `type == "skill"`, `favori is True`, `domaines == ["java","code-review","github"]`, `source[0].type == "reel"`, `corps` non vide.
  - `test_round_trip` : `parse_fiche(render_fiche(f), f.id) == f` pour les trois fixtures.
  - `test_yaml_invalide_leve_FicheError` et `test_sans_front_matter_leve_FicheError`.
  - `test_validate_ok` : `validate_fiche(...) == []` pour les fixtures.
  - `test_validate_erreurs` : paramétré, chaque cas donne au moins un message : type `"truc"`, statut `"fini"`, `quand` vide, `quand` de 201 caractères, 4 puces `fait`, id `"PR_Reviewer"`, domaine `"Code Review"`, source de type `"tiktok"`.
- [ ] **Step 4 : vérifier qu'ils échouent** : `.venv/bin/pytest tests/test_fiche.py -q` → erreurs d'import.
- [ ] **Step 5 : implémenter `fiche.py`** : front matter délimité par `---` en première ligne ; `yaml.safe_load` ; dates YAML → `date` ; clés inconnues ignorées.
- [ ] **Step 6 : vérifier** : `.venv/bin/pytest tests/test_fiche.py -q` → tout passe.
- [ ] **Step 7 : commit** `feat: modèle de fiche (parse, validation, rendu)`.

### Task 2 : catalogue

**Files :**
- Create : `src/claude_toolkit/catalog.py`, `tests/test_catalog.py`

**Interfaces :**
- Consumes : `load_fiche`, `validate_fiche`, `FicheError`, `Fiche` (Task 1).
- Produces :
  - `@dataclass Catalog(root: Path, fiches: list[Fiche], erreurs: list[tuple[Path, str]])`
  - `Catalog.load(root: Path) -> Catalog` (classmethod) : parcourt `root/"resources"/*/fiche.md`, trié par id. Une fiche qui lève `FicheError` ou dont `validate_fiche` renvoie des messages va dans `erreurs` (chemin de `fiche.md`, messages joints par `"; "`) et pas dans `fiches`. Si `resources/` est absent, le catalogue est vide.
  - `Catalog.get(id: str) -> Fiche | None`
  - `Catalog.domaines() -> list[tuple[str, int]]` : (domaine, nombre de fiches), trié par nombre décroissant puis par nom
  - `Catalog.dossier(id: str) -> Path` : `root/"resources"/id`

- [ ] **Step 1 : tests qui échouent** : `test_charge_les_fixtures` (3 fiches, 0 erreur) ; `test_fiche_cassee_ignoree` (ajouter `resources/casse/fiche.md` avec `type: [` → 3 fiches, 1 erreur dont le chemin finit par `casse/fiche.md`) ; `test_fiche_invalide_ignoree` (fiche avec `statut: fini`) ; `test_repo_vide` (`Catalog.load(tmp_path)` → `fiches == []`, `erreurs == []`) ; `test_get` ; `test_domaines_comptes`.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_catalog.py -q`.
- [ ] **Step 3 : implémenter `catalog.py`.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest tests/test_catalog.py -q`.
- [ ] **Step 5 : commit** `feat: catalogue des fiches`.

### Task 3 : recherche « Je veux… »

**Files :**
- Create : `src/claude_toolkit/search.py`, `tests/test_search.py`

**Interfaces :**
- Consumes : `Fiche`.
- Produces :
  - `normaliser(texte: str) -> str` : minuscules, accents retirés (NFKD), ponctuation et tirets → espace, espaces fusionnés
  - `@dataclass Hit(fiche: Fiche, score: float)`
  - `search(fiches: list[Fiche], query: str = "", *, types: set[str] | None = None, domaines: set[str] | None = None, statuts: set[str] | None = None, favoris: bool = False) -> list[Hit]`

Règles (décisions de ce plan) :
- Mots vides retirés de la requête : `je, veux, veut, voudrais, un, une, le, la, les, l, de, des, du, d, pour, a, au, aux, en, et, ou, qui, que, avec, sur, mon, ma, mes, i, want, to, the, an, for, of, my, with`.
- Champs pondérés : `nom` ×3, `quand` ×3, `domaines` ×2, `fait` ×1.5, `note` ×1, `corps` ×0.5. Un mot de la requête « touche » un mot du champ s'il en est le préfixe, ou si les deux mots font ≥ 4 lettres et que `rapidfuzz.fuzz.ratio ≥ 80`. Score = somme, sur les mots de la requête, du plus fort poids touché. Une fiche à score 0 est exclue.
- Requête vide (ou faite seulement de mots vides) → toutes les fiches (score 0) après filtres.
- Sans filtre `statuts`, les fiches `ecarte` sont exclues.
- Tri : favoris d'abord, puis score décroissant, puis date la plus récente (`maj_le`, sinon `ajoute_le`), puis id.

- [ ] **Step 1 : tests qui échouent** (sur les trois fixtures) :
  - `test_requete_naturelle` : `search(f, "Je veux relire une PR")[0].fiche.id == "pr-reviewer"`.
  - `test_accents` : `"créer script reel"` et `"creer script réel"` donnent `ig-reel-writer` en tête.
  - `test_faute` : `"reveiw"` trouve `pr-reviewer` (via le domaine `code-review`).
  - `test_rien_ne_correspond` : `"zzzz"` → `[]`.
  - `test_requete_vide_tout` : 3 résultats, `pr-reviewer` (favori) en premier.
  - `test_filtre_type` : `types={"mcp"}` → seulement `playwright-mcp`.
  - `test_ecarte_cache_par_defaut` : `ig-reel-writer` passé à `ecarte` → absent sans filtre, présent avec `statuts={"ecarte"}`.
  - `test_normaliser` : `normaliser("Écrire, une Légende!") == "ecrire une legende"`.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_search.py -q`.
- [ ] **Step 3 : implémenter `search.py`.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest tests/test_search.py -q`.
- [ ] **Step 5 : commit** `feat: recherche tolérante (accents, fautes, phrases naturelles)`.

### Task 4 : CLI `toolkit` (search, show, check, import-installed)

**Files :**
- Create : `src/claude_toolkit/cli.py`, `src/claude_toolkit/importer.py`, `tests/test_cli.py`, `tests/test_importer.py`

**Interfaces :**
- Consumes : `Catalog`, `search`, `render_fiche`, `Fiche`, `Source`.
- Produces :
  - `main(argv: list[str] | None = None) -> int` (argparse). Racine du repo : `--root`, sinon la variable `TOOLKIT_ROOT`, sinon le premier dossier parent (en partant du dossier courant) qui contient `resources/` ou `.claude-plugin/plugin.json`.
  - `toolkit search "<requête>" [--type T]... [--domaine D]... [--statut S]... [--json] [-n 10]` : en texte, une ligne par résultat `[TYPE] id — quand` (avec ⭐ si favori), ou « Aucun résultat ». `--json` : liste d'objets `{id, nom, type, quand, installer, domaines, statut, favori, score, chemin}`.
  - `toolkit show <id> [--json]` : fiche lisible (ou JSON) ; id inconnu → message et code 1.
  - `toolkit check` : affiche chaque erreur `chemin: message` et sort en code 1 s'il y en a ; sinon `✅ n fiches valides` et code 0.
  - `importer.importer_installes(dossiers: list[Path], resources: Path, aujourd_hui: date) -> list[str]` : pour chaque `<dossier>/<nom>/SKILL.md`, et chaque `SKILL.md` sous `<dossier>/**/skills/*/` (plugins), crée `resources/<id>/fiche.md` si elle n'existe pas : `id` = `name` du SKILL.md (sinon le nom du dossier) mis en kebab-case, `type: skill`, `statut: garde`, `origine: trouve`, `quand` = première phrase de la `description` (coupée au dernier mot entier avant 200 caractères, avec « … »), `note: "Déjà installé : <chemin>"`, `source: [{type: autre, url: <chemin du SKILL.md>}]`, `ajoute_le` = aujourd'hui. Renvoie les ids créés.
  - `toolkit import-installed [--dir D]...` : par défaut `~/.claude/skills`, `~/.copilot/skills`, `~/.copilot/installed-plugins` ; affiche les ids créés.

- [ ] **Step 1 : tests qui échouent** :
  - `test_cli.py` : `main(["--root", root, "search", "relire PR", "--json"])` → code 0, JSON dont le premier `id` est `pr-reviewer` (capsys) ; `show pr-reviewer` contient « 🎯 Utilise-le quand… » ; `show inconnu` → 1 ; `check` sur les fixtures → 0 ; `check` avec une fiche cassée → 1 et le chemin affiché ; `search` sur un repo vide → 0 et « Aucun résultat ».
  - `test_importer.py` : un faux `skills/ig-caption/SKILL.md` (front matter `name: ig-caption`, `description: "Write the Instagram caption. Use when …"`) → fiche créée, `validate_fiche` vide, `quand == "Write the Instagram caption."` ; relancer → aucune création ; une description de 500 caractères sans point → `quand` ≤ 200 et se termine par « … » ; un skill de plugin sous `installed-plugins/m/p/skills/x/SKILL.md` est trouvé.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_cli.py tests/test_importer.py -q`.
- [ ] **Step 3 : implémenter `cli.py` et `importer.py`.**
- [ ] **Step 4 : succès** : même commande, tout passe.
- [ ] **Step 5 : vrai import** : `.venv/bin/toolkit import-installed` puis `.venv/bin/toolkit check` → `✅`. Relire 3 fiches générées au hasard.
- [ ] **Step 6 : commit** `feat: CLI toolkit et import des skills installés` (fiches importées comprises).

### Task 5 : site Atelier (Ma boîte, fiche, recherche live)

**Files :**
- Create : `src/claude_toolkit/web/__init__.py`, `src/claude_toolkit/web/app.py`, `src/claude_toolkit/web/templates/{base,index,fiche,_cartes}.html`, `src/claude_toolkit/web/static/{atelier.css,app.js,manifest.webmanifest,icon.svg}`, `tests/test_web.py`
- Modify : `src/claude_toolkit/cli.py` (sous-commande `serve`), `pyproject.toml` (inclure templates et static dans le package)

**Interfaces :**
- Consumes : `Catalog`, `search`, `Fiche`.
- Produces :
  - `create_app(root: Path) -> fastapi.FastAPI` : le catalogue est rechargé quand un `fiche.md` a changé (mtime le plus récent sous `resources/`, vérifié à chaque requête).
  - `GET /` : paramètres `q`, `type` (répétable), `domaine` (répétable), `favoris=1`. Page complète.
  - `GET /cartes` : mêmes paramètres, ne renvoie que le fragment `_cartes.html` (recherche live).
  - `GET /r/{id}` : page fiche, 404 si inconnue.
  - `GET /r/{id}/fichiers/{nom}` : sert le fichier seulement si `nom` figure dans `fiche.fichiers` et que le chemin résolu reste dans le dossier de la fiche ; sinon 404.
  - `GET /api/search` : même JSON que `toolkit search --json`.
  - `toolkit serve [--port 8080] [--host 127.0.0.1]` lance uvicorn.

Contenu des pages (maquette validée) :
- En-tête « 🧰 La boîte à outils de Jasser », un seul onglet « 🧰 Ma boîte » pour l'instant (les autres arrivent avec leurs plans).
- Accueil : barre « Je veux… » (autofocus sur desktop ; ⌘K / Ctrl+K la focalise), puces des types et des 8 domaines les plus fréquents, puce « ⭐ Favoris », cartes compactes (badge coloré du type, nom, ⭐, « 🎯 » + phrase `quand`). La saisie appelle `/cartes` après 150 ms sans frappe et met l'URL à jour (`history.replaceState`). Sans JS, le formulaire GET marche quand même.
- État vide : « Ta boîte est vide pour l'instant. Lance `toolkit import-installed` ou ajoute ta première ressource. » ; recherche sans résultat : « Rien pour « … ». Essaie avec d'autres mots. »
- Fiche : badges type, statut et ⭐ ; nom ; encadré jaune « 🎯 Utilise-le quand… » ; « Ce que ça fait » ; « Installer » (un bloc par commande, bouton « 📋 copier » qui affiche « ✅ copié » pendant 1,5 s) ; puces domaines (cliquables → accueil filtré) ; sources (📹 reel, 🔗 github/article, ▶️ youtube, 📄 pdf, avec créateur et date) ; fichiers ; « ✏️ Ma note » ; corps Markdown (`html=False`).
- PWA : manifest (`name: "Toolkit"`, `display: standalone`, `background_color: #f4efe6`, `theme_color: #2b2420`), `apple-touch-icon`, `<meta name="viewport" content="width=device-width, initial-scale=1">`.

- [ ] **Step 1 : tests qui échouent** (`fastapi.testclient.TestClient(create_app(root))`) :
  - `test_accueil_liste` : 200, contient `pr-reviewer`, `ig-reel-writer` et « Je veux… ».
  - `test_accueil_recherche` : `/?q=relire+PR` → `pr-reviewer` présent, `ig-reel-writer` absent.
  - `test_cartes_fragment` : `/cartes?type=mcp` ne contient pas `<html` et contient `playwright-mcp`.
  - `test_fiche` : `/r/pr-reviewer` contient « 🎯 Utilise-le quand… », « Installer », `/plugin install pr-reviewer@obra` et « 📋 copier ».
  - `test_fiche_inconnue_404`.
  - `test_fichiers_traversal` : `/r/pr-reviewer/fichiers/..%2F..%2Fpyproject.toml` et `/r/pr-reviewer/fichiers/absent.pdf` → 404 ; un fichier listé dans `fichiers` et présent → 200.
  - `test_xss_echappe` : une fiche avec `note: "<script>alert(1)</script>"` et le corps `<img src=x onerror=alert(1)>` → la page contient `&lt;script&gt;` et ne contient ni `<script>alert` ni `<img src=x`.
  - `test_catalogue_vide` : `create_app(tmp_path)` → `/` répond 200 avec « Ta boîte est vide ».
  - `test_rechargement` : modifier sur disque le `quand` d'une fixture → visible au `GET` suivant.
  - `test_api_search` : `/api/search?q=relire+PR` → JSON dont le premier id est `pr-reviewer`.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_web.py -q`.
- [ ] **Step 3 : implémenter `app.py`, les gabarits, `atelier.css` (voir Global Constraints) et `app.js`.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q` (toute la suite).
- [ ] **Step 5 : contrôle visuel** : `.venv/bin/toolkit serve`, ouvrir http://127.0.0.1:8080 en largeur desktop puis à 375 px : pas de défilement horizontal, recherche live, copie de la commande, ⌘K. Faire une capture et la montrer à l'utilisateur.
- [ ] **Step 6 : commit** `feat: site Atelier (Ma boîte, fiche, recherche live)`.

### Task 6 : plugin `/toolkit cherche` (Claude Code + Copilot CLI) et documentation

**Files :**
- Create : `.claude-plugin/plugin.json`, `skills/toolkit/SKILL.md`, `README.md`, `AGENTS.md`, `tests/test_plugin.py`

**Interfaces :**
- Consumes : la CLI (`toolkit search --json`, `toolkit show --json`).
- Produces : le plugin `claude-toolkit` qui expose le skill `toolkit`. Les plans 2 et 4 y ajouteront `trier` et `new`.

Contenu :
- `plugin.json` : `name: "claude-toolkit"`, `version: "0.1.0"`, `description` en français, `author: {"name": "Jasser Rahali"}`, `skills: "./skills/"` (même forme que mission-radar ; Copilot CLI lit le même manifeste).
- `SKILL.md` : front matter `name: toolkit` et une `description` qui dit **quand** l'utiliser (« Use when the user asks what tool, skill, agent, MCP or plugin they have for a task, says "/toolkit cherche", "qu'est-ce que j'ai pour…", "quel skill pour…" … »), ≤ 1024 caractères. Corps : 1) reformuler le besoin en mots-clés ; 2) lancer `toolkit search "<mots>" --json -n 5` (si `toolkit` est introuvable : `TOOLKIT_ROOT=<repo> <repo>/.venv/bin/python -m claude_toolkit.cli`, chemin du repo indiqué dans le README) ; 3) proposer 1 à 3 fiches avec la raison, en citant la phrase `quand` et la commande `installer` ; 4) proposer de lancer l'installation, et ne la lancer qu'après accord ; 5) si rien ne correspond, le dire et suggérer d'ajouter une ressource. Signaler que `trier` et `new` arriveront plus tard.
- `README.md` (français) : à quoi sert la toolkit, installation sur un nouveau Mac (clone, venv, `pip install -e .`, `toolkit import-installed`), installation du plugin dans Claude Code et dans Copilot CLI depuis le chemin local, commandes CLI, `toolkit serve`, format d'une fiche (tableau de la spec), feuille de route des 5 plans.
- `AGENTS.md` : règles pour les agents : spec et plans dans `docs/superpowers/`, commande de test `.venv/bin/pytest -q`, compte gh perso, les fiches sont la source de vérité, pas d'IA côté serveur.

- [ ] **Step 1 : test qui échoue** `tests/test_plugin.py` : `plugin.json` est un JSON valide avec `name == "claude-toolkit"` et un chemin `skills` qui existe ; chaque `skills/*/SKILL.md` a un front matter avec `name` égal au nom du dossier (kebab-case, ≤ 64) et une `description` non vide de ≤ 1024 caractères contenant « Use when ».
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_plugin.py -q`.
- [ ] **Step 3 : écrire `plugin.json`, `SKILL.md`, `README.md`, `AGENTS.md`.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`.
- [ ] **Step 5 : essai réel** : installer le plugin localement dans Copilot CLI (et dans Claude Code s'il est présent) en suivant le README, puis demander « qu'est-ce que j'ai pour écrire une caption Insta ? ». Le skill doit répondre avec la fiche `ig-caption` importée. Si l'installation locale ne marche pas comme décrit, corriger le README.
- [ ] **Step 6 : commit** `feat: plugin /toolkit cherche + README`.
- [ ] **Step 7 : dépôt GitHub** : avec l'accord de l'utilisateur, `gh repo create JasserRahali/claude-toolkit --private` sous le compte perso (`gh auth token --user JasserRahali`), ajouter `origin`, pousser `main`.
