---
nom: FreeLLMAPI
type: outil
quand: Quand je veux faire tourner mes agents ou mes scripts sur des modèles gratuits
  au lieu de payer des tokens, pour expérimenter.
statut: a-tester
fait:
- Proxy local compatible OpenAI qui cumule les offres gratuites de 87 fournisseurs (Google, Groq, Mistral, OpenRouter…)
- Choisit le modèle, bascule sur le suivant quand un quota est atteint, clés chiffrées
- Se branche sur Claude Code, Codex, Cursor, Aider, OpenCode… en une commande
installer:
- curl -fsSL https://freellmapi.co/install.sh | bash
domaines:
- llm
- tokens
situations:
- tokens
meilleur:
- tokens
comment: |-
  Docker requis. Lire le script avant : https://freellmapi.co/install.sh
  1. Ouvrir http://localhost:3001, ajouter ses clés gratuites (page Keys)
  2. Copier la clé unifiée en haut de la page Keys
  3. npx freellmapi setup-claude --url http://localhost:3001 --api-key <clé-unifiée>
  ⚠️ Expérimentation perso seulement : pas de modèles de pointe, latence variable,
  et les conditions de chaque fournisseur s'appliquent toujours.
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/tashfeenahmed/freellmapi
  createur: tashfeenahmed
- type: autre
  url: https://freellmapi.co
ajoute_le: 2026-11-19
---
