# Toolkit v2 (situations, capture en un geste, style B) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remplacer le site « Atelier » par l'app v2 : accueil par situations, ⭐ meilleur choix, capture en un écran
depuis l'iPhone, style B bilingue clair/sombre, hébergée sur `toolkit.jasser.fr` et synchronisée avec git.

**Architecture:** Une seule app FastAPI + Jinja2 rendue côté serveur, un peu de JS (bascules, copier). Les fiches
restent des fichiers `resources/<id>/fiche.md` dans le repo ; le serveur les écrit puis fait commit + push. Les
situations vivent dans `situations.yaml`. L'extraction de liens est reprise de la branche `feat/capture-tri`, sans
vidéo ni transcription.

**Tech Stack:** Python 3.12+, FastAPI, Jinja2, PyYAML, httpx + truststore, trafilatura, pypdf, yt-dlp (métadonnées
seulement), pytest. Docker, GitHub Actions → GHCR, Cloudflare Tunnel + Access.

**Spec:** `docs/superpowers/specs/2026-10-24-toolkit-v2-design.md`. Maquette de référence (hors repo) :
`~/.copilot/session-state/3a9485f4-91cf-4033-a635-9277c8e3e211/files/mockups/b2.html`, `b2.css`, `app-i18n.js`,
`data-i18n.js`. Le builder les lit et reprend couleurs, espacements et textes.

**Base :** branche `feat/v2` créée depuis `main`. Ne pas merger `feat/capture-tri` ; on y reprend des fichiers avec
`git checkout feat/capture-tri -- <chemin>`.

## Global Constraints

- Aucun processus à lancer à part le serveur web : pas de bot, pas de worker, pas de transcription, pas d'IA.
- Rangement : au plus **deux écrans** entre « je partage » et « c'est rangé » (`/ajouter` → `/ranger`).
- Toute chaîne visible existe en FR et en EN ; langue par cookie `tk-lang` (`fr` par défaut), thème par cookie
  `tk-theme` (`dark` par défaut), appliqués côté serveur sur `<html lang data-theme>` (pas de flash).
- Situations de départ, dans cet ordre : `debug` 🐛, `feature` 🚀, `review` 👀, `mission` 💼, `insta` 📸, `creer` 🛠,
  `comprendre` 🔍, avec les titres et sous-titres FR/EN de `data-i18n.js`.
- Une situation a **au plus un** ⭐ meilleur choix ; ranger une fiche comme ⭐ retire l'étoile à l'ancienne.
- Statuts : `a-tester`, `garde`, `ecarte`, `a-completer`. Une fiche rangée depuis le site est `a-tester`, ou
  `a-completer` quand le lien arrive par DM.
- Mobile d'abord : utilisable à 360 px, cibles tactiles ≥ 40 px.
- Entrées réseau : `extraction.client_http()` (truststore), délais bornés ; une extraction qui échoue n'empêche
  jamais de ranger.
- PDF déposé : 20 Mo max.
- Le serveur ne s'expose qu'au réseau Docker (aucun `ports:` dans le compose) ; l'accès passe par Cloudflare Access.
- Commits avec le trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.
- Tests : `.venv/bin/pytest -q`, tous verts à la fin de chaque tâche.

## Review Focus

1. **Lien Instagram bloqué** (cas normal) : `/ajouter?url=<reel>` affiche quand même l'écran de rangement, avec la
   source `reel` et un nom vide à remplir, et un message doux. → test `test_ajouter_extraction_echoue_reste_rangeable`
   (Tâche 6).
2. **Deux rangements du même nom** : le second reçoit l'id `<slug>-2`, il n'écrase jamais le premier. → test
   `test_ranger_id_unique` (Tâche 6).
3. **Push git impossible** (hors ligne, conflit) : la fiche est quand même enregistrée et commitée en local, l'écran
   dit « pas encore envoyé », et le push suivant envoie tout. → test `test_depot_push_echoue_puis_rattrape` (Tâche 5).
