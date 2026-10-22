# Claude Toolkit : conception

Date : 22/10/2026. Statut : en attente de validation de l'utilisateur.

## Intention

L'utilisateur croise sans arrêt des ressources Claude : skills, agents, plugins, MCP, hooks, commandes, prompts,
tutos, articles. Elles viennent d'Instagram (reels « commente X pour recevoir le lien », lien ou PDF reçu en DM),
de YouTube, d'articles et de GitHub. Aujourd'hui, il les enregistre (collection privée « Claude » sur Instagram) et
n'y revient jamais : il est pris par d'autres projets en parallèle, et la pile ne se trie pas toute seule.

La Claude Toolkit règle trois moments :

1. **Capturer** en quelques secondes, depuis le téléphone, juste après le reel, sans remplir de formulaire.
2. **Retrouver** en pleine tâche : « je veux… » → l'outil adapté, avec sa commande d'installation prête à copier.
3. **Apprendre et créer** : des tutos interactifs pour fabriquer ses propres skills, agents, plugins…, et un
   générateur qui produit le squelette.

Le cœur de la fiche est une phrase : **« 🎯 Utilise-le quand… »**. Elle décrit la situation, pas la technique.
C'est elle qui permet de savoir en 5 secondes si on l'utilise.

## Objectifs

1. Capture depuis l'iPhone en moins de 10 s : transférer un lien, un PDF, une vidéo de reel, une capture d'écran
   ou une phrase au bot Telegram, ou les coller dans « ➕ Ajouter » sur le site. Tout atterrit dans **📥 À trier**.
