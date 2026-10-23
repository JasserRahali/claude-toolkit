"""Ligne de commande : toolkit search | show | check | import-installed | guides | serve."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path

from claude_toolkit.catalog import Catalog
from claude_toolkit.depot import Depot
from claude_toolkit.fiche import Fiche, FicheError
from claude_toolkit.guides import completer_guides
from claude_toolkit.importer import importer_installes
from claude_toolkit.search import hits_json, search
from claude_toolkit.situations import charger_situations, situations_inconnues

DOSSIERS_PAR_DEFAUT = ("~/.claude/skills", "~/.copilot/skills", "~/.copilot/installed-plugins")


class RacineError(Exception):
    pass


def _existante(chemin: str, origine: str) -> Path:
    racine = Path(chemin).expanduser()
    if not racine.is_dir():
        raise RacineError(f"Racine introuvable ({origine}) : {racine}")
    return racine


def trouver_racine(arg: str | None) -> Path:
    if arg:
        return _existante(arg, "--root")
    if os.environ.get("TOOLKIT_ROOT"):
        return _existante(os.environ["TOOLKIT_ROOT"], "TOOLKIT_ROOT")
    courant = Path.cwd().resolve()
    for d in (courant, *courant.parents):
        if (d / "resources").is_dir() or (d / ".claude-plugin" / "plugin.json").is_file():
            return d
    raise RacineError(
        "Aucune racine de toolkit trouvée : lancez la commande dans le repo, "
        "ou utilisez --root ou TOOLKIT_ROOT."
    )


def _entier_positif(texte: str) -> int:
    try:
        valeur = int(texte)
    except ValueError:
        valeur = 0
    if valeur < 1:
        raise argparse.ArgumentTypeError(f"entier positif attendu, reçu : {texte}")
    return valeur


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, default=str)


def _cmd_search(args, cat: Catalog) -> int:
    hits = search(
        cat.fiches,
        args.requete,
        types=set(args.type) or None,
        domaines=set(args.domaine) or None,
        statuts=set(args.statut) or None,
    )[: args.n]
    if args.json:
        print(_json(hits_json(hits, cat)))
    elif not hits:
        print("Aucun résultat")
    else:
        for h in hits:
            etoile = " ⭐" if h.fiche.favori else ""
            print(f"[{h.fiche.type.upper()}] {h.fiche.id} — {h.fiche.quand}{etoile}")
    return 0


def _texte_fiche(f: Fiche) -> str:
    lignes = [f"{f.nom} [{f.type}] ({f.statut})", "", "🎯 Utilise-le quand…", f"  {f.quand}"]
    if f.fait:
        lignes += ["", "Ce que ça fait", *(f"  - {p}" for p in f.fait)]
    if f.installer:
        lignes += ["", "Installer", *(f"  $ {c}" for c in f.installer)]
    if f.note:
        lignes += ["", f"Note : {f.note}"]
    if f.corps.strip():
        lignes += ["", f.corps.strip()]
    return "\n".join(lignes)


def _cmd_show(args, cat: Catalog) -> int:
    f = cat.get(args.id)
    if f is None:
        print(f"Fiche inconnue : {args.id}")
        return 1
    print(_json(asdict(f)) if args.json else _texte_fiche(f))
    return 0


def _cmd_check(args, cat: Catalog) -> int:
    for chemin, message in cat.erreurs:
        print(f"{chemin}: {message}")
    try:
        situations = charger_situations(cat.root)
    except FicheError as e:
        print(str(e))
        return 1
    inconnues = situations_inconnues(cat.fiches, situations)
    for fiche_id, situation_id in inconnues:
        print(f"{fiche_id}: situation inconnue « {situation_id} »")
    if cat.erreurs or inconnues:
        return 1
    print(f"✅ {len(cat.fiches)} fiches valides")
    return 0


def _cmd_import(args, cat: Catalog) -> int:
    dossiers = [Path(d).expanduser() for d in (args.dir or DOSSIERS_PAR_DEFAUT)]
    ignores: list[str] = []
    crees = importer_installes(dossiers, cat.root / "resources", date.today(), ignores=ignores)
    for id in crees:
        print(id)
    for ligne in ignores:
        print(f"Ignoré : {ligne}")
    print(f"{len(crees)} fiche(s) créée(s), {len(ignores)} ignoré(s)")
    return 0


def _cmd_guides(args, cat: Catalog) -> int:
    ids = completer_guides(cat, simuler=args.dry_run)
    for id in ids:
        print(id)
    verbe = "à compléter" if args.dry_run else "complété(s)"
    print(f"{len(ids)} guide(s) {verbe} depuis les SKILL.md installés")
    return 0


def _cmd_serve(args, cat: Catalog) -> int:
    import uvicorn

    from claude_toolkit.web.app import create_app

    data_dir = Path(os.environ.get("TOOLKIT_DATA", cat.root / "data"))
    app = create_app(cat.root, depot=Depot.depuis_env(cat.root), data_dir=data_dir)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    # --root est accepté avant et après la sous-commande (ex. `toolkit serve --root /data/repo`),
    # utile pour fixer une commande de conteneur sans se soucier de l'ordre des options. Le parent
    # des sous-commandes utilise SUPPRESS pour ne pas écraser une valeur donnée avant la sous-commande.
    sous_commande_racine = argparse.ArgumentParser(add_help=False)
    sous_commande_racine.add_argument("--root", default=argparse.SUPPRESS)

    p = argparse.ArgumentParser(prog="toolkit", description="Ma boîte à outils Claude")
    p.add_argument("--root", help="racine du repo (sinon TOOLKIT_ROOT, sinon auto-détection)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="chercher une fiche", parents=[sous_commande_racine])
    s.add_argument("requete")
    s.add_argument("--type", action="append", default=[])
    s.add_argument("--domaine", action="append", default=[])
    s.add_argument("--statut", action="append", default=[])
    s.add_argument("--json", action="store_true")
    s.add_argument("-n", type=_entier_positif, default=10)
    s.set_defaults(fn=_cmd_search)

    sh = sub.add_parser("show", help="afficher une fiche", parents=[sous_commande_racine])
    sh.add_argument("id")
    sh.add_argument("--json", action="store_true")
    sh.set_defaults(fn=_cmd_show)

    sub.add_parser("check", help="valider toutes les fiches", parents=[sous_commande_racine]).set_defaults(
        fn=_cmd_check
    )

    im = sub.add_parser(
        "import-installed", help="créer des fiches pour les skills déjà installés", parents=[sous_commande_racine]
    )
    im.add_argument("--dir", action="append")
    im.set_defaults(fn=_cmd_import)

    gu = sub.add_parser(
        "guides", help="remplir la documentation vide depuis les SKILL.md installés", parents=[sous_commande_racine]
    )
    gu.add_argument("--dry-run", action="store_true", help="lister sans rien écrire")
    gu.set_defaults(fn=_cmd_guides)

    sv = sub.add_parser("serve", help="lancer le site local", parents=[sous_commande_racine])
    sv.add_argument("--port", type=int, default=8080)
    sv.add_argument("--host", default="127.0.0.1")
    sv.set_defaults(fn=_cmd_serve)

    args = p.parse_args(argv)
    try:
        racine = trouver_racine(args.root)
    except RacineError as e:
        print(e, file=sys.stderr)
        return 1
    return args.fn(args, Catalog.load(racine))


if __name__ == "__main__":
    sys.exit(main())
