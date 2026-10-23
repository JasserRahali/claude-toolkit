"""Site Toolkit v2 : FastAPI + Jinja2, rendu serveur en style B (situations, FR/EN, clair/sombre)."""

from __future__ import annotations

import time
import uuid
import shutil
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

from fastapi import FastAPI, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt

from claude_toolkit.catalog import Catalog
from claude_toolkit.extraction.fichiers import extraire_pdf
from claude_toolkit.extraction.liens import ExtractionError, extraire_lien, urls_dans
from claude_toolkit.fiche import Fiche, FicheError
from claude_toolkit.prefill import Brouillon, brouillon_depuis, brouillon_pdf, brouillon_texte
from claude_toolkit.rangement import Formulaire, ranger
from claude_toolkit.search import hits_json, normaliser, search
from claude_toolkit.situations import ajouter_situation, charger_situations, grouper
from claude_toolkit.web import i18n

HERE = Path(__file__).parent
MAX_PDF = 20 * 1024 * 1024
EXTENSIONS_INLINE = {"pdf", "txt", "md", "png", "jpg", "jpeg", "webp", "gif"}
ICONES_SOURCE = {"reel": "📹", "github": "🔗", "article": "🔗", "youtube": "▶️", "pdf": "📄", "autre": "🔗"}
LIBELLES_SOURCE = {"reel": "reel", "github": "GitHub", "article": "article", "youtube": "YouTube", "pdf": "PDF", "autre": "lien"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _date_fr(d) -> str:
    return f"{d.day} {MOIS[d.month - 1]} {d.year}" if d else ""


def _url_sure(url: str) -> bool:
    return urlparse(url).scheme in ("http", "https")


def _nettoyer_tmp(tmp: Path) -> None:
    """Supprime les PDF temporaires de plus d'un jour."""
    limite = time.time() - 86400
    for p in tmp.glob("*.pdf"):
        try:
            if p.stat().st_mtime < limite:
                p.unlink()
        except OSError:
            continue


def _brouillon_extraction(url: str = "", texte: str = "") -> Brouillon:
    """Extrait un brouillon depuis une URL ou un texte ; une extraction qui échoue reste rangeable."""
    cible = url.strip()
    if not cible and texte.strip():
        liens = urls_dans(texte)
        if not liens:
            return brouillon_texte(texte)
        cible = liens[0]
    if not cible:
        return brouillon_texte(texte)
    try:
        return brouillon_depuis(cible, extraire_lien(cible))
    except ExtractionError as e:
        return brouillon_depuis(cible, None, str(e))


def _formulaire_depuis_brouillon(b: Brouillon, pdf_temp: str = "") -> Formulaire:
    return Formulaire(
        nom=b.nom,
        type=b.type,
        quand=b.quand,
        installer=list(b.installer),
        lien_par_dm=bool(b.mot),
        mot=b.mot,
        source_type=b.source_type,
        url=b.url,
        createur=b.createur,
        pdf_temp=pdf_temp,
    )


def _formulaire_depuis_fiche(f: Fiche) -> Formulaire:
    src = f.source[0] if f.source else None
    return Formulaire(
        nom=f.nom,
        type=f.type,
        quand=f.quand,
        comment=f.comment,
        installer=list(f.installer),
        situations=list(f.situations),
        meilleur=bool(f.meilleur),
        lien_par_dm=(f.statut == "a-completer"),
        mot=f.mot,
        source_type=src.type if src else None,
        url=src.url if src else "",
        createur=(src.createur or "") if src else "",
        id_existant=f.id,
    )


def _formulaire_depuis_form(form) -> Formulaire:
    return Formulaire(
        nom=(form.get("nom") or "").strip(),
        type=(form.get("type") or "").strip() or "outil",
        quand=(form.get("quand") or "").strip(),
        comment=(form.get("comment") or "").strip(),
        installer=[l.strip() for l in (form.get("installer") or "").splitlines() if l.strip()],
        situations=[s for s in form.getlist("situations") if s],
        meilleur=form.get("meilleur") is not None,
        lien_par_dm=form.get("lien_par_dm") is not None,
        mot=(form.get("mot") or "").strip(),
        source_type=(form.get("source_type") or "").strip() or None,
        url=(form.get("url") or "").strip(),
        createur=(form.get("createur") or "").strip(),
        pdf_temp=(form.get("pdf_temp") or "").strip(),
        id_existant=(form.get("id_existant") or "").strip(),
    )


def _lang(request: Request) -> str:
    valeur = request.query_params.get("lang") or request.cookies.get("tk-lang", "")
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

    def data_tmp() -> Path:
        base = data_dir if data_dir is not None else root / "data"
        return base / "tmp"

    @app.exception_handler(FicheError)
    async def fiche_error_handler(request: Request, exc: FicheError) -> HTMLResponse:
        """Erreur de configuration (ex. situations.yaml malformé) : page lisible plutôt qu'une trace."""
        return HTMLResponse(f"<h1>Erreur de configuration</h1><p>{exc}</p>", status_code=500)

    @app.middleware("http")
    async def verifier_origine(request: Request, call_next):
        if request.method == "POST":
            origine = request.headers.get("origin")
            if origine and urlparse(origine).netloc != request.headers.get("host", ""):
                return HTMLResponse("Origine refusée", status_code=403)
        response = await call_next(request)
        langue = request.query_params.get("lang")
        if langue in i18n.LANGUES:
            response.set_cookie("tk-lang", langue, max_age=31536000, path="/", samesite="lax")
        return response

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
    def situation(
        request: Request,
        sid: str,
        range_: str = Query("", alias="range"),
        msg: str = "",
    ):
        cat = catalogue()
        groupe = next((g for g in grouper(cat.fiches, etat["sit"]) if g.situation.id == sid), None)
        if groupe is None:
            return HTMLResponse("Situation introuvable", status_code=404)
        ctx = contexte(request, cat) | {"groupe": groupe, "range_id": range_, "msg": msg}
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

    def rendre_ranger(request, cat, f: Formulaire, message="", erreurs=None, code=200):
        ctx = contexte(request, cat) | {
            "f": f,
            "situations": etat["sit"],
            "message": message,
            "erreurs": erreurs or [],
        }
        return templates.TemplateResponse(request, "ranger.html", ctx, status_code=code)

    @app.get("/ajouter", response_class=HTMLResponse)
    def ajouter_get(request: Request, url: str = "", texte: str = ""):
        cat = catalogue()
        if not url and not texte:
            return templates.TemplateResponse(request, "ajouter.html", contexte(request, cat))
        brouillon = _brouillon_extraction(url=url, texte=texte)
        return rendre_ranger(request, cat, _formulaire_depuis_brouillon(brouillon), brouillon.message)

    @app.post("/ajouter", response_class=HTMLResponse)
    async def ajouter_post(request: Request):
        cat = await run_in_threadpool(catalogue)
        form = await request.form()
        tmp = data_tmp()
        tmp.mkdir(parents=True, exist_ok=True)
        _nettoyer_tmp(tmp)
        pdf = form.get("pdf")
        if pdf is not None and getattr(pdf, "filename", ""):
            data = await pdf.read()
            if len(data) > MAX_PDF:
                ctx = contexte(request, cat) | {"erreur": i18n.t("pdfGros", _lang(request))}
                return templates.TemplateResponse(request, "ajouter.html", ctx, status_code=413)
            nom_tmp = f"{uuid.uuid4().hex}.pdf"
            (tmp / nom_tmp).write_bytes(data)

            def extraire_brouillon_pdf() -> Brouillon:
                try:
                    return brouillon_pdf(pdf.filename, extraire_pdf(tmp / nom_tmp))
                except ExtractionError as e:
                    return brouillon_pdf(pdf.filename, None, str(e))

            brouillon = await run_in_threadpool(extraire_brouillon_pdf)
            f = _formulaire_depuis_brouillon(brouillon, pdf_temp=nom_tmp)
            return rendre_ranger(request, cat, f, brouillon.message)
        brouillon = await run_in_threadpool(_brouillon_extraction, texte=form.get("texte") or "")
        return rendre_ranger(request, cat, _formulaire_depuis_brouillon(brouillon), brouillon.message)

    @app.post("/ranger")
    async def ranger_post(request: Request):
        cat = await run_in_threadpool(catalogue)
        form = await request.form()
        f = _formulaire_depuis_form(form)
        try:
            id, chemins = await run_in_threadpool(ranger, root, data_tmp().parent, f, date.today())
        except FicheError as e:
            return rendre_ranger(request, cat, f, erreurs=str(e).split("; "), code=422)
        message = (
            await run_in_threadpool(depot.enregistrer, chemins, f"toolkit: range {id}")
            if depot is not None
            else None
        )
        cible = f"/s/{f.situations[0]}?range={quote(id)}"
        if message:
            cible += "&msg=" + quote(message)
        return RedirectResponse(cible, status_code=303)

    @app.get("/a-completer", response_class=HTMLResponse)
    def a_completer(request: Request):
        cat = catalogue()
        fiches = [f for f in cat.fiches if f.statut == "a-completer"]
        ctx = contexte(request, cat) | {"fiches": fiches}
        return templates.TemplateResponse(request, "a_completer.html", ctx)

    @app.get("/raccourci", response_class=HTMLResponse)
    def raccourci(request: Request):
        cat = catalogue()
        return templates.TemplateResponse(request, "raccourci.html", contexte(request, cat))

    @app.get("/r/{id}/modifier", response_class=HTMLResponse)
    def modifier(request: Request, id: str):
        cat = catalogue()
        fiche = cat.get(id)
        if fiche is None:
            return HTMLResponse("Fiche introuvable", status_code=404)
        return rendre_ranger(request, cat, _formulaire_depuis_fiche(fiche))

    @app.post("/r/{id}/supprimer")
    def supprimer(request: Request, id: str):
        cat = catalogue()
        fiche = cat.get(id)
        if fiche is None:
            return HTMLResponse("Fiche introuvable", status_code=404)
        dossier = (cat.root / "resources" / id).resolve()
        resources = (cat.root / "resources").resolve()
        if not dossier.is_relative_to(resources) or dossier == resources:
            return HTMLResponse("Fiche introuvable", status_code=404)
        shutil.rmtree(dossier)
        if depot is not None:
            depot.enregistrer([dossier], f"toolkit: delete {id}")
        return RedirectResponse("/", status_code=303)

    @app.get("/situations/nouveau", response_class=HTMLResponse)
    def nouvelle_situation(request: Request):
        cat = catalogue()
        return templates.TemplateResponse(request, "situation_nouvelle.html", contexte(request, cat))

    @app.post("/situations", response_class=HTMLResponse)
    async def creer_situation(request: Request):
        cat = catalogue()
        form = await request.form()
        try:
            chemin = ajouter_situation(
                cat.root,
                id=form.get("id") or "",
                emoji=form.get("emoji") or "",
                titre_fr=form.get("titre_fr") or "",
                titre_en=form.get("titre_en") or "",
                sous_fr=form.get("sous_fr") or "",
                sous_en=form.get("sous_en") or "",
            )
        except FicheError as exc:
            ctx = contexte(request, cat) | {"erreur": str(exc)}
            return templates.TemplateResponse(request, "situation_nouvelle.html", ctx, status_code=422)
        if depot is not None:
            depot.enregistrer([chemin], "toolkit: add situation")
        return RedirectResponse("/", status_code=303)

    @app.get("/r/{id}/completer", response_class=HTMLResponse)
    def completer(request: Request, id: str, url: str = ""):
        cat = catalogue()
        fiche = cat.get(id)
        if fiche is None:
            return HTMLResponse("Fiche introuvable", status_code=404)
        brouillon = _brouillon_extraction(url=url)
        f = _formulaire_depuis_fiche(fiche)
        f.lien_par_dm = False
        f.url = brouillon.url
        f.source_type = brouillon.source_type
        f.nom = f.nom or brouillon.nom
        f.quand = f.quand or brouillon.quand
        if not f.installer:
            f.installer = list(brouillon.installer)
        f.createur = f.createur or brouillon.createur
        return rendre_ranger(request, cat, f, brouillon.message)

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
