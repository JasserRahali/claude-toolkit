# Règles pour les agents

- La spec et les plans sont dans `docs/superpowers/` (`specs/` et `plans/`). Les lire avant de modifier quoi que ce soit.
- Tests : `.venv/bin/pytest -q` doit passer avant tout commit. Écrire le test d'abord (TDD).
- GitHub : compte perso **`JasserRahali`** uniquement, jamais le compte pro. Repo privé `JasserRahali/claude-toolkit`.
  Les commits portent le trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.
- Les fiches (`resources/<id>/fiche.md`) sont la source de vérité : pas de base de données, le catalogue est relu depuis
  le disque. Une fiche cassée est ignorée et signalée par `toolkit check`.
- Pas d'IA côté serveur (site, VPS). L'IA n'intervient que sur le Mac, via les skills du plugin.
- Aucun HTML venant d'une fiche n'est interprété. Ne jamais commiter de secret.
- Hébergement en continu sur `toolkit.jasser.fr` (VPS, Docker, Cloudflare Access) : voir `deploy/README.md`. Le
  conteneur commite et pousse sous l'identité git `Toolkit <rahali.jasser@gmail.com>`, pas celle de l'agent.
- Réponses et textes d'interface en français.
