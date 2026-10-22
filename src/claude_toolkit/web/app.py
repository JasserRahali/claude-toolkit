"""Site Atelier : FastAPI + Jinja2, catalogue relu depuis le disque quand une fiche change."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt

from claude_toolkit.catalog import Catalog
from claude_toolkit.fiche import TYPES
from claude_toolkit.search import hits_json, search

HERE = Path(__file__).parent
NB_DOMAINES = 8
EXTENSIONS_INLINE = {"pdf", "txt", "md", "png", "jpg", "jpeg", "webp", "gif"}
ICONES_SOURCE = {"reel": "📹", "github": "🔗", "article": "🔗", "youtube": "▶️", "pdf": "📄", "autre": "🔗"}
LIBELLES_SOURCE = {"reel": "reel", "github": "GitHub", "article": "article", "youtube": "YouTube", "pdf": "PDF", "autre": "lien"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _date_fr(d) -> str:
    return f"{d.day} {MOIS[d.month - 1]} {d.year}" if d else ""


def _url_sure(url: str) -> bool:
    return urlparse(url).scheme in ("http", "https")


def _signature(root: Path) -> tuple:
    resources = root / "resources"
    if not resources.is_dir():
        return ()
    sig = []
    for p in sorted(resources.glob("*/fiche.md")):
        try:
            sig.append((p.parent.name, p.stat().st_mtime_ns))
        except FileNotFoundError:
            continue
    return tuple(sig)


def create_app(root: Path) -> FastAPI:
    app = FastAPI(title="Toolkit", docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    templates.env.filters["date_fr"] = _date_fr
    md = MarkdownIt("commonmark", {"html": False})
    etat: dict = {"sig": None, "cat": None}

    def catalogue() -> Catalog:
        sig = _signature(root)
        if etat["cat"] is None or sig != etat["sig"]:
            etat["cat"] = Catalog.load(root)
            etat["sig"] = sig
        return etat["cat"]

    def contexte_liste(cat: Catalog, q: str, type: list[str], domaine: list[str], favoris: str | None) -> dict:
        hits = search(
            cat.fiches, q, types=set(type) or None, domaines=set(domaine) or None, favoris=favoris == "1"
        )
        return {
            "hits": hits,
            "q": q,
            "types_actifs": set(type),
            "domaines_actifs": set(domaine),
            "favoris": favoris == "1",
            "vide": not cat.fiches,
        }

    @app.get("/", response_class=HTMLResponse)
    def accueil(
        request: Request,
        q: str = "",
        type: list[str] = Query(default=[]),
        domaine: list[str] = Query(default=[]),
        favoris: str | None = None,
    ):
        cat = catalogue()
        ctx = contexte_liste(cat, q, type, domaine, favoris)
        types_presents = [t for t in TYPES if any(f.type == t for f in cat.fiches)]
        ctx |= {"types": types_presents, "domaines": cat.domaines()[:NB_DOMAINES], "nb": len(cat.fiches)}
        return templates.TemplateResponse(request, "index.html", ctx)

    @app.get("/cartes", response_class=HTMLResponse)
    def cartes(
        request: Request,
        q: str = "",
        type: list[str] = Query(default=[]),
        domaine: list[str] = Query(default=[]),
        favoris: str | None = None,
    ):
        ctx = contexte_liste(catalogue(), q, type, domaine, favoris)
        return templates.TemplateResponse(request, "_cartes.html", ctx)

    @app.get("/r/{id}", response_class=HTMLResponse)
    def fiche(request: Request, id: str):
        f = catalogue().get(id)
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
        ctx = {"f": f, "sources": sources, "corps_html": md.render(f.corps) if f.corps.strip() else ""}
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
