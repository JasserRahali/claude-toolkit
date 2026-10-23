---
nom: mission-match
type: skill
quand: Score a freelance / portage salarial mission ad against the user's profile
  (Java/Spring senior, TJM, Paris or full remote) and say GO, A VOIR or PASSER in
  seconds.
statut: garde
fait:
- 'Colle une annonce : GO, À VOIR ou PASSER en 10 secondes.'
domaines:
- freelance
- mission
- scoring
situations:
- mission
meilleur:
- mission
comment: Colle l'annonce et dis « score-la »
favori: false
origine: trouve
source:
- type: autre
  url: /Users/j.rahali/.claude/skills/mission-match/SKILL.md
note: 'Déjà installé : /Users/j.rahali/.claude/skills/mission-match/SKILL.md'
ajoute_le: 2026-10-22
---

Speed wins missions. This skill turns a pasted ad into a decision in under a
minute, so the user only spends time on the ones worth applying to.

## Before you score

1. Read `~/.claude/missions/profile.json`. If `seniority_years` is null or
   `nice_to_have` is empty, say so once and suggest filling them, then continue.
2. If the user pasted no ad, ask for it. Nothing else.

## Steps

1. **Extract** the ad into this JSON, written to a temp file. Use `null` for
   anything the ad does not say. Never guess a TJM, a location or a duration.

```json
{
  "title": "", "stack": [], "tjm_min": null, "tjm_max": null,
  "location": null, "remote": "full|partial|none|null",
  "onsite_days_per_week": null, "seniority_years_required": null,
  "duration_months": null, "intermediaries": null, "red_flags": []
}
```

   - `stack`: lowercase, as written ("spring boot", "kafka").
   - `intermediaries`: count the companies between the user and the end
     client (portage company excluded). "Pour notre client, une ESN…" posted
     by a recruitment firm = 2.
   - `red_flags`, only real ones: TJM "selon profil" with no range, "démarrage
     ASAP" posted more than 3 weeks ago, vague mission with no client sector,
     "rang 2/3", asks for the CV in Word only and no description.

2. **Score** it. Do not compute the score yourself:

```bash
python3 ~/.claude/skills/mission-match/score.py /tmp/mission.json
```

3. **Find the angle.** From the ad, pick the 3 requirements the client cares
   about most (the ones repeated, listed first, or marked "impératif"). These
   are what the application must answer.

## Output

```
MATCH  82/100  ·  GO: postuler dans l'heure
  (score.py breakdown)

3 points clés du client
  1. ...
  2. ...
  3. ...

À demander au recruteur : TJM exact / client final / nb jours sur site
```

Then ask: **"Je prépare le kit de candidature ? (/mission-apply)"**

If several ads were pasted, score each one and print a ranked table first.

## Log

On every score, append one line to `~/.claude/missions/pipeline.md`
(create it with a header if missing):

```
| date | titre | source | score | verdict | statut |
```

Status starts at `analysée`.

## Rules

- Never invent missing fields. Unknown = null = "à demander".
- Never contact anyone, never apply on the user's behalf.
- One ad, one verdict. No long essay.
