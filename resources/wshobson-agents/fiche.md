---
nom: Claude Code Workflows (wshobson/agents)
type: plugin
quand: Quand je veux des agents et skills spécialisés par métier (Python, sécurité,
  frontend, infra…) à installer à la carte.
statut: a-tester
fait:
- 'Grande marketplace de plugins : agents, skills et commandes par domaine'
- On n'installe que le plugin du domaine voulu, pour garder un contexte léger
- Même contenu adapté à Claude Code, Codex, Cursor, Copilot…
installer:
- /plugin marketplace add wshobson/agents
domaines:
- agents
- skills
- claude-code
situations:
- feature
- creer
comment: |-
  Lister les plugins : /plugin, puis en installer un, ex. :
  /plugin install python-development@claude-code-workflows
  Un seul skill : npx skills add wshobson/agents --skill python-testing-patterns
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/wshobson/agents
  createur: wshobson
ajoute_le: 2026-11-19
---
