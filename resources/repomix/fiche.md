---
nom: Repomix
type: outil
quand: Quand je veux donner tout un repo à une IA (ChatGPT, Gemini, Claude web) en
  un seul fichier.
statut: a-tester
fait:
- Emballe un repo entier en un fichier XML, Markdown ou texte prêt pour une IA
- Compte les tokens, respecte .gitignore et repère les secrets avant envoi
- Option --compress pour ne garder que la structure du code et économiser des tokens
installer:
- brew install repomix
domaines:
- contexte
- tokens
situations:
- comprendre
- tokens
comment: |-
  Dans le repo : repomix (crée repomix-output.xml)
  Repo distant : npx repomix --remote user/repo
  Moins de tokens : repomix --compress
  En MCP : claude mcp add repomix -- npx -y repomix --mcp
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/yamadashy/repomix
  createur: yamadashy
- type: autre
  url: https://repomix.com
ajoute_le: 2026-11-19
---
