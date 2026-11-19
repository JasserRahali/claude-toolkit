---
nom: Andrej Karpathy Skills (CLAUDE.md)
type: plugin
quand: 'Quand Claude en fait trop : il sur-complique, modifie du code non demandé
  ou suppose au lieu de demander.'
statut: a-tester
fait:
- Un CLAUDE.md tiré des remarques de Karpathy sur les erreurs des LLM qui codent
- Pousse Claude à réfléchir avant de coder, faire simple et rester ciblé
- S'installe en plugin ou se colle dans le CLAUDE.md d'un projet
installer:
- /plugin marketplace add multica-ai/andrej-karpathy-skills
- /plugin install andrej-karpathy-skills@karpathy-skills
domaines:
- claude-code
- bonnes-pratiques
situations:
- feature
- review
comment: |-
  Pour un seul projet, ajouter à son CLAUDE.md :
  curl https://raw.githubusercontent.com/multica-ai/andrej-karpathy-skills/main/CLAUDE.md >> CLAUDE.md
  Lire le fichier d'abord : il est court et se combine avec mes règles.
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/multica-ai/andrej-karpathy-skills
  createur: multica-ai
ajoute_le: 2026-11-19
---
