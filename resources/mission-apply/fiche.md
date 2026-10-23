---
nom: mission-apply
type: skill
quand: 'Build a complete, tailored application kit for one freelance / portage mission
  in minutes: reordered dossier de compétences, a 5-line message to the recruiter,
  a one-page "30 premiers jours" note…'
statut: garde
fait:
- CV adapté + message recruteur + prépa entretien.
domaines:
- freelance
- candidature
- mission
situations:
- mission
comment: 'Dis : « prépare ma candidature »'
favori: false
origine: trouve
source:
- type: autre
  url: /Users/j.rahali/.claude/skills/mission-apply/SKILL.md
note: 'Déjà installé : /Users/j.rahali/.claude/skills/mission-apply/SKILL.md'
ajoute_le: 2026-10-22
---

Most candidates send the same CV to every ad. This skill sends one that reads
like it was written for this client, fast, using only true facts.

## Before you write

1. Read `~/.claude/missions/cv.md`. It is the only source of facts. If it is
   still the empty template, stop and ask the user to fill at least their last
   two experiences. Do not write a kit from nothing.
2. Read `~/.claude/missions/profile.json` for TJM and availability.
3. You need the ad. If the user gives a Mission Radar number (`/mission-apply 123`,
   "mission 123", or an `app.jasser.fr/missions/123` link), fetch the ad yourself
   from the server, read-only:
   `ssh jr-app 'cd /srv/radar && docker compose exec -T app python3 -m radar show 123'`
   (it prints title, company, TJM, location, score, the source URL and the full
   text). If ssh fails, ask the user to paste the ad instead.
   If `/mission-match` ran in this session, reuse its 3 key points. Otherwise
   extract them: the 3 requirements the client cares about most.

## Produce four blocks, in this order

**1. Dossier de compétences (tailored)**
- Title line rewritten with the ad's exact wording of the role.
- A 3-line summary that answers the 3 key points, each backed by a real
  experience from cv.md.
- Skills reordered: the ad's technologies first, in the ad's spelling.
- Experiences: keep all, but put first the bullets that match the ad. Rephrase
  with the ad's keywords only when the fact is identical.
- Write it to `~/.claude/missions/kits/{date}-{slug}/dossier.md`.

**2. Message au recruteur (5 lines max)**
- Line 1: the mission title and that you are available on {date}.
- Lines 2-4: the 3 key points, one real proof each, with a number when cv.md
  has one.
- Line 5: TJM and a concrete next step ("dispo pour un call aujourd'hui
  17h-19h").
- No "je me permets", no "passionné", no "n'hésitez pas".

**3. Note "Mes 30 premiers jours" (one page)**
What you would do in week 1, weeks 2-3, week 4, deduced from the ad's
context. Offer it as an attachment or to bring to the interview. This is the
differentiator: almost nobody sends one.

**4. Prépa entretien**
- 8 likely technical questions from the ad's stack, each with the real
  experience from cv.md to use in the answer (STAR, 3 lines).
- 3 smart questions to ask the client.
- The answer to "pourquoi vous ?" in 3 sentences.

Write blocks 2-4 to the same kit folder (`message.md`, `30-jours.md`,
`entretien.md`).

## Output

Show the message (block 2) in full, since it is what goes out first, then
list the files written:

```
KIT PRÊT  ·  {titre}  ·  match {score}/100
  dossier.md      compétences réordonnées, 3 points clés couverts
  message.md      5 lignes
  30-jours.md     1 page
  entretien.md    8 questions + 3 à poser
Manque dans ton CV : {ce que l'annonce demande et que cv.md ne prouve pas}
```

Update the line in `~/.claude/missions/pipeline.md` to status `kit prêt`.
Remind the user to follow up at D+3 if there is no answer.

## Rules

- **Never invent** an experience, a client, a number, a certification or a
  skill. If the ad requires something cv.md does not show, list it under
  "Manque dans ton CV". Do not cover it up.
- Never send anything. The user sends.
- French by default; English if the ad is in English.
