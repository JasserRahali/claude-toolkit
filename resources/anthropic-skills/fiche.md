---
nom: anthropics/skills
type: plugin
quand: Quand je veux m'inspirer de skills officiels ou installer les skills de documents
  (PDF, docx, pptx, xlsx) dans Claude Code.
statut: a-tester
fait:
- 'Dépôt public d''Anthropic : skills d''exemple (création, technique, entreprise)
  et skills de documents'
- Se branche comme marketplace de plugins Claude Code
- Contient la spec Agent Skills et un modèle de skill
installer:
- /plugin marketplace add anthropics/skills
- /plugin install document-skills@anthropic-agent-skills
- /plugin install example-skills@anthropic-agent-skills
domaines:
- skills
- claude-code
- documents
situations:
- creer
comment: Pour t'inspirer
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/anthropics/skills
  createur: anthropics
ajoute_le: 2026-10-23
maj_le: 2026-11-21
---