2. Tri sur le Mac avec Claude (abonnement de l'utilisateur, pas de clé API) via `/toolkit trier`, comme
   `/mission-apply` dans mission-radar. Claude lit ce qui est en attente et écrit les fiches.
3. Site privé **toolkit.jasser.fr** (mobile et desktop, installable sur l'écran d'accueil) : recherche « Je veux… »,
   filtres par type et par domaine, onglets *Ma boîte*, *À trier*, *Tutos*, *Ajouter*.
4. Retrouver aussi depuis Claude : `/toolkit cherche <besoin>` propose la bonne ressource et propose de l'installer.
5. Onglet **🎓 Tutos** : un parcours par type (Skill, Agent, Plugin, MCP, Hooks et commandes), interactif et
   illustré avec de vraies fiches de la boîte.
6. **Générateur** sur le site (formulaire → zip) **et** en terminal (`toolkit new <type>` → dossier créé).
   Chaque création devient une fiche dans « ⭐ Mes créations ».
7. Tout survit à un changement de Mac, de licence Claude ou d'hébergeur : la source de vérité des fiches est le
   **repo GitHub privé**.

## Non-objectifs

- Pas d'IA côté serveur (pas de clé API Claude sur le VPS). Seule exception : la transcription audio locale (Whisper),
  qui ne consomme pas de tokens.
- Pas de version publique, pas de multi-utilisateur, pas de partage.
- Pas d'application mobile native (une PWA suffit).
- Pas de lecture automatique de la collection Instagram (pas d'API, contraire aux CGU).
- Pas de base de données lourde (pas de Postgres).

## Anti-objectifs (échec même si « ça marche »)

- Ajouter une ressource demande de remplir des champs ou de réfléchir à où la ranger.
- « À trier » grossit sans fin. La Toolkit doit pousser au tri : compteur visible et rappel Telegram hebdomadaire s'il
  reste des éléments *(choix de l'agent)*.
- Une fiche ne permet pas de décider en 5 s (pas de « Utilise-le quand… » clair, ou pas de commande d'installation
  quand il y en a une).
- Le site, l'API ou un fichier sont accessibles sans Cloudflare Access.
- Un secret (token Telegram, clé de déploiement, token tunnel) se retrouve dans git ou dans une image.
- Un port web est ouvert sur le VPS, ou la Toolkit dégrade le radar qui tourne sur le même VPS.
- Les tutos enseignent un format faux ou périmé de Claude Code.

## Contraintes

- **VPS existant** (voir `../mission-radar/deploy/README.md`) : IONOS VPS Linux S+, 1 vCore, **2 Go RAM** (+2 Go de
  swap), Ubuntu 24.04, Docker Compose, utilisateur `deploy`, SSH par clé (alias `jr-app`), ufw (22 seul). Le radar
  (JVM `-Xmx300m`, bot, cloudflared) y tourne déjà.
- Règle multi-projets déjà posée : **`/srv/toolkit/`** avec son propre `docker-compose.yml`, et un sous-domaine
  **`toolkit.jasser.fr`** ajouté au même tunnel Cloudflare. Le service cloudflared sort alors de `/srv/radar` vers
  un `/srv/cloudflared/` partagé, relié aux projets par un réseau Docker commun, comme prévu dans le README du radar.
  Cette migration ne doit pas couper le radar plus de quelques minutes.
- Cloudflare Access sur `toolkit.jasser.fr/*` : politique *Allow*, adresse e-mail de l'utilisateur seule, One-time PIN,
  session d'un mois.
- Dépôt **privé** `JasserRahali/claude-toolkit` (compte gh perso, jamais `j-rahali-ext_bycn`), image privée sur GHCR,
  construite par GitHub Actions (`linux/amd64`), mise à jour par un `scripts/vps-update.sh` comme pour le radar.
- Bot Telegram **dédié** (pas celui du radar : Telegram n'accepte qu'un lecteur par bot). Seul le `chat_id` de
  l'utilisateur est accepté.
- Le build du front ne se fait pas sur le VPS.

## Ce qui a été décidé avec l'utilisateur

- Stockage dans un repo GitHub **privé**. Tout est privé, on peut donc garder PDF, transcriptions et captures.
- VPS + domaine `jasser.fr` pour le site.
- Capture : pas de saisie manuelle. Lien, PDF et reel sont acceptés.
- Fiche : la maquette validée (voir plus bas).
- Style **Atelier**.
- Tri par IA **sur le Mac avec l'abonnement Claude**, comme `/mission-apply`.
- Onglet Tutos qui reprend et dépasse le cours existant `~/IdeaProjects/IA TUNIWAVE/skills-course/index.html`.
- Générateur **sur le site et en terminal**.
- Cibles : **Claude Code et GitHub Copilot CLI**. Le plugin `/toolkit`, le générateur et les tutos fonctionnent avec
  les deux. Le générateur demande la cible (ou les deux) et pose les fichiers aux bons endroits (`~/.claude/…`,
  `~/.copilot/…`, `.claude/`, `.github/…`). Les tutos signalent les différences entre les deux outils.

## Comment ça marche

```
iPhone ─ Telegram @ToolkitBot ─┐
iPhone/Mac ─ toolkit.jasser.fr ─┼─> VPS /srv/toolkit (app + bot + worker Whisper)
                                │      inbox : lien, PDF, vidéo, image, texte + texte extrait
                                │      lit le repo (fiches) pour afficher et chercher
                                │
Mac ─ Claude Code `/toolkit trier` ─ récupère l'inbox ─> écrit les fiches ─> git push ─> repo privé ─> VPS se met à jour
```

### 1. Capture (VPS, sans IA)

Entrées acceptées, par Telegram ou par le site :

| Ce qui arrive | Ce que le VPS fait tout seul |
|---|---|
| Lien GitHub (repo, dossier, gist) | récupère le README / SKILL.md / plugin.json / agent .md et la liste des fichiers |
| Lien d'article ou de page web | récupère le texte principal et le titre |
| Lien YouTube | récupère titre, description, chapitres et sous-titres s'ils existent |
| Lien de reel Instagram | tente de récupérer légende et vidéo (best effort, Instagram bloque souvent) |
| Fichier vidéo (reel enregistré puis envoyé au bot) | garde une miniature, transcrit l'audio (Whisper local, petit modèle, une seule tâche à la fois, priorité basse) puis jette la vidéo |
| PDF | le garde et en extrait le texte |
| Image / capture d'écran | la garde telle quelle (lue par Claude au moment du tri) |
| Texte libre | le garde (ex. « le skill de @x pour les captions, lien à venir ») |

**Transcription** : les reels sont en français ou en anglais, il faut donc un modèle multilingue. Si aucun modèle
correct en français ne tient sur le VPS à côté du radar, la vidéo est gardée sur le VPS et transcrite sur le Mac au
moment de `/toolkit trier` *(choix de l'agent)*.

Un même envoi peut combiner plusieurs éléments, par exemple un reel suivi d'une phrase. Le bot répond dans la
seconde « 📥 Reçu », puis « ✅ prêt à trier » une fois l'extraction finie. Si l'extraction échoue, l'élément reste
dans À trier avec ce qui a pu être récupéré.

**Reel sans lien** : l'élément est accepté avec le statut « ⏳ en attente du lien ». On peut lui ajouter le lien plus
tard (depuis le site ou en répondant au message du bot).

### 2. Tri (Mac, Claude Code)

`/toolkit trier` (skill de ce repo, installé comme plugin Claude Code) :

1. récupère les éléments en attente du VPS (SSH `jr-app`, comme `vps-pull.sh`, *choix de l'agent*) ;
2. pour chacun : lit le texte extrait, les images et le PDF, et propose la fiche ;
3. détecte les doublons (même dépôt, même nom) et propose de fusionner ;
4. l'utilisateur valide en lot ou corrige ;
5. écrit `resources/<id>/fiche.md` et ses fichiers, commit, push, puis marque les éléments comme triés sur le VPS.

### 3. Retrouver

- **Site** : la barre « Je veux… » cherche dans le nom, « Utilise-le quand », le résumé, les tags et ta note
  (recherche plein texte, tolérante aux fautes et aux accents). Filtres par type, domaine et statut. Les favoris
  passent en premier. Copie de la commande d'installation en un tap.
- **Claude** : `/toolkit cherche <besoin>` lit le clone local du repo, propose 1 à 3 ressources avec la raison, et
  propose de lancer l'installation.
- Depuis le site (téléphone), on peut changer le statut, mettre en favori et éditer sa note. Ces changements sont
  commités dans le repo par le VPS (clé de déploiement en écriture limitée à ce repo, *choix de l'agent*).

### 4. Tutos et générateur

Voir les sections dédiées plus bas.

## Modèle de données

### La fiche : `resources/<id>/fiche.md`

Front matter YAML puis corps Markdown libre (notes longues, extraits utiles). `<id>` est le nom en kebab-case, unique.

| Champ | Contenu |
|---|---|
| `nom` | nom court (ex. `pr-reviewer`) |
| `type` | `skill` · `agent` · `plugin` · `mcp` · `hook` · `commande` · `prompt` · `tuto` · `article` · `outil` |
| `quand` | **une phrase**, « Utilise-le quand… » (situation concrète) |
| `fait` | 1 à 3 puces : ce que ça fait |
| `installer` | commande(s) exacte(s), si applicable |
| `domaines` | ex. `java`, `insta`, `ecriture`, `devops`, `code-review`, `design`… (liste ouverte, proposée par Claude au tri en réutilisant les domaines existants) |
| `statut` | `a-tester` · `garde` · `ecarte` (« À trier » vit dans l'inbox du VPS, pas dans les fiches) |
| `favori` | booléen |
| `origine` | `trouve` ou `moi` (Mes créations) |
| `source` | liste de `{type: reel/github/pdf/article/youtube/autre, url, createur, date}` |
| `fichiers` | PDF, transcription, miniature présents dans le dossier |
| `note` | note perso courte |
| `ajoute_le`, `maj_le` | dates |

Les fichiers lourds restent hors git : pas de vidéo, pas de PDF de plus de ~20 Mo (on garde alors le texte extrait et
le lien) *(choix de l'agent)*.

### L'inbox (VPS)

Stockée sur le VPS (SQLite + fichiers dans `/srv/toolkit/data/`), sauvegardée chaque nuit comme le radar :
identifiant, date, canal (telegram/site), éléments bruts, texte extrait, statut (`en-cours`, `pret`,
`attente-lien`, `trie`, `erreur`). Les éléments triés sont purgés après 30 jours *(choix de l'agent)*.

### Un seul repo, code et fiches *(choix de l'agent)*

Le code, le plugin, `tutos/` et `resources/` vivent dans le même repo privé, sur `main`. Le VPS et `toolkit new` ne
commitent que dans `resources/` (pull --rebase puis push, avec un nouvel essai en cas de conflit). La CI ignore
`resources/**` : modifier une fiche ne reconstruit pas l'image.

L'index de recherche est reconstruit à partir des fiches du repo à chaque mise à jour. Il n'est jamais la source de
vérité.

## Interface (style Atelier)

Maquettes validées pendant la discussion (`.superpowers/brainstorm/…/fiche-et-recherche.html` et `style.html`).

- **Style Atelier** : fond crème (`#f4efe6`), encre sombre (`#2b2420`), contours épais (2 px), ombres décalées pleines
  (`3px 3px 0`), une couleur vive par type (skill, agent, MCP, plugin…), titres francs, petits clins d'œil
  « boîte à outils ». Fun et personnel, mais lisible et rapide. Il doit rendre bien en capture d'écran.
- **Fiche** : badge type et statut, nom, encadré jaune « 🎯 Utilise-le quand… », « Ce que ça fait », bloc
  « Installer » avec bouton copier, tags, source (reel, lien, PDF, transcription) et note.
- **Accueil (Ma boîte)** : barre « Je veux… » en haut, puces de filtres, liste de cartes compactes (type, nom, ⭐,
  phrase « quand »). Compteur « 📥 À trier (n) » toujours visible.
- **À trier** : liste des éléments reçus, avec aperçu (miniature, titre, début du texte), statut d'extraction, ajout
  du lien manquant, suppression. Rappel : le tri se fait sur le Mac avec `/toolkit trier`.
- **Ajouter** : un seul grand champ (coller un lien ou du texte) et un dépôt de fichier.
- Mobile d'abord (≥ 360 px, cibles ≥ 40 px), PWA (nom « Toolkit », icône Atelier), raccourci clavier ⌘K sur desktop.

## Tutos

Un parcours par type : **Skill**, **Agent (sous-agents)**, **Plugin**, **MCP**, **Hooks et commandes**.

- Le parcours Skill reprend les 11 leçons du cours existant (pourquoi, ce que voit l'IA, anatomie de SKILL.md, cycle
  d'une requête, la description comme déclencheur, écrire le corps, instructions / données / scripts, mémoire et
  enchaînement, plugins, atelier, tests et examen), en les améliorant. Les autres parcours suivent le même modèle.
- Leçons courtes, avec des éléments interactifs réutilisables : quiz, jeu de tri, « terrain de jeu du déclencheur »,
  arborescence cliquable, checklist. La progression est sauvegardée (sur le serveur, pour suivre d'un appareil à
  l'autre, *choix de l'agent*).
- Chaque leçon peut citer de **vraies fiches** de la boîte comme exemples (« regarde la description de
  pr-reviewer »).
- Contenu en Markdown dans `tutos/<parcours>/`, éditable sans toucher au code.
- Le cours existant a été généré pour l'utilisateur lors d'une session précédente. Il peut être repris librement,
  d'autant que le repo est privé.
- Exactitude : le contenu est vérifié contre la documentation officielle de Claude Code au moment de l'écriture, et
  chaque leçon indique sa date de vérification.

## Générateur

Types : skill, agent, plugin (avec ses skills, agents, commandes), commande, hook, serveur MCP (squelette minimal).

- **Une seule source de modèles** (`generator/templates/`), utilisée par le site et par la CLI, pour qu'ils
  produisent exactement la même chose.
- **Site** : formulaire guidé en étapes (type → nom → « Utilise-le quand… » → options du type), avec aperçu en direct
  des fichiers. Il produit un zip.
- **Terminal** : `toolkit new <type> [nom]` pose les mêmes questions et crée le dossier, soit dans le projet courant
  (`.claude/…`), soit dans le dossier utilisateur (`~/.claude/…`), au choix. La CLI s'installe sur le Mac
  depuis ce repo en une commande.
- **Vérifications** : nom en kebab-case et longueurs maximales du format officiel, description qui dit *quand*
  l'utiliser (pas seulement *ce que* ça fait), fichiers obligatoires présents, JSON valide. Avertissements clairs
  avec la correction proposée.
- Chaque création génère aussi sa fiche (`origine: moi`) : commit direct par la CLI, ou via le VPS depuis le site.
- Bonus Claude : `/toolkit new <type>` aide en plus à rédiger la description et le corps.

## Le plugin Claude Code de ce repo

Le repo est lui-même un plugin (`.claude-plugin/plugin.json`, `skills/`), comme mission-radar, installable dans
Claude Code **et** dans Copilot CLI. Il fournit le skill
`toolkit` avec `trier`, `cherche` et `new`. Changer de Mac revient à cloner le repo et installer le plugin.

## Démarrage

- **Rattrapage** : la collection Instagram « Claude » existante est vidée en envoyant les liens au bot (en rafale),
  puis triée avec `/toolkit trier`. Le tri doit donc tenir des dizaines d'éléments d'un coup (traitement par lots).
- Import optionnel des skills et plugins déjà installés sur le Mac (`~/.claude`, `~/.copilot/installed-plugins`) en
  fiches `garde`.

## Ce que l'utilisateur doit faire lui-même (comptes et secrets)

- Créer le repo privé `claude-toolkit` sur son compte GitHub.
- Créer le bot avec @BotFather et mettre le token dans le `.env` du VPS (jamais dans git ni dans un chat).
- Dans Cloudflare : ajouter le *Public hostname* `toolkit.jasser.fr` au tunnel et l'application Access.
- Ajouter la clé de déploiement du VPS au repo.

## Laissé au builder

- Le langage et les frameworks. Contraintes : léger en mémoire (viser < 300 Mo hors transcription), build hors du VPS,
  front rapide sur mobile. Python serait cohérent avec le radar.
- Le modèle Whisper exact et ses réglages, tant qu'un reel de 60 s est transcrit en quelques minutes sans gêner le
  radar.
- Le format précis des leçons et des composants interactifs.
- La forme exacte de la CLI et de son installation.
- La synchronisation VPS ↔ repo (fréquence, webhook ou pull périodique), tant qu'une fiche poussée apparaît sur le site
  en moins de 5 minutes.
- Les tests (unitaires pour l'extraction, les modèles et les vérifications du générateur ; un test mobile du site).
