---
nom: GitDiagram
type: plugin
quand: Quand je découvre un repo GitHub et que je veux voir son architecture en un
  schéma avant de lire le code.
statut: a-tester
fait:
- Transforme n'importe quel repo GitHub en diagramme d'architecture interactif (Mermaid) ou en vidéo d'une minute
- Chaque composant renvoie vers le fichier ou dossier correspondant
- Serveur MCP distant sans clé ni compte (https://gitdiagram.com/mcp), repos privés via token GitHub sur le site
installer:
- copilot mcp add --transport http gitdiagram https://gitdiagram.com/mcp
- claude plugin marketplace add ahmedkhaleel2004/gitdiagram
- claude plugin install gitdiagram@gitdiagram
domaines:
- architecture
- mcp
situations:
- comprendre
comment: |-
  Sans rien installer : remplacer « hub » par « diagram » dans l'URL du repo
  (github.com/owner/repo → gitdiagram.com/owner/repo).
  Version Markdown pour un agent : gitdiagram.com/owner/repo.md
  Vidéo : gitdiagram.com/owner/repo/video
  Dans Claude Code : /gitdiagram
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/ahmedkhaleel2004/gitdiagram
  createur: ahmedkhaleel2004
- type: autre
  url: https://gitdiagram.com
ajoute_le: 2026-11-19
---
