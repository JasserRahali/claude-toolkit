---
nom: dossier-esn
type: skill
quand: Interview the user to turn their real career into a fact-checked cv.md, then
  produce an ESN-format "dossier de compétences" master plus LinkedIn, Free-Work and
  Malt profile texts tuned to what the…
statut: garde
fait:
- Ton dossier de compétences au format ESN.
domaines:
- freelance
- cv
- candidature
situations:
- mission
comment: 'Dis : « remplis mon dossier de compétences »'
favori: false
origine: trouve
source:
- type: autre
  url: /Users/j.rahali/.claude/skills/dossier-esn/SKILL.md
note: 'Déjà installé : /Users/j.rahali/.claude/skills/dossier-esn/SKILL.md'
ajoute_le: 2026-10-22
---

An ESN recruiter spends about 30 seconds on a dossier before deciding to call.
They look for four things, in this order: the job title matches, the years on
the core stack, recognizable sectors or clients, and numbers that prove level.
This skill gets those out of the user's head and onto the page, using only
true facts.

## Files

- `~/.claude/missions/cv.md`: the single source of facts. This skill fills it.
- `~/.claude/missions/profile.json`: criteria (stack, TJM, zone). Fill
  `seniority_years` and `nice_to_have` from the interview.
- Outputs go in `~/.claude/missions/`: `dossier-master.md`, `profils.md`.
- `portage-checklist.md` in this folder: how to choose the portage company.

## Step 1: market evidence first

If `~/IdeaProjects/mission-radar` exists, run `python3 -m radar stats` from that
folder. Note the skills that co-occur most with Java in the user's zone, the
dominant sectors and the TJM quartiles. These decide which true facts go first
and which keywords go in the title. Say which numbers you used.

## Step 2: the interview (batched, one experience at a time)

Never ask twenty questions at once. Start with identity in one message:
full name or initials, years of Java, years in total, languages, certifications,
availability (truthful wording, see below).

Then, for each experience from the most recent, ask ONE batched message:

1. Company or client, sector, dates, and whether it was via an ESN.
2. Team size and your role in it (dev, lead, référent technique...).
3. The context in one sentence: what the application does, for whom, how big.
4. The stack actually used (versions if known: Java 8/11/17/21, Spring Boot 2/3).
5. Two or three things you built, fixed or improved, each with a number:
   volume (requests/day, users, data size), performance gain, delay saved,
   incidents reduced, migration size, people mentored.

If the user does not know a number, ask for an order of magnitude they can
defend in an interview ("about 2 million transactions/day"). If they cannot
defend it, it does not go in. Never invent a number, a client, a version or a
certification, even as a placeholder. Leave `{{à compléter}}` and list it.

Stop after 3 to 4 experiences in detail; older ones get one line each.

## Step 3: write cv.md

Rewrite `~/.claude/missions/cv.md` keeping its section structure, filled with
the interview answers in plain facts. Show the diff summary and ask "c'est
exact ?" before moving on. Update `profile.json` (`seniority_years`,
`nice_to_have` = the user's real secondary skills that the market data ranks
highest).

## Step 4: dossier-master.md (ESN format)

ESN reformat every dossier into their own template, so make it easy to copy:
plain Markdown, no columns, no photo, no graphics.

```
{INITIALES}  ·  Développeur Java / Spring Boot senior  ·  {N} ans
Disponibilité : {wording vrai}  ·  Paris / IDF ou full remote  ·  Portage salarial

SYNTHÈSE (4 lignes max: niveau, spécialité, secteurs, ce que tu apportes)

COMPÉTENCES TECHNIQUES
Langages      Java 17 (8 ans), ...         <- years per skill, most demanded first
Frameworks    Spring Boot 3, Spring Batch, Hibernate/JPA, ...
Messaging     Kafka, ...
Cloud/DevOps  Docker, Kubernetes, GitLab CI, ...
Bases         PostgreSQL, Oracle, ...
Méthodes      Scrum, TDD, revue de code, ...

SECTEURS      Banque (3 ans), Assurance, ...

EXPÉRIENCES (anti-chronologique)
{Client ou "Grande banque française"} · {Rôle} · {mm/aaaa – mm/aaaa}
Contexte : une phrase.
Réalisations :
- verbe d'action + quoi + chiffre
Environnement : Java 17, Spring Boot 3, Kafka, ...

FORMATION · CERTIFICATIONS · LANGUES
```

Rules: the title must contain the exact words recruiters search
("Développeur Java", "Spring Boot", "senior"). Every achievement starts with a
verb and contains a number. Anonymize a client only if the user asks to.

## Step 5: profils.md

Write, from the same facts:

- **LinkedIn**: headline (max 220 characters, keywords first, "Freelance" and
  "Disponible {date}" in it), the "Infos" section (5 short paragraphs), the
  "Open to work" job titles, and the 10 skills to pin, in market order.
- **Free-Work**: profile title, summary, skills list, TJM field, availability.
- **Malt**: title, description, and the first 3 keywords.
- **Le pitch de 30 secondes** for the first phone call with an ESN.
- **La réponse à "c'est votre première mission en freelance ?"**: honest,
  turned into a strength (years of delivery inside teams like theirs, chosen
  portage for a clean, fast start, no structure to set up).

## Availability wording

Never write "disponible immédiatement" if the user is under notice. Use what
is true, for example: "Disponible sous 1 mois (départ anticipé en cours de
négociation), au plus tard le {date de fin de préavis}". A recruiter who finds
out later drops the candidate; one who knows early plans around it.

## Finish

Print:

```
DOSSIER READY
cv.md:            {n} expériences, {n} réalisations chiffrées
dossier-master:   ~/.claude/missions/dossier-master.md
profils:          LinkedIn · Free-Work · Malt · pitch · réponse 1re mission
à compléter:      {liste des {{à compléter}} restants, ou "rien"}
next:             lis portage-checklist.md, puis /mission-match sur une annonce du radar
```
