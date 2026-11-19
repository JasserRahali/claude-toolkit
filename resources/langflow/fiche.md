---
nom: Langflow
type: outil
quand: Quand je veux construire un agent ou un workflow d'IA en glissant des blocs,
  sans tout coder, puis l'exposer en API.
statut: a-tester
fait:
- 'Éditeur visuel de flows d''IA : modèles, outils, RAG, agents reliés par des blocs'
- Chaque flow devient une API ou un serveur MCP utilisable par Claude
- Tourne en local (Python) ou en Docker, open source MIT
installer:
- uv pip install langflow -U
- uv run langflow run
domaines:
- agents
- workflow
- no-code
situations:
- creer
- brancher
comment: |-
  Ouvrir http://localhost:7860, partir d'un template (ex. « Simple Agent »).
  Ajouter ses clés API dans les blocs modèles.
  Docker : docker run -p 7860:7860 langflowai/langflow:latest
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/langflow-ai/langflow
  createur: langflow-ai
- type: autre
  url: https://www.langflow.org
ajoute_le: 2026-11-19
---
