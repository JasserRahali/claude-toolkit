---
nom: SkillUi
type: skill
quand: Frontend-area
statut: a-tester
installer:
- npm install -g skillui
situations:
- frontend-area
meilleur:
- frontend-area
comment: |-
  # 1. Extraire le design system d'une URL
  skillui --url https://notion.so
  # 2. Ouvrir le dossier généré dans Claude Code
  cd notion-design && claude
  # 3. Demander l'interface
  "Build me a landing page that matches this design system"
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/amaancoderx/npxskillui
  createur: amaancoderx
ajoute_le: 2026-10-24
maj_le: 2026-10-24
---
