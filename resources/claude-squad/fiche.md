---
nom: Claude Squad
type: outil
quand: Quand je veux faire travailler plusieurs Claude Code (ou Codex, OpenCode…)
  en parallèle sur des tâches différentes sans qu'ils se marchent dessus.
statut: a-tester
fait:
- Gère plusieurs agents de terminal dans une seule interface (tmux)
- Chaque agent travaille dans son propre git worktree, donc sa propre branche
- Revoir puis valider ou pousser le travail de chaque agent
installer:
- brew install claude-squad
domaines:
- agents
- parallele
- git
situations:
- feature
comment: |-
  Dans un repo git : cs
  n = nouvelle session, entrée = s'y attacher, ctrl-q = revenir à la liste.
  Nécessite tmux et gh installés. Licence AGPL.
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/smtg-ai/claude-squad
  createur: smtg-ai
- type: autre
  url: https://smtg-ai.github.io/claude-squad/
ajoute_le: 2026-11-19
---
