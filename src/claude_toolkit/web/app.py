"""Site Toolkit v2 : FastAPI + Jinja2, rendu serveur en style B (situations, FR/EN, clair/sombre)."""

from __future__ import annotations

import json
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, quote, urlencode, urlparse

from fastapi import FastAPI, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markdown_it import MarkdownIt
from markupsafe import escape

from claude_toolkit import gestion, kits, veille
from claude_toolkit.catalog import Catalog
from claude_toolkit.extraction.fichiers import extraire_pdf
from claude_toolkit.extraction.liens import ExtractionError, extraire_lien, urls_dans
from claude_toolkit.fiche import TYPES, Fiche, FicheError
from claude_toolkit.prefill import Brouillon, brouillon_depuis, brouillon_pdf, brouillon_texte
from claude_toolkit.rangement import Formulaire, doublon_bloquant, puces, ranger, trouver_doublons
from claude_toolkit.search import hits_json, normaliser, search, surligner
from claude_toolkit.situations import ajouter_situation, charger_situations, grouper, reordonner_situations
from claude_toolkit.suggestion import suggerer
from claude_toolkit.web import i18n

HERE = Path(__file__).parent
MAX_PDF = 20 * 1024 * 1024
EXTENSIONS_INLINE = {"pdf", "txt", "md", "png", "jpg", "jpeg", "webp", "gif"}
TEINTES = ("violet", "coral", "teal", "amber", "rose", "sky")


def _teinte(cle: str, ordre: list[str] | None = None) -> str:
    """Teinte stable d'une situation : sa place dans situations.yaml, sinon un hachage de son id."""
    if ordre and cle in ordre:
        return TEINTES[ordre.index(cle) % len(TEINTES)]
    return TEINTES[sum(map(ord, cle or "")) % len(TEINTES)]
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
        fait=list(b.fait),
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
        fait=list(f.fait),
        corps=f.corps,
    )


def _formulaire_depuis_form(form) -> Formulaire:
    return Formulaire(
        nom=(form.get("nom") or "").strip(),
        type=(form.get("type") or "").strip() or "outil",
        quand=" ".join((form.get("quand") or "").split()),
        comment=(form.get("comment") or "").replace("\r\n", "\n").strip(),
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
        fait=puces(form.get("fait")) if form.get("fait") is not None else None,
        corps=form.get("corps"),
    )


# Message d'erreur de validation -> champ du formulaire de rangement auquel il se rapporte.
_CHAMPS_ERREUR = (
    ("situation", "situations"),
    ("nom obligatoire", "nom"),
    ("type «", "type"),
    ("« quand »", "quand"),
    ("« fait »", "fait"),
    ("« mot »", "mot"),
)


def _champ_erreur(message: str) -> str:
    bas = message.lower()
    return next((champ for cle, champ in _CHAMPS_ERREUR if cle in bas), "")


def _local(url: str) -> bool:
    return url.startswith(("/", "~", "file:"))


def _chemin_affiche(url: str) -> str:
    """Chemin local raccourci (« ~/… ») pour l'affichage d'une source qui n'est pas un lien web."""
    maison = str(Path.home())
    return "~" + url[len(maison):] if url.startswith(maison + "/") else url


def _chemin_local(valeur: str) -> str | None:
    """Chemin interne sûr pour une redirection (« /… » mais jamais « //… » ni « /\\… »)."""
    if valeur.startswith("/") and not valeur.startswith(("//", "/\\")) and "\n" not in valeur and "\r" not in valeur:
        return valeur
    return None


def _retour(request: Request, form, defaut: str = "/") -> str:
    """Page où revenir après une action : champ « retour », sinon la page d'origine (même hôte)."""
    choix = _chemin_local((form.get("retour") or "") if form is not None else "")
    if choix:
        return choix
    referer = urlparse(request.headers.get("referer", ""))
    if referer.netloc == request.headers.get("host") and referer.path:
        return _chemin_local(referer.path + (f"?{referer.query}" if referer.query else "")) or defaut
    return defaut


