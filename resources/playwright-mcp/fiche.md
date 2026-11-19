---
nom: Playwright MCP
type: mcp
quand: 'Quand je veux que Claude pilote un vrai navigateur : ouvrir mon site, cliquer,
  remplir des formulaires, vérifier un bug d''interface.'
statut: a-tester
fait:
- Serveur MCP officiel de Microsoft pour piloter Chrome, Firefox ou WebKit
- Claude lit la page via l'arbre d'accessibilité, sans captures ni vision
- Idéal pour tester une interface ou automatiser une démarche web
installer:
- claude mcp add playwright npx @playwright/mcp@latest
domaines:
- navigateur
- tests
- mcp
situations:
- brancher
- frontend-area
- debug
comment: |-
  Demander : « ouvre http://localhost:8080 et vérifie que le bouton Ajouter marche ».
  Le navigateur s'ouvre visible, je peux me connecter moi-même si besoin.
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/microsoft/playwright-mcp
  createur: microsoft
ajoute_le: 2026-11-19
---
