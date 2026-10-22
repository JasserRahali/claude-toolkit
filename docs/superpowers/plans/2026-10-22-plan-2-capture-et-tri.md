# Claude Toolkit : plan 2/5 « Capture et tri » (inbox, extraction, bot Telegram, À trier, Ajouter, /toolkit trier)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** capturer une ressource en moins de 10 s (bot Telegram ou onglet « ➕ Ajouter »), la laisser s'enrichir toute
seule (texte extrait, transcription), puis la transformer en fiche sur le Mac avec `/toolkit trier`.

**Architecture :** une inbox SQLite + fichiers (`<data>/inbox.db`, `<data>/items/<item>/`) partagée par trois
processus : le site (`toolkit serve`, déjà là), le bot (`toolkit bot`, long polling, aucun port ouvert) et le worker
(`toolkit worker`, une extraction à la fois). Aucune IA côté serveur : le tri passe par le Mac, qui copie l'inbox dans
un dossier de travail (`toolkit inbox pull`), puis Claude écrit les fiches avec `toolkit fiche write` (validée) et
marque les éléments triés (`toolkit inbox done`). Dans ce plan, tout tourne sur le Mac. Le plan 3 déplace le site,
le bot et le worker sur le VPS et fait passer `pull` et `done` par SSH (`jr-app`).

**Tech Stack :** plan 1 + `httpx` (runtime), `python-multipart`, `pypdf`, `trafilatura`, `yt-dlp`. Extra optionnel
`video` = `faster-whisper`, `pillow` (PyAV, installé avec faster-whisper, sert aussi pour la miniature : pas de ffmpeg
système). `sqlite3` de la bibliothèque standard.

