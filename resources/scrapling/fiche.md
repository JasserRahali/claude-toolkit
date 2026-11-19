---
nom: Scrapling
type: mcp
quand: Quand je veux scraper un site, que Claude récupère son contenu ou ses données,
  même dynamique ou protégé (Cloudflare), proprement en Markdown.
statut: a-tester
fait:
- Serveur MCP de scraping avec 17 outils (requêtes HTTP, navigateur furtif, captures, sessions)
- Garde la connexion (cookies, login) d'un appel à l'autre et réduit le contenu envoyé au modèle
- Existe aussi en skill pour que l'agent écrive du code Scrapling à jour
installer:
- pip install "scrapling[ai]"
- scrapling install
- claude mcp add scrapling -- scrapling-mcp
domaines:
- scraping
- mcp
situations:
- brancher
comment: |-
  Le skill seul (sans MCP) : npx skills add D4Vinci/Scrapling --skill scrapling-official
  Puis demander : « récupère les prix de cette page en tableau ».
  ⚠️ Respecter les conditions des sites et le RGPD : contourner un anti-bot
  peut être interdit selon le site.
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/D4Vinci/Scrapling
  createur: D4Vinci
- type: article
  url: https://scrapling.readthedocs.io/en/latest/ai/mcp-server.html
ajoute_le: 2026-11-19
---
