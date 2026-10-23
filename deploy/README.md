# Hébergement h24 : toolkit.jasser.fr sur le VPS IONOS existant

Le site Toolkit tourne dans Docker Compose sur le même VPS IONOS que `mission-radar` (alias SSH `jr-app`,
utilisateur `deploy`). Accessible uniquement via `https://toolkit.jasser.fr`, derrière Cloudflare Access (code
envoyé par e-mail). Le `cloudflared` déjà présent dans `/srv/radar` sert aussi ce domaine : pas de second tunnel.

```
/srv/toolkit/                (sur le VPS)
  docker-compose.yml         copie de deploy/docker-compose.yml
  .env                       TAG                                          ← secret, jamais dans git
  repo/                      clone SSH du dépôt (clé de déploiement GitHub, en écriture)
  data/                      état runtime (TOOLKIT_DATA=/data/state : PDF temporaires, etc.)
  ssh/
    id_ed25519                clé privée de déploiement                   ← secret
    known_hosts                empreinte de github.com
```

Le VPS et l'alias `jr-app` sont déjà prêts (voir `mission-radar/deploy/README.md` pour le bootstrap). Ici, il ne
reste qu'à préparer `/srv/toolkit`, cloner le dépôt avec une clé GitHub dédiée, et ajouter le sous-domaine au
tunnel Cloudflare existant.

## 1. Clé de déploiement GitHub (lecture + écriture)

Le conteneur doit pouvoir `git pull`/`git push` sur le dépôt (synchro des fiches). Une clé de déploiement GitHub,
propre à ce dépôt, est plus sûre qu'une clé personnelle :

```bash
ssh-keygen -t ed25519 -f ~/.ssh/toolkit-deploy_ed25519 -C toolkit-deploy -N ''
```

Sur GitHub : `JasserRahali/claude-toolkit` → *Settings → Deploy keys → Add deploy key*, coller la clé **publique**
(`~/.ssh/toolkit-deploy_ed25519.pub`), cocher **Allow write access**.

## 2. Préparer /srv/toolkit

```bash
ssh jr-app 'sudo mkdir -p /srv/toolkit && sudo chown deploy:deploy /srv/toolkit'   # /srv appartient à root
ssh jr-app 'mkdir -p /srv/toolkit/{data,ssh} && chmod 700 /srv/toolkit/ssh'
scp deploy/docker-compose.yml jr-app:/srv/toolkit/
scp ~/.ssh/toolkit-deploy_ed25519 jr-app:/srv/toolkit/ssh/id_ed25519
ssh jr-app 'chmod 600 /srv/toolkit/ssh/id_ed25519'
# tous les types de clé : sinon ssh tente de compléter known_hosts (monté en lecture seule) et logue des erreurs
ssh jr-app 'ssh-keyscan github.com > /srv/toolkit/ssh/known_hosts'
ssh jr-app 'cd /srv/toolkit && cp /dev/null .env && chmod 600 .env && echo TAG=latest > .env'

# clone du dépôt avec la clé de déploiement (user/groupe 1000 = utilisateur du conteneur)
ssh jr-app '
  GIT_SSH_COMMAND="ssh -i /srv/toolkit/ssh/id_ed25519 -o UserKnownHostsFile=/srv/toolkit/ssh/known_hosts" \
  git clone git@github.com:JasserRahali/claude-toolkit.git /srv/toolkit/repo
  sudo chown -R 1000:1000 /srv/toolkit
'
```

Connexion au registre d'images (paquet GHCR privé) : réutiliser le token *classic* `read:packages` du compte
**JasserRahali** (déjà créé pour `mission-radar`), sinon en créer un (https://github.com/settings/tokens) :

```bash
ssh jr-app 'docker login ghcr.io -u JasserRahali'     # colle le token quand il est demandé
```

## 3. Cloudflare : sous-domaine sur le tunnel existant

Dans https://one.dash.cloudflare.com (compte `jasser.Rahali.contact@gmail.com`), sur le tunnel `jr-app` déjà
utilisé par `/srv/radar` :

1. **Access d'abord** : *Access → Applications → Add → Self-hosted*. Domaine `toolkit.jasser.fr`, chemin vide
   (tout le site), durée de session 1 mois. Politique *Allow*, règle *Emails* = ton adresse Gmail. Méthode de
   connexion : *One-time PIN*.
2. **Tunnel** : *Networks → Tunnels → jr-app → Public hostname → Add a public hostname*. Domaine
   `toolkit.jasser.fr` → service `HTTP`, URL `toolkit:8000` (nom du service Docker, réseau `radar_default`
   partagé avec `/srv/radar`).

## 4. Démarrer et vérifier

```bash
./scripts/vps-update.sh                             # pull + up -d
curl -sI https://toolkit.jasser.fr/ | head -3       # doit rediriger (302) vers *.cloudflareaccess.com
```

Ouvrir `https://toolkit.jasser.fr` sur l'iPhone, saisir le code reçu par e-mail.

## 5. Raccourci iOS « → Toolkit »

Pas à pas détaillé sur `https://toolkit.jasser.fr/raccourci` (Partager → Raccourcis → recevoir URL/texte →
encoder → ouvrir `https://toolkit.jasser.fr/ajouter?texte=<entrée encodée>`, nommer « → Toolkit », activer
« Afficher dans la feuille de partage »). Pour les PDF, pas de raccourci : l'onglet **+** du site a un dépôt de
fichier. Pour un lien reçu par DM (qu'on ne peut pas partager vers un raccourci), ranger la fiche en
`a-completer` puis la compléter plus tard depuis `/a-completer`.

## Au quotidien

| Besoin | Commande (depuis le Mac) |
|---|---|
| Mettre à jour après un push sur `main` (CI verte) | `./scripts/vps-update.sh` |
| Revenir à une version précise | `./scripts/vps-update.sh sha-abc1234` |
| Logs en direct | `ssh jr-app 'cd /srv/toolkit && docker compose logs -f --tail 50'` |
| État du service | `ssh jr-app 'cd /srv/toolkit && docker compose ps'` |
| Valider toutes les fiches | `ssh jr-app 'cd /srv/toolkit && docker compose exec toolkit toolkit --root /data/repo check'` |
| Forcer un pull du dépôt | `ssh jr-app 'cd /srv/toolkit/repo && git pull --rebase --autostash'` |

## Changer d'hébergeur

Le VPS est partagé avec `mission-radar` : voir `mission-radar/deploy/README.md` pour en changer. Le tunnel
Cloudflare suit sans changement (même token, nouveau *Public hostname* à refaire si le tunnel est recréé).
