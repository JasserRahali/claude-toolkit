---
nom: Playwright MCP
type: mcp
quand: "tu veux que Claude pilote un navigateur pour tester une page"
statut: a-tester
fait:
  - Ouvre une page et clique dessus
  - Fait des captures d'écran
installer:
  - claude mcp add playwright npx @playwright/mcp@latest
domaines: [tests]
situations: [debug]
origine: trouve
source:
  - type: github
    url: https://github.com/microsoft/playwright-mcp
ajoute_le: 2026-10-02
---
# Playwright MCP

Donne à Claude un vrai navigateur pour vérifier une page.