4. **Texte partagé qui contient un lien au milieu** (Instagram partage « Regarde ce reel https://… ») : on prend le
   premier lien. → test `test_ajouter_texte_avec_lien` (Tâche 6).
5. **Situation inconnue dans une fiche** (faute de frappe à la main sur le Mac) : la fiche reste chargée et visible
   dans la recherche, elle n'apparaît simplement dans aucune situation, et `toolkit check` le signale. → test
   `test_situation_inconnue_signalee` (Tâche 1).

---

## Structure des fichiers

| Fichier | Rôle |
|---|---|
| `situations.yaml` | Liste ordonnée des situations (id, emoji, titre/sous-titre FR+EN). Éditable. |
| `src/claude_toolkit/fiche.py` | Modèle de fiche : nouveaux champs `situations`, `meilleur`, `comment`, `mot`. |
| `src/claude_toolkit/situations.py` | Charger `situations.yaml`, regrouper les fiches par situation. |
| `src/claude_toolkit/catalog.py` | Inchangé sauf l'avertissement « situation inconnue ». |
| `src/claude_toolkit/extraction/*` | Repris de `feat/capture-tri`, Instagram sans téléchargement. |
| `src/claude_toolkit/prefill.py` | Extrait → brouillon de fiche (nom, type, installer, mot à commenter…). |
| `src/claude_toolkit/depot.py` | Synchronisation git : pull, commit, push. |
| `src/claude_toolkit/rangement.py` | Écrire une fiche depuis le formulaire (id unique, ⭐ exclusif, PDF). |
| `src/claude_toolkit/web/i18n.py` | Textes de l'interface FR/EN. |
| `src/claude_toolkit/web/app.py` | Routes. |
| `src/claude_toolkit/web/templates/*.html` | Gabarits style B. |
| `src/claude_toolkit/web/static/toolkit.css`, `toolkit.js` | Style B et petites interactions. |
| `Dockerfile`, `deploy/docker-compose.yml`, `deploy/README.md`, `.github/workflows/image.yml` | Hébergement. |

---

### Task 1: Modèle de fiche v2 et situations

**Files:**
- Create: `situations.yaml`, `src/claude_toolkit/situations.py`, `tests/test_situations.py`
- Modify: `src/claude_toolkit/fiche.py`, `src/claude_toolkit/cli.py` (`_cmd_check`), `tests/test_fiche.py`,
  `tests/conftest.py`, `tests/fixtures/` (ajouter `situations.yaml` et des situations aux 3 fiches de test),
  `.gitignore` (ajouter `data/`)
- Import: `git checkout feat/capture-tri -- resources/rea-reverse-engineer-anything resources/anthropic-skills resources/agent-skills-anthropic`

**Interfaces:**
- Produces:
  - `Fiche` gagne `situations: list[str]`, `meilleur: list[str]`, `comment: str = ""`, `mot: str = ""`.
  - `STATUTS = ("a-tester", "garde", "ecarte", "a-completer")`.
  - `@dataclass Situation(id: str, emoji: str, titre: dict[str, str], sous: dict[str, str])` (clés `fr`, `en`).
  - `charger_situations(root: Path) -> list[Situation]` (fichier absent → `[]`).
  - `@dataclass Groupe(situation: Situation, meilleur: Fiche | None, autres: list[Fiche])` avec la propriété
    `nb: int` (= meilleur + autres).
  - `grouper(fiches: list[Fiche], situations: list[Situation]) -> list[Groupe]` : ordre des situations ; fiches
    `ecarte` et `a-completer` exclues ; `meilleur` = la fiche dont `meilleur` contient l'id, sinon `None` ; `autres`
    triées comme `search()` sans requête (favori, date, id).
  - `situations_inconnues(fiches, situations) -> list[tuple[str, str]]` : paires `(id_fiche, id_situation)`.

`situations.yaml` :

```yaml
- id: debug
  emoji: "🐛"
  titre: {fr: Corriger un bug, en: Fix a bug}
  sous: {fr: "Un test casse, un comportement bizarre", en: "A failing test, weird behaviour"}
# … feature, review, mission, insta, creer, comprendre : textes de data-i18n.js
```

- [ ] **Step 1: Tests du modèle** (`tests/test_fiche.py`)
  - `test_champs_v2_aller_retour` : une fiche avec `situations: [debug]`, `meilleur: [debug]`, `comment: "Dis : « debug »"`
    survit à `parse_fiche` → `render_fiche` → `parse_fiche` à l'identique ; une fiche sans ces champs ne les écrit pas.
  - `test_statut_a_completer_exige_mot` : `statut: a-completer` sans `mot` → `validate_fiche` contient
    `"« mot » obligatoire quand le statut est a-completer"`.
  - `test_meilleur_hors_situations` : `meilleur: [review]` avec `situations: [debug]` → erreur
    `"meilleur « review » absent de situations"`.
  - `test_situation_pas_kebab` : `situations: ["Debug"]` → erreur `"situation « Debug » invalide : kebab-case minuscule"`.
- [ ] **Step 2: Tests des situations** (`tests/test_situations.py`)
  - `test_charger_situations_ordre` : avec le `situations.yaml` du repo, les ids valent
    `["debug","feature","review","mission","insta","creer","comprendre"]` et `titre["en"]` de `feature` vaut
    `"Build a feature"`.
  - `test_grouper_meilleur_et_exclusions` : fiches fictives A (⭐ debug), B (debug), C (debug, `ecarte`),
    D (debug, `a-completer`, mot) → groupe debug : `meilleur.id == "a"`, `[f.id for f in autres] == ["b"]`, `nb == 2`.
  - `test_grouper_sans_meilleur` : aucune ⭐ → `meilleur is None`, toutes dans `autres`.
  - `test_situation_inconnue_signalee` : une fiche `situations: [debgu]` reste dans `Catalog.fiches`,
    `situations_inconnues` renvoie `[("x", "debgu")]`, et `toolkit check` (via `cli.main(["check", "--root", …])`)
    renvoie 1 et affiche `situation inconnue « debgu »`.
- [ ] **Step 3: Lancer, vérifier l'échec** : `.venv/bin/pytest -q tests/test_fiche.py tests/test_situations.py` → FAIL.
- [ ] **Step 4: Implémenter** `fiche.py` (parse, validate, render : nouveaux champs écrits après `domaines`, seulement
  s'ils sont non vides), `situations.py`, et `_cmd_check` qui ajoute les situations inconnues aux erreurs.
- [ ] **Step 5: Lancer toute la suite** : `.venv/bin/pytest -q` → PASS.
- [ ] **Step 6: Commit** `feat: fiche v2 (situations, meilleur, comment, mot) et situations.yaml`.

### Task 2: Ranger les 35 fiches dans les situations

**Files:**
- Modify: `resources/*/fiche.md` (35 fiches)
- Create: `tests/test_resources_v2.py`

**Interfaces:**
- Consumes: champs de la Tâche 1, `charger_situations`, `grouper`.

Table de rangement (⭐ = meilleur choix). `fait` et `comment` viennent de `data-i18n.js` (texte FR) ; ne remplacer
`fait` que s'il est vide. Pour les fiches marquées « superpowers », `installer` vaut
`["/plugin marketplace add obra/superpowers-marketplace", "/plugin install superpowers@superpowers-marketplace"]`
s'il est vide. Les fiches absentes de `data-i18n.js` reçoivent un `comment` d'une ligne en français, écrit d'après
leur `quand`, au format « Dis : « … » ».

| Situation | Fiches |
|---|---|
| debug | ⭐ systematic-debugging, diagnosing-superpowers |
| feature | ⭐ brainstorming, writing-plans, test-driven-development, subagent-driven-development, executing-plans, dispatching-parallel-agents, using-git-worktrees |
| review | ⭐ requesting-code-review, receiving-code-review, verification-before-completion, finishing-a-development-branch, validate-microsoft-foundry-hosted-agent |
| mission | ⭐ mission-match, mission-apply, dossier-esn |
| insta | ⭐ ig-reel, ig-caption, ig-viral, ig-human, ig-audit, ig-carousel, ig-comment, ig-dm, ig-plan, ig-profile, ig-reply, ig-repurpose, ig-story |
| creer | ⭐ writing-skills, anthropic-skills, agent-skills-anthropic, using-superpowers |
| comprendre | ⭐ rea-reverse-engineer-anything |

Superpowers : toutes les fiches de debug, feature, review, plus writing-skills et using-superpowers.

- [ ] **Step 1: Test** `test_resources_v2.py::test_toutes_rangees` : sur le vrai repo, `Catalog.load(racine)` n'a
  aucune erreur, chaque fiche a ≥ 1 situation connue, et chaque groupe de `grouper()` a un `meilleur` dont l'id est
  celui de la table. `test_comment_partout` : chaque fiche a un `comment` non vide.
- [ ] **Step 2: Lancer** → FAIL.
- [ ] **Step 3: Éditer les fiches** (à la main ou avec un script jetable, non commité, qui passe par
  `load_fiche`/`render_fiche`).
- [ ] **Step 4: Lancer** `.venv/bin/pytest -q` et `.venv/bin/toolkit check` → PASS, « 35 fiches OK ».
- [ ] **Step 5: Commit** `data: range les 35 fiches dans les situations`.

### Task 3: Le site v2 en lecture (Ma boîte, situation, fiche, recherche, Apprendre)

**Files:**
- Create: `src/claude_toolkit/web/i18n.py`, `web/static/toolkit.css`, `web/static/toolkit.js`,
  `web/templates/{base,accueil,situation,fiche,chercher,apprendre}.html`
- Delete: `web/static/atelier.css`, `web/static/app.js`, `web/templates/{index,_cartes}.html`
- Modify: `src/claude_toolkit/web/app.py`, `web/static/manifest.webmanifest` (nom « Toolkit », couleurs B),
  `tests/test_web.py` (réécrit)

**Interfaces:**
- Consumes: `charger_situations`, `grouper`, `search`, `Catalog`.
- Produces:
  - `i18n.TEXTES: dict[str, dict[str, str]]` et `i18n.t(cle: str, lang: str) -> str` (clé inconnue → `KeyError`
    en test). Clés reprises de `window.UI` de la maquette (mêmes noms).
  - `create_app(root: Path, *, depot: Depot | None = None, data_dir: Path | None = None) -> FastAPI` (les deux
    paramètres sont utilisés aux Tâches 5–6 ; ici ils sont acceptés et stockés dans `app.state`).
  - Contexte commun à tous les gabarits : `lang`, `theme`, `t` (fonction `t(cle)` liée à la langue),
    `nb_a_completer`.
  - Le `catalogue()` à signature de fichiers de `app.py` est conservé et inclut `situations.yaml` dans la signature.

Routes : `GET /` (accueil), `GET /s/{sid}`, `GET /r/{id}`, `GET /r/{id}/fichiers/{nom:path}` (inchangée),
`GET /chercher?q=`, `GET /apprendre`, `GET /api/search` (inchangée).

Rendu, d'après la maquette B :
- Accueil : « Salut Jasser 👋 », « Tu veux faire quoi ? », champ de recherche (formulaire GET vers `/chercher`),
  bandeau jaune si `nb_a_completer > 0` (lien `/a-completer`, texte « n reel(s) à compléter »), grille des
  situations avec `nb` (« 1 outil » / « n outils »). Barre du bas : Ma boîte, **+** (`/ajouter`), Apprendre.
- Situation : ⭐ meilleur choix en carte mise en avant, puis « Aussi utile ». Chaque carte : nom, badge type,
  `fait[0]` sinon `quand`, « Comment » + `comment`, chaque ligne de `installer` avec un bouton Copier
  (`data-copier`). Toucher le nom ouvre `/r/{id}`.
- Fiche : contenu de l'ancienne page fiche, restylé ; lien « Modifier » vers `/r/{id}/modifier` (route en Tâche 6).
- Chercher : fiches trouvées (même carte compacte) et situations dont le titre contient un mot de la requête.
- Apprendre : les 4 cartes tutos de la maquette avec la mention « Bientôt ».
- `toolkit.js` : bascules FR|EN et ☀️/🌙 qui posent le cookie (`path=/`, 1 an, `SameSite=Lax`) puis rechargent ;
  bouton Copier (`navigator.clipboard.writeText`, texte « Copié ✓ » 1,5 s).

- [ ] **Step 1: Tests** (`tests/test_web.py`, fixtures de la Tâche 1)
  - `test_accueil_situations` : `GET /` → 200, contient « Tu veux faire quoi », les 7 titres FR, et `/s/debug`.
  - `test_accueil_en_sombre_clair` : cookies `tk-lang=en`, `tk-theme=light` → `<html lang="en" data-theme="light"`
    et « What do you want to do ».
  - `test_cookie_invalide_defaut` : `tk-lang=xx`, `tk-theme=rose` → `lang="fr"`, `data-theme="dark"`.
  - `test_situation_meilleur_puis_autres` : `GET /s/<sid>` d'une fixture → le nom du ⭐ apparaît avant « Aussi utile »,
    et la commande d'installation est dans un `data-copier`.
  - `test_situation_inconnue_404`.
  - `test_bandeau_a_completer` : une fixture `a-completer` → « 1 reel à compléter » ; sinon absent.
  - `test_chercher` : `GET /chercher?q=relire+PR` → `pr-reviewer` présent, `ig-reel-writer` absent.
  - `test_textes_bilingues` : chaque entrée de `i18n.TEXTES` a `fr` et `en` non vides.
  - Garder de l'ancien fichier : `test_fiche`, `test_fiche_inconnue_404`, `test_fichiers_traversal`,
    `test_xss_echappe` (adaptés aux nouveaux textes).
- [ ] **Step 2: Lancer** `.venv/bin/pytest -q tests/test_web.py` → FAIL.
- [ ] **Step 3: Implémenter** i18n, gabarits, CSS (variables `[data-theme=dark|light]` de `b2.css`), JS, routes.
- [ ] **Step 4: Lancer toute la suite** → PASS. Puis `toolkit serve`, capture d'écran headless à 1000×900 d'une page
  iframe 390 px (comme `choix-b.html`) pour `/` et `/s/feature` dans les deux thèmes, et comparer à la maquette.
- [ ] **Step 5: Commit** `feat(web): site v2 en style B (situations, FR/EN, clair/sombre)`.

### Task 4: Extraction et pré-remplissage

**Files:**
- Import: `git checkout feat/capture-tri -- src/claude_toolkit/extraction tests/test_extraction_liens.py tests/fixtures/capture`
- Delete: `src/claude_toolkit/extraction/transcription.py`, la fonction `miniature` de `extraction/fichiers.py`
- Modify: `extraction/video_en_ligne.py` (`_instagram` : métadonnées seulement, plus de téléchargement),
  `tests/test_extraction_liens.py` (supprimer `test_instagram_video*`, `test_instagram_telechargement_echoue_garde_legende` ;
  ajouter `test_instagram_ne_telecharge_pas` : le faux `ytdlp` n'est appelé qu'une fois, avec `skip_download=True`),
  `pyproject.toml` (dépendances de la branche, sans l'extra `video`)
- Create: `src/claude_toolkit/prefill.py`, `tests/test_prefill.py`

**Interfaces:**
- Consumes: `extraire_lien(url, *, client=None, ytdlp=None) -> Extrait`, `extraire_pdf(chemin) -> Extrait`,
  `classer_lien`, `urls_dans`, `ExtractionError`.
- Produces:
  - `@dataclass Brouillon(nom: str = "", type: str = "outil", quand: str = "", fait: list[str], installer: list[str],
    source_type: str | None = None, url: str = "", createur: str = "", mot: str = "", message: str = "")`.
  - `brouillon_depuis(url: str, extrait: Extrait | None, erreur: str = "") -> Brouillon`.
  - `brouillon_pdf(nom_fichier: str, extrait: Extrait | None, erreur: str = "") -> Brouillon`.
  - `brouillon_texte(texte: str) -> Brouillon` (texte sans lien).
  - `trouver_mot(texte: str) -> str`.

Règles :
- **github** : `nom` = nom du repo ; `createur` = owner ; `quand` = `meta["description"][:200]` ; `type` =
  `plugin` si `meta["fichiers"]` contient `.claude-plugin/marketplace.json` ou `.claude-plugin/plugin.json`, sinon
  `skill` si un `SKILL.md`, sinon `mcp` si le nom contient `mcp`, sinon `outil` ; `installer` =
  `["/plugin marketplace add owner/repo"]` si `marketplace.json` est présent.
- **youtube** : `type tuto`, `createur` = `meta["chaine"]`, source `youtube`.
- **instagram** : source `reel`, `createur` = `meta["auteur"]`, `nom` = première ligne non vide du texte (80 car.),
  `mot = trouver_mot(texte)`.
- **web** : `type article`, source `article` ; **pdf** : `type tuto`, source `pdf`.
- `extrait is None` : `nom` vide, `message = erreur`, source déduite de `classer_lien` (`instagram` → `reel`).
- `trouver_mot` : mot en majuscules (lettres/chiffres, 3 à 20) qui suit « comment », « commente », « commentez »
  ou « comment “ » / « « », sans tenir compte de la casse de ces verbes ; sinon `""`.

- [ ] **Step 1: Tests** (`tests/test_prefill.py`)
  - `test_github_plugin` : `meta={"description": "Skills X", "fichiers": [".claude-plugin/marketplace.json"]}`,
    titre `obra/superpowers` → `nom == "superpowers"`, `type == "plugin"`,
    `installer == ["/plugin marketplace add obra/superpowers"]`, `createur == "obra"`.
  - `test_github_skill` : fichiers `["skills/x/SKILL.md"]` → `type == "skill"`, `installer == []`.
  - `test_reel_mot` : texte « Commente MIGRATE pour recevoir le lien » → `mot == "MIGRATE"`, `source_type == "reel"`.
  - `test_trouver_mot_variantes` : `comment “SKILL”` → `SKILL` ; `commentez « AGENT »` → `AGENT` ; « super
    commentaire » → `""`.
  - `test_echec_reste_utilisable` : `brouillon_depuis("https://www.instagram.com/reel/abc/", None, "bloqué")` →
    `nom == ""`, `source_type == "reel"`, `url` conservée, `message == "bloqué"`.
  - `test_quand_tronque` : description de 500 car. → `len(quand) == 200`.
- [ ] **Step 2: Lancer** → FAIL (prefill) ; les tests d'extraction importés doivent passer après la modification
  d'Instagram.
- [ ] **Step 3: Implémenter** `prefill.py` et la modification de `_instagram`.
- [ ] **Step 4: Lancer toute la suite** → PASS.
- [ ] **Step 5: Commit** `feat: extraction de liens (reprise) et pré-remplissage des fiches`.

### Task 5: Synchronisation git

**Files:**
- Create: `src/claude_toolkit/depot.py`, `tests/test_depot.py`

**Interfaces:**
- Produces:
  - `class Depot(root: Path, actif: bool, intervalle_pull: int = 300)`.
  - `Depot.depuis_env(root: Path) -> Depot` : actif si `TOOLKIT_GIT=1`.
  - `Depot.rafraichir() -> None` : `git pull --rebase --autostash` si actif et si le dernier pull date de plus de
    `intervalle_pull` secondes ; erreurs journalisées, jamais levées.
  - `Depot.enregistrer(chemins: list[Path], message: str) -> str | None` : si inactif → `None`. Sinon, sous un
    verrou : `git pull --rebase --autostash` (échec toléré), `git add -- <chemins>`, `git commit -m <message>` avec le
    trailer Copilot, `git push`. Renvoie `None` si poussé, sinon le message
    `"Rangé, mais pas encore envoyé sur GitHub. Ce sera fait au prochain rangement."`.
  - Toutes les commandes : `subprocess.run([...], cwd=root, timeout=30, capture_output=True)`.

- [ ] **Step 1: Tests** (`tests/test_depot.py`, avec un dépôt nu `tmp/remote.git` et un clone `tmp/clone`)
  - `test_inactif_ne_fait_rien` : `Depot(clone, actif=False).enregistrer(...)` → `None`, aucun commit.
  - `test_enregistrer_commit_et_push` : écrire `resources/x/fiche.md`, `enregistrer` → `None` ; `git log` du dépôt nu
    contient le message.
  - `test_depot_push_echoue_puis_rattrape` : remote renommé en chemin absent → message « pas encore envoyé » et
    commit local présent ; remote rétabli, second `enregistrer` → `None` et les **deux** commits sont dans le dépôt nu.
  - `test_rafraichir_respecte_intervalle` : un commit poussé depuis un autre clone n'est pas visible après un second
    `rafraichir()` immédiat avec `intervalle_pull=300`, mais l'est avec `intervalle_pull=0`.
- [ ] **Step 2: Lancer** → FAIL.
- [ ] **Step 3: Implémenter** `depot.py` ; dans `app.py`, appeler `depot.rafraichir()` au début de `catalogue()` quand un dépôt est fourni.
- [ ] **Step 4: Lancer toute la suite** → PASS.
- [ ] **Step 5: Commit** `feat: synchronisation git des fiches (pull, commit, push)`.

### Task 6: Capture et rangement

**Files:**
- Create: `src/claude_toolkit/rangement.py`, `web/templates/{ajouter,ranger,a_completer,raccourci}.html`,
  `tests/test_rangement.py`, `tests/test_web_capture.py`
- Modify: `src/claude_toolkit/web/app.py`, `web/i18n.py`, `pyproject.toml` (si `python-multipart` manque)

**Interfaces:**
- Consumes: `Brouillon`, `brouillon_depuis`, `brouillon_pdf`, `brouillon_texte`, `extraire_lien`, `extraire_pdf`,
  `urls_dans`, `Depot.enregistrer`, `charger_situations`, `slug`, `render_fiche`.
- Produces:
  - `@dataclass Formulaire(nom, type, quand, comment, installer: list[str], situations: list[str], meilleur: bool,
    lien_par_dm: bool, mot, source_type, url, createur, pdf_temp: str = "", id_existant: str = "")`.
  - `ranger(root: Path, data_dir: Path, f: Formulaire, aujourd_hui: date) -> tuple[str, list[Path]]` : renvoie l'id
    et les fichiers modifiés ; lève `FicheError` avec les erreurs de `validate_fiche` jointes par « ; ».
  - `id_libre(root: Path, nom: str) -> str` : `slug(nom)`, puis `-2`, `-3`… si le dossier existe.
  - Le module `app.py` ajoute les routes ci-dessous et la vérification d'origine.

Comportement de `ranger` :
- Création : `id_libre`. Modification (`id_existant`) : même id, `ajoute_le` conservé, `maj_le = aujourd_hui`.
- `quand` vide → titre FR de la première situation choisie.
- `statut = "a-completer"` si `lien_par_dm`, sinon `"a-tester"` pour une création, et pour une modification de
  fiche `a-completer` ; sinon on garde le statut existant. `mot` vidé quand le statut n'est plus `a-completer`.
- Source : `Source(type=source_type, url=url, createur=createur or None)` si `url` ; en modification, ajoutée aux
  sources existantes si l'URL normalisée (`normaliser_url`) est nouvelle.
- `meilleur` coché → `meilleur = [situations[0]]` sur cette fiche et suppression de cet id de `meilleur` sur toute
  autre fiche (réécrites, ajoutées aux chemins modifiés).
- `pdf_temp` : déplacé de `data_dir/tmp/` vers `resources/<id>/<slug(nom)>.pdf`, ajouté à `fichiers`.

Routes :
- `GET /ajouter` : sans paramètre → formulaire (zone de texte, dépôt PDF `accept="application/pdf"`, lien vers
  `/raccourci`). Avec `?url=` ou `?texte=` → extraction (`texte` : premier lien trouvé par `urls_dans`, sinon
  `brouillon_texte`) puis rendu de `ranger.html`.
- `POST /ajouter` (multipart : `texte`, `pdf`) : même chose ; PDF > 20 Mo → 413 avec la page d'erreur ; PDF écrit
  dans `data_dir/tmp/<uuid>.pdf` ; fichiers de `tmp/` de plus d'un jour supprimés à chaque appel.
- `ranger.html` : aperçu (nom, `quand`, créateur, message éventuel), pastilles de situations (cases à cocher
  stylées, une ligne de grosses pastilles), section repliée `<details>` « Plus de détails » (nom, type, comment,
  installer une ligne par commande, ⭐), case « Le lien arrive par DM » + champ mot (pré-coché si `brouillon.mot`).
  Les champs du brouillon voyagent en champs cachés.
- `POST /ranger` : `ranger()`, puis `depot.enregistrer(chemins, f"toolkit: range {id}")`, puis 303 vers
  `/s/<première situation>?range=<id>` ; la page situation affiche « Rangé ✓ » et le message du dépôt s'il y en a un.
  Erreur de validation → 422 avec `ranger.html` re-rempli et les erreurs. Aucune situation → erreur
  « Choisis au moins une situation ».
- `GET /r/{id}/modifier` : `ranger.html` pré-rempli depuis la fiche (`id_existant`).
- `GET /a-completer` : fiches `a-completer`, chacune avec son mot, son créateur, et un champ « Colle le lien »
  (formulaire GET vers `/r/{id}/completer`).
- `GET /r/{id}/completer?url=` : extraction, puis `ranger.html` en modification avec le brouillon fusionné (les
  champs vides de la fiche prennent les valeurs du brouillon ; `lien_par_dm` décoché).
- `GET /raccourci` : recette du raccourci iOS en 5 étapes : Raccourcis → + → « Recevoir URL et texte depuis
  Partager » → « Encoder l'URL » → « Ouvrir l'URL `https://toolkit.jasser.fr/ajouter?texte=<entrée encodée>` »,
  nommer « → Toolkit », activer « Afficher dans la feuille de partage ».
- Tout `POST` dont l'en-tête `Origin` existe et dont l'hôte diffère de `Host` → 403.

- [ ] **Step 1: Tests de `rangement`** (`tests/test_rangement.py`)
  - `test_ranger_creation` : nom « Mon Skill », situations `[debug]` → id `mon-skill`, fiche valide, `statut a-tester`,
    `ajoute_le` = date donnée.
  - `test_ranger_id_unique` : deux fois « Mon Skill » → `mon-skill` puis `mon-skill-2`, le premier inchangé.
  - `test_meilleur_exclusif` : fiche A ⭐ debug existante, ranger B ⭐ debug → A n'a plus `debug` dans `meilleur`, et
    A fait partie des chemins renvoyés.
  - `test_lien_par_dm` : `lien_par_dm=True`, mot `MIGRATE` → `statut a-completer`, `mot == "MIGRATE"`.
  - `test_completer` : modifier une fiche `a-completer` avec une URL GitHub → `statut a-tester`, `mot` vide, deux
    sources, `ajoute_le` conservé.
  - `test_quand_par_defaut` : `quand` vide, situations `[review]` → `quand == "Relire du code"`.
  - `test_pdf_deplace` : `pdf_temp` présent → `resources/<id>/<slug>.pdf` existe, `fichiers` le contient, le temp
    a disparu.
- [ ] **Step 2: Tests web** (`tests/test_web_capture.py`, `extraire_lien` remplacé par monkeypatch)
  - `test_ajouter_url_affiche_rangement` : `GET /ajouter?url=https://github.com/o/r` (extrait factice) → 200,
    contient « Choisis la situation » et `value="r"`.
  - `test_ajouter_texte_avec_lien` : `?texte=Regarde%20ce%20reel%20https://www.instagram.com/reel/abc/%20wow` →
    l'URL passée à l'extraction est `https://www.instagram.com/reel/abc/`.
  - `test_ajouter_extraction_echoue_reste_rangeable` : `extraire_lien` lève `ExtractionError("Instagram a refusé")` →
    200, le message est affiché, le champ nom est vide, la source `reel` est en champ caché.
  - `test_ranger_puis_redirection` : `POST /ranger` valide → 303 vers `/s/debug?range=<id>`, la fiche existe, et la
    page suivie contient « Rangé ✓ ».
  - `test_ranger_sans_situation_422`.
  - `test_pdf_trop_gros_413` : 21 Mo → 413.
  - `test_origin_etrangere_403` : `Origin: https://evil.example` → 403.
  - `test_a_completer_liste` : une fiche `a-completer` avec mot `MIGRATE` → `/a-completer` contient `MIGRATE`.
  - `test_raccourci` : `/raccourci` contient `/ajouter?texte=`.
  - `test_depot_appele` : un `Depot` factice reçoit les chemins et le message `toolkit: range <id>`.
- [ ] **Step 3: Lancer** → FAIL.
- [ ] **Step 4: Implémenter** `rangement.py`, gabarits, routes.
- [ ] **Step 5: Lancer toute la suite** → PASS. Vérifier à la main avec `toolkit serve` : coller un lien GitHub réel,
  ranger, retrouver la fiche dans la situation ; capture d'écran mobile de `/ranger`.
- [ ] **Step 6: Commit** `feat: capture et rangement en un écran`.

### Task 7: Hébergement et documentation

**Files:**
- Create: `Dockerfile`, `.dockerignore`, `deploy/docker-compose.yml`, `deploy/README.md`,
  `.github/workflows/image.yml`, `scripts/vps-update.sh`
- Modify: `src/claude_toolkit/cli.py` (`serve` : options `--host`, `--port`, lit `TOOLKIT_GIT` et `TOOLKIT_DATA`),
  `README.md`, `AGENTS.md`, `skills/toolkit/SKILL.md` (retirer « trier », décrire l'ajout depuis le téléphone),
  `tests/test_cli.py`

**Interfaces:**
- Consumes: `create_app(root, depot=Depot.depuis_env(root), data_dir=Path(os.environ.get("TOOLKIT_DATA", root / "data")))`.

Décisions :
- Image `python:3.12-slim` + `git` + `openssh-client`, utilisateur 1000, `pip install .` (sans extra), commande
  `toolkit serve --root /data/repo --host 0.0.0.0 --port 8000`. Image `ghcr.io/jasserrahali/claude-toolkit`, tags
  `sha-<7>` et `latest` sur `main`, plateforme `linux/amd64`, après `pytest`.
- VPS : `/srv/toolkit/` avec `docker-compose.yml`, `.env` (`TAG`), `repo/` (clone SSH du repo avec une clé de
  déploiement en écriture `/srv/toolkit/ssh/id_ed25519`), `data/`. Le service `toolkit` monte `./repo:/data/repo`,
  `./data:/data/state`, `./ssh:/home/app/.ssh:ro` (clé + `known_hosts` de github.com) ; env `TOOLKIT_GIT=1`, `TOOLKIT_DATA=/data/state`, `TZ=Europe/Paris`,
  `GIT_AUTHOR_NAME/EMAIL` et `GIT_COMMITTER_*` = `Toolkit <rahali.jasser@gmail.com>`. Pas de `ports:`. Il rejoint le
  réseau externe `radar_default` pour que le `cloudflared` de `/srv/radar` l'atteigne sous le nom `toolkit:8000`.
  Limite mémoire 256 Mo.
- `deploy/README.md` : pas à pas, au même format que celui de mission-radar (étapes utilisateur : clé de
  déploiement GitHub en écriture, clone, *Public hostname* `toolkit.jasser.fr` → `HTTP toolkit:8000`, application
  Access, `docker login ghcr.io`, raccourci iOS via `/raccourci`), plus le tableau « Au quotidien ».

- [ ] **Step 1: Test** `test_cli.py::test_serve_options` : `main(["serve", "--root", r, "--host", "0.0.0.0", "--port",
  "8123"])` avec `uvicorn.run` remplacé → appelé avec `host="0.0.0.0"`, `port=8123`, et `app.state.depot.actif` vaut
  `True` quand `TOOLKIT_GIT=1`.
- [ ] **Step 2: Lancer** → FAIL ; **Step 3: Implémenter** ; **Step 4: Lancer toute la suite** → PASS.
- [ ] **Step 5: Construire l'image en local** : `docker build --platform linux/amd64 -t toolkit:test .` → succès ;
  `docker run --rm -v $PWD:/data/repo -p 8123:8000 toolkit:test` puis `curl -s localhost:8123/ | grep "Tu veux faire quoi"`.
  (Le `-p` sert seulement à ce test local.)
- [ ] **Step 6: Vérifier** `docker compose -f deploy/docker-compose.yml config` → valide.
- [ ] **Step 7: Commit** `chore: image Docker, CI GHCR et guide de déploiement sur toolkit.jasser.fr`.

---

## Après le plan (avec l'utilisateur)

1. Revue finale de la branche, puis merge de `feat/v2` dans `main` et push (avec son accord).
2. Il suit `deploy/README.md` : clé de déploiement, Cloudflare, `/srv/toolkit`.
3. Il installe le raccourci « → Toolkit » et range trois éléments réels (un repo GitHub, un reel, un PDF).
4. La branche `feat/capture-tri` est gardée en archive puis supprimée quand il le décide.
5. Plan suivant : l'onglet Apprendre (tutos et générateur).
