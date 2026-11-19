---
nom: Lemo-Opuscar
type: plugin
quand: Quand je veux faire un court film (explainer, lancement, reel) dans un vrai
  style visuel, fabriqué entièrement en code par l'agent.
statut: a-tester
fait:
- 99 styles de film prêts (aquarelle, néon, newsreel, manga, data viz…), chacun avec son STYLE.md et une démo
- L'agent réalise tout en code (canvas/WebGL rendu image par image, musique, voix off), sans modèle vidéo
- Permet de créer ses propres styles (couleurs de marque, logo, personnages), gardés dans ~/lemo-my-styles
installer:
- claude plugin marketplace add lemomo-ai/lemo-opuscar
- claude plugin install lemo-opuscar@lemolab
domaines:
- video
- animation
situations:
- video-edit
meilleur:
- video-edit
comment: |-
  /effort high, puis : « Fais un film de 45 s dans le style watercolor sur … »
  /lemo-opuscar:lemo-opuscar   (assistant guidé : style de la galerie ou le mien)
  Galerie des styles : https://lemomo-ai.github.io/lemo-opuscar/
  Prérequis : Node 20+, ffmpeg 7+, Python 3.11+. Un film = 30 à 60 min et beaucoup de tokens.
  Licence : docs en CC BY-NC (pas d'usage commercial sans vérifier).
favori: false
origine: trouve
source:
- type: github
  url: https://github.com/lemomo-ai/lemo-opuscar
  createur: lemomo-ai
ajoute_le: 2026-11-19
---