**Spec :** `docs/superpowers/specs/2026-10-22-claude-toolkit-design.md` (sections Capture, Tri, L'inbox, Interface)

## Décisions de ce plan (choix du builder, la spec les laisse ouverts)

- Dossier de données : `--data`, sinon `TOOLKIT_DATA`, sinon `<racine>/data/` (ajouté au `.gitignore`).
- Un **item** regroupe des **éléments** (lien, texte, pdf, video, image). Sur Telegram, un message arrivé moins de
  **120 s** après le précédent dans le même chat rejoint l'item en cours, s'il n'est pas trié. Répondre au
  « 📥 Reçu » du bot ajoute aussi à cet item. C'est ainsi qu'on ajoute un lien plus tard.
- Statut d'un item, calculé à partir de ses éléments :
  - `en-cours` : au moins un élément n'est pas encore extrait.
  - `attente-lien` : il y a une vidéo et aucun lien.
  - `erreur` : toutes les extractions ont échoué.
  - `pret` : tous les autres cas.
  - `trie` : posé par `done`.
- Transcription : `faster-whisper`, modèle `TOOLKIT_WHISPER_MODEL` (défaut `small`, multilingue), `int8`, CPU,
  `os.nice(10)`, une à la fois. `TOOLKIT_WHISPER=off`, ou faster-whisper absent, laisse la vidéo avec
  `a_transcrire = true`. `toolkit inbox pull` transcrit alors sur le Mac. La vidéo est supprimée après la
  transcription. La miniature (`miniature.jpg`) est gardée.
- Limites :
  - Téléchargement Telegram ≤ 20 Mo (limite de l'API bot). Au-delà, le bot répond « 📦 Trop gros pour Telegram (> 20 Mo) : envoie le lien ou passe par le site. »
  - Upload sur le site ≤ 100 Mo, écrit en flux sur le disque.
  - PDF copié dans une fiche seulement s'il fait ≤ 20 Mo.
- Les écritures du site (POST) n'acceptent que les requêtes de même origine : `Sec-Fetch-Site` ∈ {`same-origin`, `none`} ou absent, sinon 403.
- Rappel hebdomadaire : le dimanche à 18 h (Europe/Paris), si l'inbox n'est pas vide. Un seul envoi par semaine, mémorisé dans la table `meta`.
- Doublons : un item est « doublon possible » d'une fiche si une URL de l'item correspond, après normalisation, à une `source.url` de la fiche (ou au même dépôt `github.com/<owner>/<repo>`), ou si un nom extrait correspond à un id.

## Global Constraints

- Toutes les contraintes du plan 1 restent valables : fiches, enums, style Atelier, mobile d'abord, pas de HTML interprété, compte gh perso, trailer de commit.
- Aucun appel d'IA côté serveur : pas de clé API, pas d'appel vers Anthropic ou OpenAI. Whisper tourne en local.
- Secrets uniquement par variables d'environnement : `TOOLKIT_TELEGRAM_TOKEN` et `TOOLKIT_TELEGRAM_CHAT_ID`. Jamais dans git, jamais dans un log.
- Le bot ignore en silence tout chat autre que `TOOLKIT_TELEGRAM_CHAT_ID`. Seule exception : quand la variable n'est pas définie, `/start` répond « Ton chat_id est <id>. Mets-le dans TOOLKIT_TELEGRAM_CHAT_ID. ».
- Statuts d'item ∈ `en-cours, pret, attente-lien, erreur, trie`. Éléments `kind` ∈ `lien, texte, pdf, video, image`.
- Textes fixes du bot :
  - « 📥 Reçu »
  - « ✅ Prêt à trier »
  - « ⏳ Reçu, en attente du lien : réponds à ce message avec le lien. »
  - « ⚠️ Extraction incomplète, gardé dans À trier. »
  - « 📥 Tu as <n> élément(s) à trier. Lance /toolkit trier sur le Mac. »
- Textes fixes du site :
  - onglets « 📥 À trier (<n>) » et « ➕ Ajouter » ;
  - champ « Colle un lien, du texte… » ;
  - bouton « 📥 Envoyer » ;
  - rappel « Le tri se fait sur le Mac avec /toolkit trier. » ;
  - état vide « Rien à trier. 🎉 ».
- Le compteur « 📥 À trier (n) » est dans l'en-tête de toutes les pages. n = items non triés.
- Le worker et Whisper ne prennent jamais plus d'une tâche à la fois.
- Aucune vidéo n'entre dans git. Aucun PDF > 20 Mo non plus.
- Tests hors ligne : réseau simulé (`httpx.MockTransport`), yt-dlp et Whisper injectés ou simulés. Aucun test n'appelle Telegram ou Internet.

## Review Focus

1. **Lien qui ne répond pas** (404, timeout, GitHub limité à 60 req/h, Instagram qui bloque) : l'élément passe en `erreur` avec un message lisible, et l'item reste visible et triable avec ce qui a été récupéré. → test Task 2.
2. **Envoi en rafale** (rattrapage de la collection : 30 liens d'affilée, plus de 120 s entre certains) : un item par lien quand chaque message est un lien, jamais d'item perdu, le worker les traite un par un. → test Task 5 (`test_rafale_liens`).
3. **Fichier hostile ou énorme sur le site** (nom `../../x.pdf`, 150 Mo, type déclaré faux) : nom assaini, refus propre au-delà de 100 Mo, fichier jamais écrit hors de `items/<item>/`. → test Task 4.
4. **Message d'un inconnu au bot** : aucune réponse, rien en base. → test Task 5.
5. **Tri interrompu** (Claude s'arrête au milieu d'un lot) : les items non marqués `done` restent à trier, et relancer `pull` ne crée pas de doublons dans le dossier de travail. `fiche write` ne réécrit jamais une fiche existante sans `--maj`. → test Task 6.

---

### Task 1 : inbox (stockage)

**Files :**
- Create : `src/claude_toolkit/inbox.py`, `tests/test_inbox.py`
- Modify : `.gitignore` (ajouter `data/`), `src/claude_toolkit/cli.py` (fonction `trouver_data(arg, racine) -> Path`)

**Interfaces :**
- Produces :
  - `@dataclass Element(id: int, item_id: str, ordre: int, kind: str, valeur: str, titre: str = "", texte: str = "", meta: dict = {}, etat: str = "a-faire", erreur: str = "", a_transcrire: bool = False)`. `valeur` contient l'URL, le texte ou le nom de fichier relatif au dossier de l'item. `etat` ∈ `a-faire, ok, erreur`.
  - `@dataclass Item(id: str, cree_le: datetime, maj_le: datetime, canal: str, statut: str, elements: list[Element], chat_id: int | None, message_id: int | None, fiche_id: str | None, trie_le: datetime | None)`. `id` = `AAAAMMJJ-HHMMSS-xxxx` (4 caractères hexadécimaux aléatoires). `canal` ∈ `telegram, site`.
  - `class Inbox` :
    - `Inbox(data: Path)` : crée `inbox.db` (schéma : tables `items`, `elements`, `meta`, mode WAL) et `items/`.
    - `creer(canal, chat_id=None, message_id=None) -> Item`
    - `ajouter_lien(item_id, url)`, `ajouter_texte(item_id, texte)`, `ajouter_fichier(item_id, kind, nom, flux: BinaryIO, max_octets: int) -> Element`. Le nom est assaini (`slug` du nom de base, extension en minuscules gardée). En cas de conflit : `-2`, `-3`… Si le flux dépasse `max_octets`, le fichier partiel est supprimé et `TropGros` est levée.
    - `get(item_id) -> Item | None` ; `lister(statuts: set[str] | None = None) -> list[Item]`, du plus récent au plus ancien ; `compter_a_trier() -> int`
    - `prochain_element() -> Element | None` : le plus ancien élément `a-faire`.
    - `maj_element(element_id, *, titre=None, texte=None, meta=None, etat=None, erreur=None, a_transcrire=None, valeur=None)`. Recalcule ensuite le statut de l'item.
    - `dernier_item_ouvert(chat_id, depuis: timedelta) -> Item | None` ; `item_par_message(chat_id, message_id) -> Item | None` (le message du « Reçu » est enregistré par `lier_message(item_id, message_id)`)
    - `marquer_trie(item_id, fiche_id: str | None)` ; `supprimer(item_id)` (lignes et dossier) ; `purger(avant: datetime) -> int` (items `trie` dont `trie_le` < avant)
    - `dossier(item_id) -> Path` ; `meta_get(cle) -> str | None` ; `meta_set(cle, valeur)`
  - `class TropGros(Exception)`
  - `statut_item(elements: list[Element]) -> str` : la règle « Statut d'un item » des Décisions.

- [ ] **Step 1 : tests qui échouent** (`tests/test_inbox.py`, fixture `inbox` sur `tmp_path`) :
  - `test_creer_et_relire` : un item avec un lien et un texte, `get` les rend dans l'ordre, statut `en-cours`.
  - `test_statut_item` (paramétré) :
    - tout `ok` → `pret` ;
    - un `a-faire` → `en-cours` ;
    - une vidéo `ok` sans lien → `attente-lien` ;
    - tout `erreur` → `erreur` ;
    - un `ok` et un `erreur` → `pret`.
  - `test_fichier_nom_assaini` : `../../Mon Fichier.PDF` → `mon-fichier.pdf`, écrit dans `dossier(item)`. Un second envoi du même nom donne `mon-fichier-2.pdf`.
  - `test_fichier_trop_gros` : un flux de 2 000 octets avec `max_octets=1000` lève `TropGros` et ne laisse aucun fichier.
  - `test_prochain_element_fifo`.
  - `test_dernier_item_ouvert` : un item créé il y a 60 s est rendu pour `depuis=120 s`. Il ne l'est plus une fois trié, ni pour un autre chat.
  - `test_compter_a_trier` : il ignore les `trie`.
  - `test_purger` : un item trié il y a 31 jours est supprimé avec son dossier. Un item trié il y a 2 jours est gardé.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_inbox.py -q`.
- [ ] **Step 3 : implémenter `inbox.py`.** Utiliser une connexion `sqlite3` par appel (`check_same_thread=False` inutile), car trois processus partagent la base. `meta` et les `dict` sont stockés en JSON. Ajouter aussi `trouver_data` dans `cli.py`, avec le même message d'erreur que la racine si `--data` n'existe pas (le dossier par défaut est créé s'il manque).
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`.
- [ ] **Step 5 : commit** `feat: inbox SQLite (items, éléments, fichiers)`.

### Task 2 : extraction des liens (GitHub, web, YouTube, Instagram)

**Files :**
- Create : `src/claude_toolkit/extraction/__init__.py`, `extraction/liens.py`, `extraction/github.py`, `extraction/web.py`, `extraction/video_en_ligne.py`, `tests/test_extraction_liens.py`, `tests/fixtures/capture/article.html`
- Modify : `pyproject.toml` (ajouter `httpx`, `trafilatura`, `yt-dlp`, `pypdf`, `python-multipart` aux dépendances ; extra `video = ["faster-whisper", "pillow"]`)

**Interfaces :**
- Produces :
  - `@dataclass Extrait(titre: str = "", texte: str = "", meta: dict = {}, fichiers: list[tuple[str, bytes]] = [])`. `fichiers` contient les fichiers à poser dans le dossier de l'item (ex. vidéo téléchargée).
  - `class ExtractionError(Exception)` : message en français, lisible.
  - `classer_lien(url: str) -> str` ∈ `github, youtube, instagram, web`. Les hôtes `github.com` et `gist.github.com`, `youtube.com` et `youtu.be` (y compris `/shorts/`), `instagram.com` (`/reel/`, `/p/`).
  - `urls_dans(texte: str) -> list[str]` : URLs http(s) dans un texte, dans l'ordre, sans doublon, ponctuation finale retirée.
  - `normaliser_url(url: str) -> str` : minuscules sur l'hôte, sans `www.`, sans paramètres de suivi (`utm_*`, `igsh`, `si`, `feature`), sans `/` final. Pour GitHub, réduit à `github.com/<owner>/<repo>`.
  - `extraire_lien(url: str, *, client: httpx.Client, ytdlp=None) -> Extrait` : choisit le bon extracteur.
  - `github.extraire(url, client) -> Extrait` : API REST `api.github.com`, avec l'en-tête `Authorization` si `GITHUB_TOKEN` est défini. Contenu :
    - le titre `owner/repo`, la description, les étoiles et la licence dans `meta` ;
    - le README, puis chaque `SKILL.md`, `plugin.json`, `.claude-plugin/plugin.json` et `agents/*.md` trouvés dans l'arbre (au plus 10, au plus 20 000 caractères au total) dans `texte`, chacun précédé de `## <chemin>` ;
    - la liste des fichiers (au plus 200) dans `meta["fichiers"]`.

    Pour une URL `/tree/<ref>/<chemin>` ou `/blob/…`, on se limite à ce chemin. Un gist rend ses fichiers.
  - `web.extraire(url, client) -> Extrait` : télécharge la page (au plus 5 Mo, timeout 20 s, User-Agent `Mozilla/5.0 (Toolkit)`), puis `trafilatura.extract` donne le texte et `<title>` le titre. Un PDF servi par le lien (`content-type`) est rendu dans `fichiers` sous le nom `page.pdf`.
  - `video_en_ligne.extraire(url, ytdlp) -> Extrait` : `ytdlp` est une fonction `(url, options) -> dict` qui enveloppe `yt_dlp.YoutubeDL(...).extract_info`.
    - YouTube : titre, chaîne, description, chapitres, et les sous-titres fr ou en (manuels, sinon automatiques) en texte brut.
    - Instagram : légende et auteur. La vidéo est téléchargée (≤ 20 Mo) et rendue dans `fichiers` sous le nom `video.mp4`, pour passer ensuite par la Task 3.

    Toute exception de yt-dlp devient `ExtractionError("Instagram a refusé l'accès (normal, c'est souvent bloqué)")`, ou l'équivalent pour YouTube.

- [ ] **Step 1 : tests qui échouent** (réseau simulé avec `httpx.MockTransport`) :
  - `test_classer_lien` (paramétré, 8 URLs dont `https://youtu.be/x`, `https://www.instagram.com/reel/ABC/?igsh=1`, `https://github.com/o/r/tree/main/skills/x`).
  - `test_urls_dans` : « regarde https://github.com/o/r, et https://x.fr/a). » → 2 URLs sans `,` ni `)`.
  - `test_normaliser_url` : `https://www.GitHub.com/o/r/tree/main/x?utm_source=ig` → `github.com/o/r`.
  - `test_github_repo` : les réponses simulées (repo, readme, tree avec `skills/a/SKILL.md`) donnent un titre `o/r`, et le texte contient `## README.md` et `## skills/a/SKILL.md`.
  - `test_github_limite` : un 403 avec `x-ratelimit-remaining: 0` lève `ExtractionError` qui mentionne « GITHUB_TOKEN ».
  - `test_web_article` : `tests/fixtures/capture/article.html` donne un titre et un texte non vide, sans balises.
  - `test_web_404` : `ExtractionError` dont le message contient « 404 ».
  - `test_youtube` : un faux `ytdlp` qui rend `title`, `description`, `chapters` et `subtitles` donne un texte qui contient la description et les sous-titres.
  - `test_instagram_bloque` : un faux `ytdlp` qui lève une exception donne `ExtractionError`.
- [ ] **Step 2 : échec** : `.venv/bin/pip install -e '.[dev]' && .venv/bin/pytest tests/test_extraction_liens.py -q`.
- [ ] **Step 3 : implémenter les modules.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`.
- [ ] **Step 5 : commit** `feat: extraction des liens (GitHub, web, YouTube, Instagram)`.

### Task 3 : extraction des fichiers et worker

**Files :**
- Create : `src/claude_toolkit/extraction/fichiers.py`, `src/claude_toolkit/extraction/transcription.py`, `src/claude_toolkit/worker.py`, `tests/test_worker.py`, `tests/fixtures/capture/exemple.pdf` (une page, texte « Bonjour toolkit »)
- Modify : `src/claude_toolkit/cli.py` (sous-commande `worker`)

**Interfaces :**
- Consumes : `Inbox`, `Element`, `extraire_lien`, `urls_dans`, `Extrait`, `ExtractionError`.
- Produces :
  - `fichiers.extraire_pdf(chemin: Path) -> Extrait` : texte avec `pypdf` (au plus 200 pages), titre tiré des métadonnées, sinon du nom du fichier. Un PDF illisible lève `ExtractionError`.
  - `fichiers.miniature(video: Path, sortie: Path) -> bool` : image à 1 s avec PyAV et Pillow, JPEG de 480 px de large. Rend `False` si `av` est absent.
  - `transcription.transcrire(video: Path) -> str` : faster-whisper avec les réglages des Décisions et la langue détectée automatiquement. Rend le texte. Lève `TranscriptionIndisponible` si le paquet manque ou si `TOOLKIT_WHISPER=off`.
  - `traiter(inbox: Inbox, element: Element, *, client, ytdlp, transcrire=transcription.transcrire, notifier: Callable[[Item, str], None] | None = None) -> None` traite un élément :
    - `lien` : `extraire_lien`. Les `fichiers` rendus sont écrits dans le dossier de l'item et ajoutés comme éléments (`video` ou `pdf`, à faire).
    - `texte` : chaque URL trouvée devient un élément `lien` ajouté au même item, et le texte passe `ok`.
    - `pdf` : `extraire_pdf`.
    - `image` : `ok` tel quel.
    - `video` : `miniature`, puis `transcrire`. La transcription est écrite dans `transcription.txt` et dans `texte`, puis la vidéo est supprimée. En cas de `TranscriptionIndisponible` : `ok` avec `a_transcrire=True`, et la vidéo est gardée.

    Toute `ExtractionError` (ou autre exception) donne `etat=erreur` avec son message. Le worker ne plante jamais.

    Quand l'item quitte `en-cours`, `notifier(item, message)` est appelé avec le texte fixe qui correspond :
    - `pret` → « ✅ Prêt à trier »
    - `attente-lien` → « ⏳ Reçu, en attente du lien : réponds à ce message avec le lien. »
    - `erreur` → « ⚠️ Extraction incomplète, gardé dans À trier. »
  - `boucle(inbox, *, client, ytdlp, notifier, pause=5.0, une_fois=False)` : prend `prochain_element()`, le traite, et recommence.
    - Elle purge les items triés depuis plus de 30 jours une fois par jour (la date est gardée dans `meta`).
    - Elle appelle `os.nice(10)` au démarrage.
    - Avec `une_fois=True`, elle s'arrête quand il n'y a plus rien à faire (pour les tests et pour `toolkit worker --une-fois`).
  - `toolkit worker [--data D] [--une-fois]`. Le `notifier` réel vient de la Task 5 (`telegram.notifier_depuis_env()`). Jusque-là, et quand `TOOLKIT_TELEGRAM_TOKEN` est absent, aucune notification n'est envoyée.

- [ ] **Step 1 : tests qui échouent** :
  - `test_pdf` : la fixture donne un texte qui contient « Bonjour toolkit ».
  - `test_pdf_illisible` : des octets aléatoires nommés `.pdf` donnent un élément `erreur`, et l'item est `erreur`.
  - `test_texte_avec_lien` : le texte « le skill https://github.com/o/r » ajoute un élément `lien`. Après `boucle(une_fois=True)` avec le client simulé de la Task 2, l'item est `pret` et `notifier` a été appelé une fois avec « ✅ Prêt à trier ».
  - `test_video_sans_whisper` : une vidéo factice et un `transcrire` qui lève `TranscriptionIndisponible` donnent un élément `ok`, `a_transcrire=True`, la vidéo encore présente et l'item en `attente-lien`.
  - `test_video_transcrite` : un `transcrire` simulé qui rend « bonjour » donne `transcription.txt` = « bonjour », la vidéo supprimée et `texte` = « bonjour ».
  - `test_erreur_ne_bloque_pas` : sur 2 liens, le premier en 404 et le second OK, les deux sont traités et l'item est `pret`.
  - `test_transcription_reelle` (marqué `skipif` quand faster-whisper est absent ou que `TOOLKIT_TEST_WHISPER` n'est pas défini) : à lancer à la main.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_worker.py -q`.
- [ ] **Step 3 : implémenter.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`.
- [ ] **Step 5 : essai réel sur le Mac** :
  - `.venv/bin/pip install -e '.[dev,video]'`
  - créer un item avec un vrai lien GitHub (ex. `https://github.com/obra/superpowers`) et un vrai article, par un petit script ou par `python -c`, puis lancer `toolkit worker --une-fois` ;
  - relire le texte extrait ;
  - si une vidéo de reel est disponible, mesurer le temps de transcription en `small`.

  Noter les résultats dans le rapport.
- [ ] **Step 6 : commit** `feat: worker d'extraction (PDF, vidéo, transcription Whisper)`.

### Task 4 : site — onglets « À trier » et « Ajouter », compteur

**Files :**
- Create : `src/claude_toolkit/web/templates/a_trier.html`, `src/claude_toolkit/web/templates/ajouter.html`, `tests/test_web_inbox.py`
- Modify : `src/claude_toolkit/web/app.py` (`create_app(root: Path, data: Path | None = None)`), `templates/base.html` (onglets + compteur), `static/atelier.css`, `static/app.js`, `src/claude_toolkit/cli.py` (`serve` passe `--data`)

**Interfaces :**
- Consumes : `Inbox`, `TropGros`, `urls_dans`.
- Produces :
  - `create_app(root, data=None)`. Quand `data` vaut `None`, il prend `trouver_data(None, root)`. Les routes du plan 1 ne changent pas.
  - `GET /a-trier` : une carte par item non trié, du plus récent au plus ancien. Chaque carte montre :
    - la miniature, s'il y en a une ;
    - le titre (titre du premier élément extrait, sinon le début du texte, sinon le nom du fichier) ;
    - les 200 premiers caractères du texte extrait ;
    - un badge de statut (⏳ en cours, ✅ prêt, 🔗 en attente du lien, ⚠️ erreur, chaque erreur avec son message) ;
    - la date et le canal ;
    - un champ « Ajouter le lien » (POST) et un bouton « 🗑 Supprimer » (POST, confirmation JS).

    En haut : le rappel « Le tri se fait sur le Mac avec /toolkit trier. ». Quand la liste est vide : « Rien à trier. 🎉 ».
  - `GET /a-trier/{item}/fichiers/{nom}` : mêmes règles que `/r/{id}/fichiers` (le nom doit appartenir à un élément de l'item, le chemin résolu doit rester dans le dossier, et les en-têtes `nosniff`, `sandbox` et inline/attachment s'appliquent).
  - `POST /a-trier/{item}/lien` (champ `url`) → `ajouter_lien`, puis redirection 303 vers `/a-trier`. Une URL invalide renvoie 400.
  - `POST /a-trier/{item}/supprimer` → 303.
  - `GET /ajouter` : un grand `textarea` « Colle un lien, du texte… », un `input type=file multiple` (accept pdf, image, vidéo) et le bouton « 📥 Envoyer ». La page fonctionne sans JS.
  - `POST /ajouter` (multipart, `texte` + `fichiers`) crée un item `site`. Le texte est ajouté s'il n'est pas vide. Le `kind` d'un fichier dépend de son extension et de son type MIME (pdf, image/*, video/* ; tout le reste est refusé avec un message). Au-delà de 100 Mo : 413, avec la page « Ajouter » et le message « Fichier trop gros (> 100 Mo) ». Un envoi vide renvoie 400. Sinon, redirection 303 vers `/a-trier`.
  - Toutes les routes POST vérifient la règle de même origine des Décisions (sinon 403).
  - `base.html` : les onglets « 🧰 Ma boîte », « 📥 À trier (n) » et « ➕ Ajouter ». L'onglet actif est mis en évidence. Le compteur reste visible à 360 px.
  - Sur mobile, le partage d'iOS vers la PWA n'est pas requis. L'onglet Ajouter garde le focus sur le champ.

- [ ] **Step 1 : tests qui échouent** (`TestClient(create_app(resources_root, data=tmp_path/"data"))`) :
  - `test_compteur_partout` : avec 2 items non triés et 1 trié, `/`, `/r/pr-reviewer` et `/a-trier` contiennent « À trier (2) ».
  - `test_ajouter_lien_texte` : un POST de `texte="https://github.com/o/r super skill"` donne 303, un item `site` avec 1 élément texte, puis une carte sur `/a-trier`.
  - `test_ajouter_fichier_pdf` : le fichier est enregistré dans le dossier de l'item avec un nom assaini.
  - `test_ajouter_nom_hostile` : le fichier `../../x.pdf` est enregistré sous `x.pdf`, dans le dossier de l'item.
  - `test_ajouter_trop_gros` : avec la limite abaissée par `monkeypatch` à 1 000 octets, un envoi de 2 000 octets donne 413 et aucun fichier.
  - `test_ajouter_type_refuse` : un `.exe` donne 400.
  - `test_ajouter_vide` : 400.
  - `test_cross_site` : `Sec-Fetch-Site: cross-site` sur `POST /ajouter` donne 403.
  - `test_ajouter_lien_plus_tard` : un item vidéo en `attente-lien`, puis `POST /a-trier/{id}/lien` : il obtient un élément lien et le statut `en-cours`.
  - `test_supprimer`.
  - `test_a_trier_vide` : « Rien à trier. 🎉 ».
  - `test_xss_inbox` : un texte `<script>alert(1)</script>` est échappé sur `/a-trier`.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_web_inbox.py -q`.
- [ ] **Step 3 : implémenter.** Lire l'upload par blocs de 1 Mo dans `ajouter_fichier`, pour ne jamais garder 100 Mo en mémoire.
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`.
- [ ] **Step 5 : contrôle visuel** : lancer `toolkit serve` et `toolkit worker` en tâche de fond, ajouter un lien et un PDF depuis `/ajouter`, puis vérifier `/a-trier` en desktop et en mobile (iframe de 375 px, comme au plan 1). Faire des captures dans le dossier `files/` de la session (`t4p2-*.png`). Le style Atelier doit rester cohérent avec « Ma boîte ».
- [ ] **Step 6 : commit** `feat: onglets À trier et Ajouter`.

### Task 5 : bot Telegram

**Files :**
- Create : `src/claude_toolkit/telegram.py`, `src/claude_toolkit/bot.py`, `tests/test_bot.py`
- Modify : `src/claude_toolkit/cli.py` (sous-commande `bot` ; `worker` utilise `notifier_depuis_env()`)

**Interfaces :**
- Consumes : `Inbox`, `TropGros`.
- Produces :
  - `class Telegram(token: str, client: httpx.Client)`. Ses méthodes :
    - `get_updates(offset: int | None, timeout: int = 50) -> list[dict]`
    - `send(chat_id, texte, reply_to: int | None = None) -> int` (rend le `message_id`)
    - `telecharger(file_id, max_octets=20_000_000) -> tuple[str, Iterator[bytes]]` : passe par `getFile` et rend le nom et le flux. Lève `TropGros` si `file_size` dépasse la limite.

    Le token n'apparaît jamais dans les exceptions ni dans les logs : les URLs sont masquées en `bot***`.
  - `notifier_depuis_env() -> Callable[[Item, str], None] | None` : envoie le message en réponse au `message_id` de l'item, seulement pour les items du canal `telegram`.
  - `traiter_update(update: dict, inbox: Inbox, tg: Telegram, chat_autorise: int | None, maintenant: datetime) -> None` :
    - Un chat autre que `chat_autorise` est ignoré en silence. Quand `chat_autorise` vaut `None`, seul `/start` est traité, avec le texte fixe des Global Constraints.
    - `/attente` répond « 📥 Tu as <n> élément(s) à trier. Lance /toolkit trier sur le Mac. », ou « Rien à trier. 🎉 » quand n vaut 0.
    - Choix de l'item :
      - une réponse à un message lié à un item rejoint cet item ;
      - sinon, `dernier_item_ouvert(chat, 120 s)`. Exception : si le message ne contient qu'un lien et que l'item ouvert a déjà un lien, un nouvel item est créé (rafale de liens) ;
      - sinon, un nouvel item.
    - Contenu du message :
      - texte (et `caption`) → `ajouter_texte` ;
      - `photo` (la plus grande taille) → `image` ;
      - `video` ou `document` vidéo → `video` ;
      - `document` PDF → `pdf` ;
      - les autres documents sont refusés avec « Je garde les liens, PDF, images, vidéos et textes. ».
    - Accusé de réception : « 📥 Reçu », en réponse, seulement quand un item est créé. Son `message_id` est lié avec `lier_message`.
    - `TropGros` → « 📦 Trop gros pour Telegram (> 20 Mo) : envoie le lien ou passe par le site. »
  - `rappel_hebdo(inbox, tg, chat_id, maintenant: datetime) -> bool` : envoie le rappel si l'heure est passée (dimanche, 18 h, Europe/Paris, via `zoneinfo`), que n > 0 et qu'aucun rappel n'a été envoyé pour cette semaine ISO (`meta["rappel"]`). Rend `True` s'il a envoyé le rappel.
  - `boucle_bot(inbox, tg, chat_autorise)` : long polling, avec l'offset gardé dans `meta`. Elle appelle `rappel_hebdo` à chaque tour. En cas d'erreur réseau, elle attend 5 s puis 60 s au plus (backoff) sans planter.
  - `toolkit bot [--data D]` : lit `TOOLKIT_TELEGRAM_TOKEN` (obligatoire, sinon message clair et code 1) et `TOOLKIT_TELEGRAM_CHAT_ID`.

- [ ] **Step 1 : tests qui échouent** (`Telegram` sur un `httpx.MockTransport` qui enregistre les appels) :
  - `test_inconnu_ignore` : un message d'un autre chat ne laisse aucun item et aucun appel `sendMessage`.
  - `test_start_sans_chat_id`.
  - `test_lien_cree_item_et_recu` : un item est créé, avec un élément texte, et le bot envoie « 📥 Reçu » en réponse au message.
  - `test_regroupement_120s` : une vidéo puis un texte 30 s plus tard donnent 1 item. Un texte arrivé 200 s plus tard donne 2 items.
  - `test_reponse_ajoute_lien` : un item vidéo, puis une réponse au « Reçu » qui contient un lien : le lien rejoint ce même item.
  - `test_rafale_liens` : 30 messages, chacun un lien seul, à 5 s d'écart, donnent 30 items et 30 « 📥 Reçu ».
  - `test_pdf_et_photo` : une photo et un PDF sont téléchargés (simulés) dans le dossier de l'item.
  - `test_trop_gros` : `file_size` de 25 Mo donne le message « 📦 Trop gros… » et aucun fichier.
  - `test_attente`.
  - `test_rappel_hebdo` : dimanche à 18 h 05 avec n = 3, le rappel est envoyé une fois. Un second appel à 19 h n'envoie rien. Le dimanche suivant, il est renvoyé. Avec n = 0, rien n'est envoyé.
  - `test_token_masque` : une erreur réseau ne contient pas le token.
  - `test_notifier` : `notifier_depuis_env()` (env simulé) envoie « ✅ Prêt à trier » en réponse au `message_id` de l'item.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_bot.py -q`.
- [ ] **Step 3 : implémenter.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`.
- [ ] **Step 5 : essai réel (à faire avec l'utilisateur)** :
  1. L'implémenteur s'arrête et demande à l'utilisateur de créer le bot avec @BotFather (nom suggéré : `@JasserToolkitBot`) et d'exporter `TOOLKIT_TELEGRAM_TOKEN` dans son terminal. Le token ne passe jamais dans le chat.
  2. L'utilisateur lance `toolkit bot` puis envoie `/start` pour récupérer son chat_id. Il le met dans l'environnement.
  3. Il envoie ensuite un lien GitHub, un reel enregistré et un PDF, avec `toolkit worker` lancé à côté.
  4. Vérifier : « 📥 Reçu », puis « ✅ Prêt à trier », puis l'affichage sur `/a-trier`.

  Si l'utilisateur n'est pas disponible, noter l'étape comme « à faire » dans le rapport, sans la sauter en silence.
- [ ] **Step 6 : commit** `feat: bot Telegram de capture + rappel hebdo`.

### Task 6 : tri sur le Mac (`toolkit inbox`, `toolkit fiche write`, `/toolkit trier`)

**Files :**
- Create : `src/claude_toolkit/tri.py`, `skills/toolkit/trier.md`, `tests/test_tri.py`
- Modify : `src/claude_toolkit/cli.py` (sous-commandes `inbox pull|list|done` et `fiche write`), `skills/toolkit/SKILL.md` (déclencheurs « /toolkit trier », « trie mon inbox », plus un renvoi vers `trier.md` ; la section « À venir » ne mentionne plus que `new`), `README.md` (capture, bot, worker, tri), `AGENTS.md`

**Interfaces :**
- Consumes : `Inbox`, `Catalog`, `search`, `normaliser_url`, `Fiche`, `parse_fiche`, `validate_fiche`, `render_fiche`, `slug`, `transcrire`.
- Produces :
  - `tri.pull(inbox: Inbox, cat: Catalog, dest: Path, *, transcrire=...) -> list[dict]` copie chaque item `pret`, `attente-lien` ou `erreur` dans `dest/<item>/` : ses fichiers plus `item.json`.
    - `item.json` contient `{id, cree_le, canal, statut, elements: [{kind, valeur, titre, texte, meta, etat, erreur}], doublons: [{id, raison}], fichiers: [noms]}`.
    - Les vidéos `a_transcrire` sont transcrites sur place. La transcription est réécrite dans l'inbox et la vidéo n'est pas copiée.
    - Relancer `pull` écrase `dest/<item>/` sans le dupliquer. Les dossiers d'items qui ne sont plus à trier sont supprimés de `dest`.
    - La fonction rend la liste des `item.json`.
  - `tri.doublons(item, cat) -> list[dict]` applique la règle « Doublons » des Décisions.
  - `tri.ecrire_fiche(root: Path, donnees: dict, *, joindre: list[Path], maj: bool, aujourd_hui: date) -> Path`. `donnees` contient les champs de la fiche ; l'`id` est obligatoire et passe par `slug` si besoin.
    - Une fiche invalide lève `FicheError` avec tous les messages.
    - Un id qui existe déjà sans `maj` lève `FicheError("existe déjà : utilise --maj pour fusionner")`.
    - Avec `maj` : les champs fournis remplacent ceux de la fiche, `source` est fusionnée sans doublon d'URL normalisée, `domaines` est unie, et `maj_le` = aujourd'hui.
    - Sans `maj` : `ajoute_le` = aujourd'hui, et `statut` vaut `a-tester` par défaut.
    - `joindre` copie les fichiers dans le dossier de la fiche et les ajoute à `fichiers`. Une vidéo est refusée, et un PDF de plus de 20 Mo est ignoré avec un avertissement.
    - La fonction rend le chemin de `fiche.md`.
  - CLI (sortie JSON avec `--json`) :
    - `toolkit inbox pull [--dest ~/.cache/claude-toolkit/tri] [--json]`
    - `toolkit inbox list [--json]`
    - `toolkit inbox done <item>... [--fiche <id>]` : passe les items à `trie`. Sans `--fiche`, l'item est écarté sans fiche. Un item inconnu donne le code 1.
    - `toolkit fiche write --json <fichier|-> [--joindre F]... [--maj]` : affiche le chemin écrit, ou les erreurs (code 1).
  - `skills/toolkit/trier.md` : la marche à suivre de Claude.
    1. `toolkit inbox pull --json`. S'il n'y a rien, le dire et s'arrêter.
    2. Par lots de 10 : lire `item.json`, le texte et la transcription, regarder les images, et lire les PDF avec l'outil de lecture.
    3. Proposer pour chacun une fiche complète. La phrase « quand » est en français, concrète, et c'est une situation, pas une technique. `installer` contient une commande exacte, prise dans le texte extrait, jamais inventée. Les `domaines` réutilisent en priorité ceux de `toolkit search "" --json` ; la source reprend type, URL, créateur et date. On peut aussi proposer de fusionner avec un doublon ou d'écarter l'item.
    4. Montrer le lot sous forme de tableau (item → id, type, quand, action). L'utilisateur valide, corrige ou écarte.
    5. Pour chaque item validé : `toolkit fiche write` (avec `--maj` pour une fusion), en joignant `transcription.txt`, le PDF et les images utiles.
    6. `toolkit check`, puis `git add resources && git commit -m "feat(fiches): tri du <date> (<n> fiches)"`. On pousse seulement si un `origin` existe ; si le push demande un mot de passe, rappeler `gh auth switch --user JasserRahali`.
    7. Seulement après un commit réussi : `toolkit inbox done <item> --fiche <id>` (et `done` sans `--fiche` pour les items écartés).
    8. Faire un résumé du lot.

    Règles : ne jamais inventer une commande, une URL ou un créateur. Une info manquante est laissée vide et signalée.

- [ ] **Step 1 : tests qui échouent** :
  - `test_pull_copie_et_json` : 2 items `pret` et 1 `trie` donnent 2 dossiers, chacun avec `item.json` et ses fichiers.
  - `test_pull_idempotent` : deux `pull` à la suite donnent les mêmes dossiers, sans doublon. Un item marqué trié entre les deux disparaît de `dest`.
  - `test_pull_transcrit_sur_mac` : une vidéo `a_transcrire` et un `transcrire` simulé donnent `transcription.txt` dans `dest`, sans la vidéo, et la transcription est enregistrée dans l'inbox.
  - `test_doublon_url` : un lien `https://github.com/obra/pr-reviewer?utm_source=x` face à une fiche qui a la source `https://github.com/obra/pr-reviewer` donne un doublon `pr-reviewer`.
  - `test_ecrire_fiche_nouvelle` : la fiche est valide, avec `ajoute_le` et `statut` `a-tester`, et `Catalog.load` la voit.
  - `test_ecrire_fiche_invalide` : un type `truc` lève `FicheError`, et aucun fichier n'est écrit.
  - `test_ecrire_existe_sans_maj`.
  - `test_ecrire_maj_fusionne_sources` : les sources sont fusionnées sans doublon, et `maj_le` est posé.
  - `test_joindre_refuse_video`.
  - `test_cli_done` : l'item passe à `trie`, et un item inconnu donne le code 1.
  - `test_cli_fiche_write_stdin`.
- [ ] **Step 2 : échec** : `.venv/bin/pytest tests/test_tri.py -q`.
- [ ] **Step 3 : implémenter `tri.py`, la CLI, `trier.md` ; mettre à jour `SKILL.md`, le README (sections « Capturer » et « Trier », variables d'environnement, lancement des 3 processus en local) et `AGENTS.md`.**
- [ ] **Step 4 : succès** : `.venv/bin/pytest -q`. `test_plugin.py` passe toujours.
- [ ] **Step 5 : essai de bout en bout sur le Mac** :
  1. Capturer 2 ressources réelles par `/ajouter` (un dépôt GitHub de skill et un article), puis lancer `toolkit worker --une-fois`.
  2. `toolkit inbox pull --json`.
  3. Rédiger soi-même les fiches comme le ferait Claude en suivant `trier.md`, les écrire avec `toolkit fiche write`, puis lancer `toolkit check`.
  4. Lancer `toolkit inbox done`. Vérifier sur `/a-trier` que le compteur est retombé et que les fiches apparaissent dans « Ma boîte ».
  5. Garder les fiches créées si elles sont bonnes (elles sont commitées). Ne pas pousser.
  6. Essai Copilot CLI (au mieux) : `copilot -p "/toolkit trier" --plugin-dir .`. Noter le résultat.
- [ ] **Step 6 : commit** `feat: tri sur le Mac (/toolkit trier, inbox pull/done, fiche write)`.
