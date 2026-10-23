"""Site Toolkit v2 : FastAPI + Jinja2, rendu serveur en style B (situations, FR/EN, clair/sombre)."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from fastapi import FastAPI, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt

from claude_toolkit.catalog import Catalog
from claude_toolkit.search import hits_json, normaliser, search
from claude_toolkit.situations import charger_situations, grouper
from claude_toolkit.web import i18n

HERE = Path(__file__).parent
EXTENSIONS_INLINE = {"pdf", "txt", "md", "png", "jpg", "jpeg", "webp", "gif"}
ICONES_SOURCE = {"reel": "📹", "github": "🔗", "article": "🔗", "youtube": "▶️", "pdf": "📄", "autre": "🔗"}
LIBELLES_SOURCE = {"reel": "reel", "github": "GitHub", "article": "article", "youtube": "YouTube", "pdf": "PDF", "autre": "lien"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _date_fr(d) -> str:
    return f"{d.day} {MOIS[d.month - 1]} {d.year}" if d else ""


def _url_sure(url: str) -> bool:
    return urlparse(url).scheme in ("http", "https")


def _lang(request: Request) -> str:
    valeur = request.cookies.get("tk-lang", "")
    return valeur if valeur in i18n.LANGUES else "fr"


def _theme(request: Request) -> str:
    valeur = request.cookies.get("tk-theme", "")
    return valeur if valeur in ("dark", "light") else "dark"


def _signature(root: Path) -> tuple:
    sig = []
    situations = root / "situations.yaml"
    try:
        sig.append(("situations.yaml", situations.stat().st_mtime_ns))
    except FileNotFoundError:
        pass
    resources = root / "resources"
    if resources.is_dir():
        for p in sorted(resources.glob("*/fiche.md")):
            try:
                sig.append((p.parent.name, p.stat().st_mtime_ns))
            except FileNotFoundError:
                continue
    return tuple(sig)


def create_app(root: Path, *, depot: Any | None = None, data_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="Toolkit", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.root = root
    app.state.depot = depot
    app.state.data_dir = data_dir
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    templates.env.filters["date_fr"] = _date_fr
    md = MarkdownIt("commonmark", {"html": False})
    etat: dict = {"sig": None, "cat": None, "sit": None}

    def catalogue() -> Catalog:
        if depot is not None:
            depot.rafraichir()
        sig = _signature(root)
        if etat["cat"] is None or sig != etat["sig"]:
            etat["cat"] = Catalog.load(root)
            etat["sit"] = charger_situations(root)
            etat["sig"] = sig
        return etat["cat"]

    def contexte(request: Request, cat: Catalog) -> dict:
        lang = _lang(request)
        return {
            "lang": lang,
            "theme": _theme(request),
            "t": lambda cle: i18n.t(cle, lang),
            "nb_a_completer": sum(1 for f in cat.fiches if f.statut == "a-completer"),
        }

    @app.get("/", response_class=HTMLResponse)
    def accueil(request: Request):
        cat = catalogue()
        groupes = grouper(cat.fiches, etat["sit"])
        ctx = contexte(request, cat) | {"groupes": groupes, "nb_outils": sum(g.nb for g in groupes)}
        return templates.TemplateResponse(request, "accueil.html", ctx)

    @app.get("/s/{sid}", response_class=HTMLResponse)
    def situation(request: Request, sid: str):
        cat = catalogue()
        groupe = next((g for g in grouper(cat.fiches, etat["sit"]) if g.situation.id == sid), None)
        if groupe is None:
            return HTMLResponse("Situation introuvable", status_code=404)
        ctx = contexte(request, cat) | {"groupe": groupe}
        return templates.TemplateResponse(request, "situation.html", ctx)

    @app.get("/chercher", response_class=HTMLResponse)
    def chercher(request: Request, q: str = ""):
        cat = catalogue()
        fiches = [h.fiche for h in search(cat.fiches, q)] if q.strip() else []
        mots = [m for m in normaliser(q).split() if len(m) >= 3]
        situations = [
            s
            for s in etat["sit"]
            if any(mot in normaliser(f"{s.titre['fr']} {s.titre['en']}") for mot in mots)
        ]
        ctx = contexte(request, cat) | {"q": q, "fiches": fiches, "situations": situations}
        return templates.TemplateResponse(request, "chercher.html", ctx)

    @app.get("/apprendre", response_class=HTMLResponse)
    def apprendre(request: Request):
        cat = catalogue()
        ctx = contexte(request, cat) | {"tutos": i18n.TUTOS}
        return templates.TemplateResponse(request, "apprendre.html", ctx)

    @app.get("/r/{id}", response_class=HTMLResponse)
    def fiche(request: Request, id: str):
        cat = catalogue()
        f = cat.get(id)
        if f is None:
            return HTMLResponse("Fiche introuvable", status_code=404)
        sources = [
            {
                "icone": ICONES_SOURCE.get(s.type, "🔗"),
                "libelle": LIBELLES_SOURCE.get(s.type, "lien"),
                "url": s.url,
                "sure": _url_sure(s.url),
                "createur": s.createur,
                "date": _date_fr(s.date),
            }
            for s in f.source
        ]
        ctx = contexte(request, cat) | {
            "f": f,
            "sources": sources,
            "corps_html": md.render(f.corps) if f.corps.strip() else "",
        }
        return templates.TemplateResponse(request, "fiche.html", ctx)

    @app.get("/r/{id}/fichiers/{nom:path}")
    def fichier(id: str, nom: str):
        cat = catalogue()
        f = cat.get(id)
        if f is None or nom not in f.fichiers:
            return HTMLResponse("Introuvable", status_code=404)
        dossier = cat.dossier(id).resolve()
        chemin = (dossier / nom).resolve()
        if not chemin.is_relative_to(dossier) or not chemin.is_file():
            return HTMLResponse("Introuvable", status_code=404)
        entetes = {"X-Content-Type-Options": "nosniff", "Content-Security-Policy": "sandbox"}
        if chemin.suffix.lower().lstrip(".") in EXTENSIONS_INLINE:
            return FileResponse(chemin, headers=entetes)
        return FileResponse(chemin, filename=chemin.name, content_disposition_type="attachment", headers=entetes)

    @app.get("/api/search")
    def api_search(
        q: str = "",
        type: list[str] = Query(default=[]),
        domaine: list[str] = Query(default=[]),
        statut: list[str] = Query(default=[]),
        n: int = Query(10, ge=1, le=100),
    ):
        cat = catalogue()
        hits = search(
            cat.fiches, q, types=set(type) or None, domaines=set(domaine) or None, statuts=set(statut) or None
        )[:n]
        return JSONResponse(hits_json(hits, cat))

    return app
