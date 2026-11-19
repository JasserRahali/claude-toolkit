---
nom: PlugKit
type: mcp
quand: Quand je veux que Claude publie, programme mes Reels et gère mes commentaires
  et DM Instagram à ma place.
statut: a-tester
fait:
- Connecteur MCP entre Claude/ChatGPT et Instagram, TikTok, YouTube, LinkedIn (API officielle Meta, sans mot de passe)
- Publie et programme, lit et répond aux commentaires et DM, envoie un lien en DM sur mot-clé avec relance
- Lit les statistiques ; montage de Reel depuis une vidéo brute (Reel Studio, bêta, payé en crédits)
installer:
- claude mcp add -t http plugkit https://api.plugkit.co/mcp
domaines:
- instagram
- mcp
situations:
- insta
- brancher
comment: |-
  Outil payant (abonnement). Compte Instagram pro (Créateur ou Business) requis.
  Claude app : Paramètres → Connecteurs → Connecteur personnalisé → https://api.plugkit.co/mcp
  Vérifier : « Quels comptes PlugKit j'ai ? »
  Exemples :
  « Lis les commentaires de mon dernier Reel et propose une réponse courte pour chacun. Ne publie rien sans mon accord. »
  « Quand quelqu'un commente GUIDE sous mon prochain Reel, envoie-lui ce lien en DM : … »
  Toujours relire avant publication ou envoi. Un seul outil d'auto-DM par mot-clé (pas en double avec ManyChat).
  Le PDF joint contient les 10 prompts et le prompt « cinq Claude » (audit du compte).
fichiers:
- plugkit.pdf
favori: false
origine: trouve
source:
- type: autre
  url: https://www.plugkit.co
  createur: PlugKit
- type: reel
  url: https://www.instagram.com/damien.mapt/
  createur: damien.mapt
ajoute_le: 2026-11-19
---
