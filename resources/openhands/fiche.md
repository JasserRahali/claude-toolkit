---
nom: OpenHands
type: outil
quand: Quand je veux confier une tâche de dev complète à un agent autonome et suivre
  plusieurs agents (OpenHands, Claude Code, Codex…) depuis une seule interface.
statut: a-tester
fait:
- 'Agent Canvas : une interface pour lancer et suivre des agents de code en parallèle'
- Agents en local, en Docker, sur une VM ou dans le cloud OpenHands
- Automatisations déclenchées par Slack, GitHub, Linear ou un horaire
installer:
- npm install -g @openhands/agent-canvas
domaines:
- agents
- automatisation
situations:
- feature
comment: |-
  Lancer Agent Canvas, choisir le backend local, puis l'agent (Claude Code est supporté).
  Préférer Docker pour isoler l'agent de ma machine.
  Le cloud OpenHands est payant, le local suffit.
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/OpenHands/OpenHands
  createur: OpenHands
- type: autre
  url: https://openhands.dev
ajoute_le: 2026-11-19
---
