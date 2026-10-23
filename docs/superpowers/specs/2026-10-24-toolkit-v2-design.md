# Claude Toolkit v2 : conception

> Remplace l'interface et la capture de `2026-10-22-claude-toolkit-design.md`. Le modèle de fiche, la recherche et
> l'extraction de liens sont conservés.

## Pourquoi une v2

Retour de l'utilisateur sur la v1 (plan 1 + plan 2) : « ajouter quelque chose est compliqué, le design est à 0/100,
et je ne sais toujours pas quoi utiliser ». Trois causes :

1. **Ajouter** demandait trois processus (bot, worker, serveur) et un rituel de tri dans un terminal.
2. **Le design « Atelier »** ressemblait à un catalogue, pas à un outil.
3. **Retrouver** partait du type d'outil (skill, agent…) alors que l'utilisateur part de ce qu'il veut faire.

## Le principe

> J'ouvre le toolkit, je touche ce que je veux faire, et il me dit quoi utiliser et quoi dire à Claude.
> J'ajoute un outil en un geste depuis mon téléphone, en dix secondes.

## Anti-objectifs (échec même si « ça marche »)

- Devoir lancer un terminal, un bot ou un worker pour ajouter ou consulter.
- Un écran d'accueil qui liste des outils au lieu de situations.
- Plus de deux écrans entre « je vois un reel » et « c'est rangé ».
- Une fiche qu'on ne peut pas utiliser sans la lire en entier.

## Les écrans (maquette validée : style B, `files/mockups/b2.html`)

Style sombre type Raycast / Linear, accent violet, **FR | EN** et **☀️ / 🌙** en haut à droite, mémorisés dans le
navigateur. Mobile d'abord, utilisable sur desktop. Trois onglets en bas : **Ma boîte**, **+**, **Apprendre**.

### Ma boîte (accueil)

- « Salut Jasser 👋 » puis **« Tu veux faire quoi ? »**.
- Une recherche (« relire ma PR », « reel »…) sur les situations et les fiches.
- Un bandeau jaune **« n reels à compléter »** s'il y en a (voir Capture).
- Une grille de **situations** : emoji, titre, sous-titre, nombre d'outils.

### Une situation

- Titre et sous-titre de la situation.
- **⭐ Le meilleur choix** : nom, type, ce que ça fait en une ligne, **comment l'utiliser** (« Dis : “brainstorm with
  me about …” »), commande d'installation avec bouton **Copier**.
- **Aussi utile** : les autres outils de la situation, même format.
- Toucher un outil ouvre sa fiche complète (sources, notes, corps).

### + (Ajouter)

Voir Capture.

### Apprendre

Les tutos et le générateur (voir plus bas).

## Les situations

Liste de départ, éditable dans un fichier (`situations.yaml`) sans toucher au code :

| id | FR | EN |
|----|----|----|
| debug | 🐛 Corriger un bug | Fix a bug |
| feature | 🚀 Coder une feature | Build a feature |
| review | 👀 Relire du code | Review code |
| mission | 💼 Trouver une mission | Land a contract |
| insta | 📸 Poster sur Instagram | Post on Instagram |
| creer | 🛠 Créer mon skill | Build my own skill |
| comprendre | 🔍 Comprendre une app | Understand an app |

Une situation sans outil reste visible, avec « 0 outil ».

## Capture

Deux portes, une seule action derrière (`POST /api/capture`) :

1. **Raccourci iOS « → Toolkit »** dans le menu Partager (Instagram, Safari, YouTube, Fichiers). Il envoie le lien
   ou le PDF, puis ouvre le toolkit sur l'écran de rangement de cet élément.
2. **L'onglet +** de la web app (ajoutée à l'écran d'accueil) : coller un lien ou du texte, ou déposer un PDF.

### L'écran de rangement (un seul écran)

- En haut, ce que le serveur a deviné : titre, description, miniature, créateur (extraction GitHub, page web, PDF ou
  métadonnées Instagram/YouTube, sans IA et sans transcription).
- **Choisis la situation** : les situations en grosses pastilles, **un toucher** (plusieurs possibles).
- Facultatif, repliés : type, « comment l'utiliser », commande d'installation (pré-remplie pour un repo GitHub qui
  est un plugin ou un skill), ⭐ « meilleur choix pour cette situation ».