def _avec_param(chemin: str, cle: str, valeur: str) -> str:
    """Ajoute (ou remplace) un paramètre de requête à un chemin interne."""
    u = urlparse(chemin)
    params = [(k, v) for k, v in parse_qsl(u.query) if k != cle] + [(cle, valeur)]
    return f"{u.path}?{urlencode(params)}"


def _veut_json(request: Request) -> bool:
    return "application/json" in request.headers.get("accept", "")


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
    templates.env.globals["TYPES"] = TYPES
    md = MarkdownIt("commonmark", {"html": False})
    etat: dict = {"sig": None, "cat": None, "sit": None}
    templates.env.filters["teinte"] = lambda cle: _teinte(cle, [s.id for s in etat["sit"] or []])
    templates.env.filters["surligne"] = surligner
    templates.env.filters["tojson_attr"] = lambda v: json.dumps(v, ensure_ascii=False)

    def data_base() -> Path:
        return data_dir if data_dir is not None else root / "data"

    def data_tmp() -> Path:
        return data_base() / "tmp"

    def enregistrer(chemins: list[Path], message: str) -> str | None:
        return depot.enregistrer(chemins, message) if depot is not None else None

    @app.exception_handler(FicheError)
    async def fiche_error_handler(request: Request, exc: FicheError) -> HTMLResponse:
        """Erreur de configuration (ex. situations.yaml malformé) : page lisible plutôt qu'une trace."""
        return HTMLResponse(f"<h1>Erreur de configuration</h1><p>{escape(str(exc))}</p>", status_code=500)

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
        jeton = request.query_params.get("annule", "")
        annule = gestion.infos_corbeille(data_base(), jeton) if jeton else None
        return {
            "lang": lang,
            "theme": _theme(request),
            "t": lambda cle: i18n.t(cle, lang),
            "nb_a_completer": sum(1 for f in cat.fiches if f.statut == "a-completer"),
            "annule": {"jeton": jeton, "nom": annule[1]} if annule else None,
            "chemin": request.url.path,
        }

    def titre_situation(sid: str, lang: str) -> str:
        s = next((s for s in etat["sit"] if s.id == sid), None)
        return s.titre[lang] if s else sid

    @app.get("/", response_class=HTMLResponse)
    def accueil(request: Request):
        cat = catalogue()
        groupes = grouper(cat.fiches, etat["sit"])
        favoris = sorted(
            (f for f in cat.fiches if f.favori and f.statut not in ("ecarte", "a-completer")),
            key=lambda f: f.nom.lower(),
        )
        annuaires = sorted(
            (f for f in cat.fiches if f.type == "annuaire" and f.statut not in ("ecarte", "a-completer")),
            key=lambda f: f.nom.lower(),
        )
        ctx = contexte(request, cat) | {
            "groupes": groupes,
            "annuaires": annuaires,
            "nb_outils": sum(g.nb for g in groupes),
            "favoris": favoris,
            "veille": veille.charger_veille(data_base()),
        }
        return templates.TemplateResponse(request, "accueil.html", ctx)

    @app.get("/fragments/recents", response_class=HTMLResponse)
    def fragment_recents(request: Request, ids: str = ""):
        cat = catalogue()
        vus: list[Fiche] = []
        for id in ids.split(",")[:12]:
            f = cat.get(id.strip())
            if f is not None and f not in vus:
                vus.append(f)
        ctx = contexte(request, cat) | {"fiches": vus[:8]}
        return templates.TemplateResponse(request, "_rail.html", ctx)

    @app.get("/s/{sid}", response_class=HTMLResponse)
    def situation(
        request: Request,
        sid: str,
        range_: str = Query("", alias="range"),
        msg: str = "",
        deplaces: int = 0,
        importes: int = 0,
    ):
        cat = catalogue()
        groupe = next((g for g in grouper(cat.fiches, etat["sit"]) if g.situation.id == sid), None)
        if groupe is None:
            return HTMLResponse("Situation introuvable", status_code=404)
        lang = _lang(request)
        fiches = ([groupe.meilleur] if groupe.meilleur else []) + list(groupe.autres)
        kit = kits.exporter_kit(groupe.situation, fiches)
        ctx = contexte(request, cat) | {
            "groupe": groupe,
            "range_fiche": cat.get(range_) if range_ else None,
            "msg": msg,
            "deplaces": deplaces,
            "importes": importes,
            "autres_situations": [s for s in etat["sit"] if s.id != sid],
            "kit_md": kits.kit_markdown(kit, lang),
        }
        return templates.TemplateResponse(request, "situation.html", ctx)

    @app.get("/s/{sid}/kit.json")
    def kit_json(sid: str):
        cat = catalogue()
        groupe = next((g for g in grouper(cat.fiches, etat["sit"]) if g.situation.id == sid), None)
        if groupe is None:
            return HTMLResponse("Situation introuvable", status_code=404)
        fiches = ([groupe.meilleur] if groupe.meilleur else []) + list(groupe.autres)
        return JSONResponse(
            kits.exporter_kit(groupe.situation, fiches),
            headers={"Content-Disposition": f'attachment; filename="toolkit-{sid}.json"'},
        )

    @app.post("/s/{sid}/deplacer")
    async def deplacer_groupe(request: Request, sid: str):
        form = await request.form()
        ids = [i for i in form.getlist("ids") if i]
        vers = (form.get("vers") or "").strip()
        try:
            chemins = await run_in_threadpool(gestion.deplacer, root, ids, sid, vers)
        except FicheError as e:
            return HTMLResponse(escape(str(e)), status_code=422)
        await run_in_threadpool(enregistrer, chemins, f"toolkit: move {len(chemins)} to {vers}")
        return RedirectResponse(f"/s/{vers}?deplaces={len(chemins)}", status_code=303)

    @app.get("/chercher", response_class=HTMLResponse)
    def chercher(request: Request, q: str = "", domaine: str = ""):
        cat = catalogue()
        domaine = domaine.strip()
        if q.strip() or domaine:
            fiches = [h.fiche for h in search(cat.fiches, q, domaines={domaine} if domaine else None)]
        else:
            fiches = []
        mots = [m for m in normaliser(q).split() if len(m) >= 3]
        situations = [
            s
            for s in etat["sit"]
            if any(mot in normaliser(f"{s.titre['fr']} {s.titre['en']}") for mot in mots)
        ]
        ctx = contexte(request, cat) | {"q": q, "domaine": domaine, "fiches": fiches, "situations": situations}
        return templates.TemplateResponse(request, "chercher.html", ctx)

    @app.get("/apprendre", response_class=HTMLResponse)
    def apprendre(request: Request):
        cat = catalogue()
        groupes = [
            (s, [f for f in g_fiches if f.installer or f.comment or f.corps.strip()])
            for s, g_fiches in (
                (g.situation, ([g.meilleur] if g.meilleur else []) + list(g.autres))
                for g in grouper(cat.fiches, etat["sit"])
            )
        ]
        ctx = contexte(request, cat) | {"tutos": i18n.TUTOS, "guides": [(s, fs) for s, fs in groupes if fs]}
        return templates.TemplateResponse(request, "apprendre.html", ctx)

    @app.get("/apprendre/t/{tid}", response_class=HTMLResponse)
    def tutoriel(request: Request, tid: str):
        cat = catalogue()
        tuto = next((x for x in i18n.TUTOS if x["id"] == tid), None)
        if tuto is None:
            return HTMLResponse("Tuto introuvable", status_code=404)
        ctx = contexte(request, cat) | {"tuto": tuto, "tutos": i18n.TUTOS}
        return templates.TemplateResponse(request, "tuto.html", ctx)

    @app.get("/apprendre/{id}", response_class=HTMLResponse)
    def guide_outil(request: Request, id: str):
        cat = catalogue()
        f = cat.get(id)
        if f is None:
            return HTMLResponse("Fiche introuvable", status_code=404)
        ctx = contexte(request, cat) | {
            "f": f,
            "liens": [s for s in f.source if _url_sure(s.url)],
            "corps_html": md.render(f.corps) if f.corps.strip() else "",
            "situations_f": [s for s in etat["sit"] if s.id in f.situations],
        }
        return templates.TemplateResponse(request, "guide.html", ctx)

    def suggestions_pour(cat: Catalog, f: Formulaire, texte: str = "") -> list[tuple[str, float]]:
        contenu = " ".join([f.nom, f.quand, f.url, f.createur, " ".join(f.installer), texte])
        return suggerer(cat.fiches, etat["sit"], contenu, f.source_type)

    def doublons_pour(cat: Catalog, f: Formulaire) -> list[tuple[Fiche, str]]:
        return [] if f.id_existant else trouver_doublons(cat.fiches, f.nom, f.url)

    def rendre_ranger(request, cat, f: Formulaire, message="", erreurs=None, code=200, flux=False, texte=""):
        suggeres: list[str] = []
        doublons = doublons_pour(cat, f)
        erreurs_champ: dict[str, str] = {}
        for e in erreurs or []:
            champ = _champ_erreur(e)
            if champ and champ not in erreurs_champ:
                erreurs_champ[champ] = e
        if not f.id_existant:
            suggeres = [sid for sid, score in suggestions_pour(cat, f, texte)[:2] if score >= 2]
            if suggeres and not f.situations and not erreurs:
                f.situations = [suggeres[0]]
        ctx = contexte(request, cat) | {
            "f": f,
            "situations": etat["sit"],
            "message": message,
            "erreurs": erreurs or [],
            "suggeres": suggeres,
            "flux": flux,
            "doublons": doublons,
            "edition": bool(f.id_existant) and not flux,
            "erreurs_champ": erreurs_champ,
            "erreurs_liste": [(e, _champ_erreur(e)) for e in erreurs or []],
            "meilleur_titre": titre_situation(f.situations[0], _lang(request)) if f.situations else "",
        }
        return templates.TemplateResponse(request, "ranger.html", ctx, status_code=code)

    @app.get("/ajouter", response_class=HTMLResponse)
    def ajouter_get(request: Request, url: str = "", texte: str = ""):
        cat = catalogue()
        if not url and not texte:
            return templates.TemplateResponse(request, "ajouter.html", contexte(request, cat))
        brouillon = _brouillon_extraction(url=url, texte=texte)
        f = _formulaire_depuis_brouillon(brouillon)
        return rendre_ranger(request, cat, f, brouillon.message, flux=True, texte=texte)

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
            return rendre_ranger(request, cat, f, brouillon.message, flux=True)
        texte = form.get("texte") or ""
        brouillon = await run_in_threadpool(_brouillon_extraction, texte=texte)
        f = _formulaire_depuis_brouillon(brouillon)
        return rendre_ranger(request, cat, f, brouillon.message, flux=True, texte=texte)

    @app.post("/ranger")
    async def ranger_post(request: Request):
        cat = await run_in_threadpool(catalogue)
        form = await request.form()
        f = _formulaire_depuis_form(form)
        cible_fusion = (form.get("fusionner") or "").strip()
        if cible_fusion:
            f.id_existant = cible_fusion
            f.fusion = True
        elif doublon_bloquant(doublons_pour(cat, f)) and form.get("doublon_ok") is None:
            msg = i18n.t("doublonConfirmer", _lang(request))
            return rendre_ranger(request, cat, f, erreurs=[msg], code=409)
        try:
            id, chemins = await run_in_threadpool(ranger, root, data_tmp().parent, f, date.today())
        except FicheError as e:
            return rendre_ranger(request, cat, f, erreurs=str(e).split("; "), code=422)
        message = (
            await run_in_threadpool(depot.enregistrer, chemins, f"toolkit: range {id}")
            if depot is not None
            else None
        )
        if f.situations:
            cible = f"/s/{f.situations[0]}?range={quote(id)}"
            if message:
                cible += "&msg=" + quote(message)
        else:
            cible = f"/r/{quote(id)}" + ("?msg=" + quote(message) if message else "")
        return RedirectResponse(cible, status_code=303)

    @app.get("/fragments/doublons", response_class=HTMLResponse)
    def fragment_doublons(request: Request, nom: str = "", url: str = "", id: str = ""):
        cat = catalogue()
        doublons = trouver_doublons(cat.fiches, nom[:200], url[:2000], exclure=id)
        if not doublons:
            return HTMLResponse("")
        ctx = contexte(request, cat) | {"doublons": doublons}
        return templates.TemplateResponse(request, "_doublons.html", ctx)

    @app.post("/api/apercu", response_class=HTMLResponse)
    async def apercu_markdown(request: Request):
        form = await request.form()
        texte = str(form.get("corps") or "")[:200_000]
        return HTMLResponse(md.render(texte))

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
    async def supprimer(request: Request, id: str):
        cat = await run_in_threadpool(catalogue)
        if cat.get(id) is None:
            return HTMLResponse("Fiche introuvable", status_code=404)
        form = await request.form()
        retour = _retour(request, form)
        if retour.split("?")[0] in (f"/r/{id}", f"/r/{id}/modifier", f"/apprendre/{id}"):
            retour = "/"
        try:
            jeton = await run_in_threadpool(gestion.mettre_a_la_corbeille, root, data_base(), id)
        except FicheError:
            return HTMLResponse("Fiche introuvable", status_code=404)
        await run_in_threadpool(enregistrer, [root / "resources" / id], f"toolkit: delete {id}")
        return RedirectResponse(_avec_param(retour, "annule", jeton), status_code=303)

    @app.post("/corbeille/{jeton}/restaurer")
    async def restaurer(request: Request, jeton: str):
        try:
            id, chemins = await run_in_threadpool(gestion.restaurer, root, data_base(), jeton)
        except FicheError as e:
            return HTMLResponse(f"<p>{escape(str(e))}</p><p><a href='/'>Toolkit</a></p>", status_code=410)
        await run_in_threadpool(enregistrer, chemins, f"toolkit: restore {id}")
        return RedirectResponse(f"/r/{id}", status_code=303)

    @app.post("/r/{id}/favori")
    async def favori(request: Request, id: str):
        try:
            etat_fav, chemin = await run_in_threadpool(gestion.basculer_favori, root, id)
        except FicheError:
            return HTMLResponse("Fiche introuvable", status_code=404)
        await run_in_threadpool(enregistrer, [chemin], f"toolkit: favori {id}")
        if _veut_json(request):
            return JSONResponse({"favori": etat_fav})
        form = await request.form()
        return RedirectResponse(_retour(request, form, f"/r/{id}"), status_code=303)

    @app.post("/r/{id}/deplacer")
    async def deplacer_fiche(request: Request, id: str):
        form = await request.form()
        depuis, vers = (form.get("depuis") or "").strip(), (form.get("vers") or "").strip()
        try:
            chemins = await run_in_threadpool(gestion.deplacer, root, [id], depuis, vers)
        except FicheError as e:
            return HTMLResponse(escape(str(e)), status_code=422)
        if not chemins:
            return HTMLResponse("Fiche introuvable dans cette situation", status_code=404)
        await run_in_threadpool(enregistrer, chemins, f"toolkit: move {id} to {vers}")
        return RedirectResponse(f"/s/{vers}?range={quote(id)}", status_code=303)

    @app.get("/situations/ordre", response_class=HTMLResponse)
    def ordre_get(request: Request):
        cat = catalogue()
        groupes = grouper(cat.fiches, etat["sit"])
        return templates.TemplateResponse(request, "ordre.html", contexte(request, cat) | {"groupes": groupes})

    @app.post("/situations/ordre")
    async def ordre_post(request: Request):
        form = await request.form()
        try:
            chemin = await run_in_threadpool(reordonner_situations, root, form.getlist("ordre"))
        except FicheError as e:
            return HTMLResponse(escape(str(e)), status_code=422)
        await run_in_threadpool(enregistrer, [chemin], "toolkit: reorder situations")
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
                "type": s.type,
                "libelle": "fichier local" if _local(s.url) else LIBELLES_SOURCE.get(s.type, "lien"),
                "url": _chemin_affiche(s.url) if _local(s.url) else s.url,
                "sure": _url_sure(s.url),
                "local": _local(s.url),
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

    @app.get("/api/palette")
    def api_palette(request: Request):
        cat = catalogue()
        lang = _lang(request)
        tr = lambda cle: i18n.t(cle, lang)  # noqa: E731
        return JSONResponse(
            {
                "situations": [
                    {"t": s.titre[lang], "s": s.sous[lang], "e": s.emoji, "u": f"/s/{s.id}"} for s in etat["sit"]
                ],
                "fiches": [
                    {"t": f.nom, "s": f.quand, "y": f.type, "u": f"/r/{f.id}", "f": f.favori}
                    for f in sorted(cat.fiches, key=lambda f: (not f.favori, f.nom.lower()))
                    if f.statut != "ecarte"
                ],
                "actions": [
                    {"t": tr("addT"), "u": "/ajouter", "i": "plus"},
                    {"t": tr("chercherT"), "u": "/chercher", "i": "search"},
                    {"t": tr("learn"), "u": "/apprendre", "i": "learn"},
                    {"t": tr("veilleT"), "u": "/veille", "i": "github"},
                    {"t": tr("importerT"), "u": "/importer", "i": "inbox"},
                    {"t": tr("ordreT"), "u": "/situations/ordre", "i": "grip"},
                    {"t": tr("addSection"), "u": "/situations/nouveau", "i": "folder"},
                    {"t": tr("aCompleterT"), "u": "/a-completer", "i": "clock"},
                    {"t": tr("raccourciT"), "u": "/raccourci", "i": "phone"},
                    {"t": tr("aideT"), "u": "/aide", "i": "info"},
                    {"t": tr("theme"), "u": "#theme", "i": "sun"},
                ],
            }
        )

    @app.get("/veille", response_class=HTMLResponse)
    def veille_get(request: Request):
        cat = catalogue()
        suivis = veille.repos_suivis(cat.fiches)
        ctx = contexte(request, cat) | {"etat": veille.charger_veille(data_base()), "nb_suivis": len(suivis)}
        return templates.TemplateResponse(request, "veille.html", ctx)

    @app.post("/veille")
    async def veille_post(request: Request):
        cat = await run_in_threadpool(catalogue)
        await run_in_threadpool(veille.verifier, cat.fiches, data_base())
        return RedirectResponse("/veille", status_code=303)

    @app.get("/importer", response_class=HTMLResponse)
    def importer_get(request: Request):
        cat = catalogue()
        return templates.TemplateResponse(request, "importer.html", contexte(request, cat))

    @app.post("/importer", response_class=HTMLResponse)
    async def importer_post(request: Request):
        cat = await run_in_threadpool(catalogue)
        form = await request.form()
        texte = form.get("texte") or ""
        fichier = form.get("fichier")
        if fichier is not None and getattr(fichier, "filename", ""):
            texte = (await fichier.read(2_000_001)).decode("utf-8", errors="replace")
        try:
            kit = kits.lire_kit(texte)
        except FicheError as e:
            ctx = contexte(request, cat) | {"erreur": str(e), "texte": texte[:20000]}
            return templates.TemplateResponse(request, "importer.html", ctx, status_code=422)
        existe = any(s.id == kit["situation"]["id"] for s in etat["sit"])
        ctx = contexte(request, cat) | {
            "kit": kit,
            "kit_json": json.dumps(kit, ensure_ascii=False),
            "situation_existe": existe,
            "deja": {f.nom.lower() for f in cat.fiches},
        }
        return templates.TemplateResponse(request, "importer.html", ctx)

    @app.post("/importer/confirmer")
    async def importer_confirmer(request: Request):
        form = await request.form()
        try:
            kit = kits.lire_kit(form.get("kit") or "")
            ids = [i for i in form.getlist("ids") if i]
            if not ids:
                raise FicheError("Choisis au moins un outil à importer.")
            sid, chemins = await run_in_threadpool(kits.importer_kit, root, kit, ids, date.today())
        except FicheError as e:
            return HTMLResponse(f"<p>{escape(str(e))}</p><p><a href='/importer'>←</a></p>", status_code=422)
        await run_in_threadpool(enregistrer, chemins, f"toolkit: import kit {sid}")
        nb = sum(1 for c in chemins if c.name == "fiche.md")
        return RedirectResponse(f"/s/{sid}?importes={nb}", status_code=303)

    @app.post("/api/capture")
    async def api_capture(request: Request):
        """Capture pour un raccourci ou un bot : range directement, ou renvoie un brouillon et des suggestions."""
        try:
            corps = await request.json()
        except ValueError:
            corps = None
        if not isinstance(corps, dict):
            return JSONResponse({"erreur": "JSON attendu"}, status_code=422)
        texte = str(corps.get("texte") or "")[:5000]
        url = str(corps.get("url") or "")[:2000]
        if not texte.strip() and not url.strip():
            return JSONResponse({"erreur": "texte ou url requis"}, status_code=422)
        cat = await run_in_threadpool(catalogue)
        lang = _lang(request)
        brouillon = await run_in_threadpool(_brouillon_extraction, url, texte)
        f = _formulaire_depuis_brouillon(brouillon)
        if corps.get("nom"):
            f.nom = str(corps["nom"])[:120]
        suggestions = suggestions_pour(cat, f, texte)
        sit_ids = [s.id for s in etat["sit"]]
        demande = str(corps.get("situation") or "")
        cible = ""
        if demande == "auto":
            cible = next((sid for sid, score in suggestions if score >= 2), "")
        elif demande:
            if demande not in sit_ids:
                return JSONResponse({"erreur": f"situation « {demande} » inconnue"}, status_code=422)
            cible = demande
        if not cible:
            ranger_url = "/ajouter?" + urlencode({"url": url} if url else {"texte": texte})
            return JSONResponse(
                {
                    "range": False,
                    "brouillon": {"nom": f.nom, "type": f.type, "quand": f.quand, "url": f.url},
                    "suggestions": [
                        {"id": sid, "titre": titre_situation(sid, lang), "score": score} for sid, score in suggestions[:3]
                    ],
                    "ranger_url": ranger_url,
                    "message": brouillon.message,
                }
            )
        doublons = [] if corps.get("doublon_ok") else doublons_pour(cat, f)
        doublons = doublons if doublon_bloquant(doublons) else []
        if doublons:
            d, raison = doublons[0]
            return JSONResponse(
                {
                    "range": False,
                    "doublon": {"id": d.id, "nom": d.nom, "raison": raison, "url": f"/r/{d.id}"},
                    "ranger_url": "/ajouter?" + urlencode({"url": url} if url else {"texte": texte}),
                    "message": i18n.t("doublonTitre", lang) + " : " + d.nom,
                }
            )
        f.situations = [cible]
        try:
            id, chemins = await run_in_threadpool(ranger, root, data_tmp().parent, f, date.today())
        except FicheError as e:
            return JSONResponse({"erreur": str(e)}, status_code=422)
        await run_in_threadpool(enregistrer, chemins, f"toolkit: capture {id}")
        return JSONResponse(
            {
                "range": True,
                "id": id,
                "nom": f.nom,
                "situation": cible,
                "url": f"/r/{id}",
                "page": f"/s/{cible}?range={quote(id)}",
                "deplacer": [
                    {"situation": s.id, "titre": s.titre[lang], "action": f"/r/{id}/deplacer", "depuis": cible}
                    for s in etat["sit"]
                    if s.id != cible
                ],
            }
        )

    @app.get("/aide", response_class=HTMLResponse)
    def aide(request: Request):
        cat = catalogue()
        return templates.TemplateResponse(request, "aide.html", contexte(request, cat))

    @app.get("/hors-ligne", response_class=HTMLResponse)
    def hors_ligne(request: Request):
        cat = catalogue()
        return templates.TemplateResponse(request, "hors_ligne.html", contexte(request, cat))

    @app.get("/sw.js")
    def service_worker():
        return FileResponse(
            HERE / "static" / "sw.js",
            media_type="application/javascript",
            headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
        )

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
