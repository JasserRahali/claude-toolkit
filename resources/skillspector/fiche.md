---
nom: SkillSpector
type: outil
quand: Avant d'installer un skill, un plugin ou un MCP trouvé en ligne, pour vérifier
  qu'il n'est pas malveillant.
statut: a-tester
fait:
- Scanner de sécurité de NVIDIA pour skills Claude Code, Codex et MCP
- Détecte injection de prompt, vol de données, code dangereux, dépendances à risque
- Mode sans IA (--no-llm) gratuit, ou analyse approfondie avec une clé Anthropic
installer:
- uv tool install --python 3.13 git+https://github.com/NVIDIA/skillspector.git
domaines:
- securite
- skills
situations:
- review
- creer
comment: |-
  Cloner le skill à tester, puis : skillspector scan ./le-skill/ --no-llm
  Analyse plus fine : export ANTHROPIC_API_KEY=... puis skillspector scan ./le-skill/
  À faire avant chaque ajout venant d'un inconnu (ex. listes awesome).
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/NVIDIA/SkillSpector
  createur: NVIDIA
- type: autre
  url: https://docs.nvidia.com/skills/scanning-agent-skills
ajoute_le: 2026-11-19
---