- **Ranger**. C'est fini.

Le rangement se fait **à la main, d'un toucher**. Pas d'IA, donc pas de coût et pas de dépendance à un abonnement.

### Les reels sans lien

Un reel montre souvent l'outil puis dit « commente MOT pour recevoir le lien ». L'écran de rangement propose alors
**« Le lien arrive par DM »** avec un champ **mot à commenter**. L'élément est rangé avec le statut `a-completer` et
apparaît dans le bandeau jaune de l'accueil. Quand le lien arrive, on le partage vers « → Toolkit » ou on le colle
dans l'élément : les infos sont extraites et le bandeau se vide.

## Modèle de données

La fiche `resources/<id>/fiche.md` est conservée. Champs ajoutés :

- `situations` : liste d'ids de situation.
- `meilleur` : liste des situations où cette fiche est le ⭐ meilleur choix. Ranger une fiche comme meilleur choix
  retire l'étoile à l'ancienne pour cette situation.
- `comment` : ce qu'il faut dire ou taper pour l'utiliser, en une ligne.
- `statut` gagne la valeur `a-completer`, avec `mot` (mot à commenter) et `createur`.

Les champs existants restent (`quand`, `fait`, `installer`, `source`…). Les 35 fiches actuelles reçoivent leurs
situations, leur ⭐ et leur `comment` lors de la migration, d'après la maquette.

Les textes de l'interface sont bilingues. Les fiches restent dans la langue où elles sont écrites.

## Hébergement et synchronisation

- Une seule application web (FastAPI) sur le VPS, en Docker, derrière Cloudflare Tunnel + Access, sur
  `toolkit.jasser.fr`. **Privé** : seul l'utilisateur y accède.
- Le raccourci iOS passe Cloudflare Access avec un *service token* (en-têtes `CF-Access-Client-Id/Secret`).
- Les fiches restent dans le repo git. Le VPS en a un clone : à chaque rangement, il écrit la fiche, fait un commit
  et pousse (clé de déploiement). Sur le Mac, `git pull` suffit pour les avoir.
- Pas de bot, pas de worker, pas de transcription, pas de base de données à part un petit cache si besoin.

## Apprendre

Inchangé sur le fond par rapport à la v1 (parcours Skill, Agent, Plugin, MCP, Hooks ; générateur), dans le style B :

- Parcours en leçons courtes, interactives, progression mémorisée.
- **Générateur** : formulaire guidé (type → nom → « Utilise-le quand… » → options), aperçu en direct, bouton
  « Télécharger le zip » et « Copier ». Il crée aussi la fiche (`origine: moi`) rangée dans **🛠 Créer mon skill**.
- `toolkit new <type>` sur le Mac reste possible et utilise les mêmes modèles.

Cette partie est construite **après** Ma boîte et la capture.

## Ce qu'on garde, ce qu'on retire

| Garder | Retirer |
|--------|---------|
| `fiche.py`, `catalog.py`, `search.py` | `bot.py`, `telegram.py`, `worker.py` |
| `extraction/` (GitHub, web, PDF, métadonnées vidéo) | `extraction/transcription.py`, dépendances Whisper |
| les 35 fiches de `resources/` | `inbox.py`, `tri.py`, `/toolkit trier` |
| la CLI pour `new` et `cherche` | les gabarits « Atelier » (`web/templates/*`) |

La branche `feat/capture-tri` n'est pas mergée telle quelle. La v2 part de `main` et reprend d'elle le code
d'extraction et les corrections utiles (truststore, client HTTP).

## Ce que l'utilisateur fait lui-même

- Créer le *service token* Cloudflare Access et le mettre dans le raccourci iOS.
- Ajouter le *Public hostname* `toolkit.jasser.fr` et la clé de déploiement du VPS au repo.
- Installer le raccourci iOS (lien d'installation fourni par le site).

## Laissé au builder

- Le front : HTML rendu par le serveur avec un peu de JS (comme la maquette) plutôt qu'un framework, tant que c'est
  rapide sur mobile.
- Le format de `situations.yaml` et de la migration des fiches.
- Le détail du raccourci iOS (fourni en fichier `.shortcut` ou en recette pas à pas).
