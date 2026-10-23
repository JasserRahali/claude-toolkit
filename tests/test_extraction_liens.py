import base64
import json
from pathlib import Path

import httpx
import pytest

from claude_toolkit.extraction import github, video_en_ligne, web
from claude_toolkit.extraction.liens import (
    ExtractionError,
    Extrait,
    classer_lien,
    extraire_lien,
    normaliser_url,
    urls_dans,
)

FIXTURE = Path(__file__).parent / "fixtures" / "capture" / "article.html"


def client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.mark.parametrize(
    "url,attendu",
    [
        ("https://github.com/o/r", "github"),
        ("https://gist.github.com/o/abc", "github"),
        ("https://github.com/o/r/tree/main/skills/x", "github"),
        ("https://www.youtube.com/watch?v=x", "youtube"),
        ("https://youtu.be/x", "youtube"),
        ("https://youtube.com/shorts/abc", "youtube"),
        ("https://www.instagram.com/reel/ABC/?igsh=1", "instagram"),
        ("https://exemple.fr/article", "web"),
    ],
)
def test_classer_lien(url, attendu):
    assert classer_lien(url) == attendu


def test_urls_dans():
    assert urls_dans("regarde https://github.com/o/r, et https://x.fr/a). ") == [
        "https://github.com/o/r",
        "https://x.fr/a",
    ]
    assert urls_dans("http://a.fr http://a.fr") == ["http://a.fr"]


def test_normaliser_url():
    assert normaliser_url("https://www.GitHub.com/o/r/tree/main/x?utm_source=ig") == "github.com/o/r"
    assert normaliser_url("https://www.Exemple.fr/a/?utm_x=1&id=2&si=3") == "exemple.fr/a?id=2"
    assert normaliser_url("https://youtu.be/x?si=abc&feature=share") == "youtube.com/watch?v=x"
    assert normaliser_url("https://www.youtube.com/shorts/x") == "youtube.com/watch?v=x"
    assert normaliser_url("https://www.youtube.com/watch?v=x&si=1") == "youtube.com/watch?v=x"


def _b64(t):
    return base64.b64encode(t.encode()).decode()


def handler_repo(request):
    p = request.url.path
    if p == "/repos/o/r":
        return httpx.Response(200, json={
            "full_name": "o/r", "description": "Un dépôt", "stargazers_count": 42,
            "license": {"spdx_id": "MIT"}, "default_branch": "main"})
    if p == "/repos/o/r/readme":
        return httpx.Response(200, json={"content": _b64("# Salut"), "encoding": "base64"})
    if p == "/repos/o/r/git/trees/main":
        return httpx.Response(200, json={"tree": [
            {"path": "README.md", "type": "blob"},
            {"path": "skills/a/SKILL.md", "type": "blob"},
            {"path": "skills/a/autre.txt", "type": "blob"},
        ]})
    if p == "/repos/o/r/contents/skills/a/SKILL.md":
        return httpx.Response(200, json={"content": _b64("skill a"), "encoding": "base64"})
    return httpx.Response(404)


def test_github_repo():
    e = github.extraire("https://github.com/o/r", client(handler_repo))
    assert e.titre == "o/r"
    assert "## README.md" in e.texte and "## skills/a/SKILL.md" in e.texte
    assert "skill a" in e.texte
    assert e.meta["etoiles"] == 42 and e.meta["licence"] == "MIT"
    assert "skills/a/autre.txt" in e.meta["fichiers"]


def test_github_chemin_limite():
    e = github.extraire("https://github.com/o/r/tree/main/skills/a", client(handler_repo))
    assert "## skills/a/SKILL.md" in e.texte


def test_github_token(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t0k")
    vus = []

    def h(request):
        vus.append(request.headers.get("authorization"))
        return handler_repo(request)

    github.extraire("https://github.com/o/r", client(h))
    assert vus and all(v == "Bearer t0k" for v in vus)


def test_github_limite():
    def h(request):
        return httpx.Response(403, headers={"x-ratelimit-remaining": "0"})

    with pytest.raises(ExtractionError, match="GITHUB_TOKEN"):
        github.extraire("https://github.com/o/r", client(h))


def test_gist():
    def h(request):
        assert request.url.path == "/gists/abc"
        return httpx.Response(200, json={"description": "mon gist", "files": {
            "a.md": {"filename": "a.md", "content": "contenu a"}}})

    e = github.extraire("https://gist.github.com/o/abc", client(h))
    assert e.titre == "mon gist" and "## a.md" in e.texte and "contenu a" in e.texte


def test_web_article():
    html = FIXTURE.read_text(encoding="utf-8")

    def h(request):
        assert request.headers["user-agent"] == "Mozilla/5.0 (Toolkit)"
        return httpx.Response(200, text=html, headers={"content-type": "text/html; charset=utf-8"})

    e = web.extraire("https://exemple.fr/a", client(h))
    assert e.titre == "Écrire de bons tests en Python"
    assert "pytest" in e.texte and "<" not in e.texte
    assert "Mentions légales" not in e.texte


def test_web_404():
    with pytest.raises(ExtractionError, match="404"):
        web.extraire("https://exemple.fr/x", client(lambda r: httpx.Response(404)))


def test_web_pdf():
    def h(request):
        return httpx.Response(200, content=b"%PDF-1.4 x", headers={"content-type": "application/pdf"})

    e = web.extraire("https://exemple.fr/doc.pdf", client(h))
    assert e.fichiers == [("page.pdf", b"%PDF-1.4 x")]


def test_web_timeout():
    def h(request):
        raise httpx.ConnectTimeout("lent")

    with pytest.raises(ExtractionError):
        web.extraire("https://exemple.fr/x", client(h))


def test_youtube():
    def faux(url, options):
        return {
            "title": "Un tuto", "channel": "Chaîne", "description": "La description",
            "chapters": [{"title": "Intro", "start_time": 0}],
            "subtitles": {"fr": [{"ext": "json3", "data": json.dumps(
                {"events": [{"segs": [{"utf8": "bonjour "}, {"utf8": "à tous"}]}]})}]},
        }

    e = video_en_ligne.extraire("https://youtu.be/x", faux)
    assert e.titre == "Un tuto"
    assert "La description" in e.texte and "bonjour à tous" in e.texte and "Intro" in e.texte
    assert e.meta["chaine"] == "Chaîne"


def test_youtube_sous_titres_auto_en():
    def faux(url, options):
        return {"title": "T", "description": "d", "automatic_captions": {
            "en": [{"ext": "json3", "data": json.dumps({"events": [{"segs": [{"utf8": "hello"}]}]})}]}}

    assert "hello" in video_en_ligne.extraire("https://youtu.be/x", faux).texte


def test_instagram_bloque():
    def faux(url, options):
        raise RuntimeError("login required")

    with pytest.raises(ExtractionError, match="Instagram"):
        video_en_ligne.extraire("https://www.instagram.com/reel/ABC/", faux)


def test_instagram_ne_telecharge_pas():
    appels = []

    def faux(url, options):
        appels.append(options)
        return {"description": "Ma légende", "uploader": "auteur"}

    e = video_en_ligne.extraire("https://www.instagram.com/reel/ABC/", faux)
    assert len(appels) == 1 and appels[0]["skip_download"] is True
    assert e.texte == "Ma légende" and e.meta["auteur"] == "auteur"
    assert e.fichiers == []


def test_extraire_lien_route_web():
    html = FIXTURE.read_text(encoding="utf-8")
    c = client(lambda r: httpx.Response(200, text=html, headers={"content-type": "text/html"}))
    assert isinstance(extraire_lien("https://exemple.fr/a", client=c), Extrait)


def test_extraire_lien_route_video():
    def faux(url, options):
        return {"title": "T", "description": "d"}

    assert extraire_lien("https://youtu.be/x", client=client(lambda r: httpx.Response(500)), ytdlp=faux).titre == "T"


def test_client_http_config():
    from claude_toolkit.extraction import client_http

    c = client_http()
    try:
        assert c.follow_redirects is True
        assert c.timeout == httpx.Timeout(20)
        assert c.headers["user-agent"] == "Mozilla/5.0 (Claude Toolkit)"
    finally:
        c.close()


def _html_ok(request):
    return httpx.Response(200, text="<html><title>T</title><body><p>" + "bonjour " * 50 + "</p></body></html>",
                          headers={"content-type": "text/html"})


def test_web_cap_content_length():
    def h(request):
        return httpx.Response(200, content=b"x" * (5 * 1024 * 1024 + 1), headers={"content-type": "text/html"})

    with pytest.raises(ExtractionError, match="trop lourde"):
        web.extraire("https://exemple.fr/x", client(h))


def test_web_cap_flux():
    def morceaux():
        for _ in range(6):
            yield b"x" * (1024 * 1024)

    def h(request):
        return httpx.Response(200, content=morceaux(), headers={"content-type": "text/html"})

    with pytest.raises(ExtractionError, match="trop lourde"):
        web.extraire("https://exemple.fr/x", client(h))


def test_web_type_non_supporte():
    def h(request):
        return httpx.Response(200, content=b"PK", headers={"content-type": "application/zip"})

    with pytest.raises(ExtractionError, match="Type de contenu non pris en charge : application/zip"):
        web.extraire("https://exemple.fr/x.zip", client(h))


def test_web_pdf_6mo_accepte_et_octet_stream():
    corps = b"%PDF" + b"0" * (6 * 1024 * 1024)

    def h(request):
        return httpx.Response(200, content=corps, headers={"content-type": "application/octet-stream"})

    e = web.extraire("https://exemple.fr/doc.pdf", client(h))
    assert e.fichiers[0][0] == "page.pdf" and len(e.fichiers[0][1]) == len(corps)


def test_web_vide():
    def h(request):
        return httpx.Response(200, text="<html><body></body></html>", headers={"content-type": "text/html"})

    with pytest.raises(ExtractionError, match="Aucun contenu"):
        web.extraire("https://exemple.fr/x", client(h))


def test_web_trafilatura_exception(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("zut")

    monkeypatch.setattr(web.trafilatura, "extract", boom)
    with pytest.raises(ExtractionError):
        web.extraire("https://exemple.fr/x", client(_html_ok))


def test_web_redirection_suivie():
    def h(request):
        if request.url.path == "/a":
            return httpx.Response(301, headers={"location": "https://exemple.fr/b"})
        return _html_ok(request)

    c = httpx.Client(transport=httpx.MockTransport(h), follow_redirects=True)
    assert web.extraire("https://exemple.fr/a", c).titre == "T"


def test_web_deadline(monkeypatch):
    t = iter([0.0, 100.0, 200.0, 300.0])
    monkeypatch.setattr(web.time, "monotonic", lambda: next(t))
    with pytest.raises(ExtractionError, match="trop lente"):
        web.extraire("https://exemple.fr/x", client(_html_ok))


@pytest.mark.parametrize("url", ["https://youtu.be/x", "https://youtube.com/shorts/abc"])
def test_youtube_routage_options(url):
    vus = {}

    def faux(u, options):
        vus.update(options)
        return {"title": "T", "description": "d"}

    assert extraire_lien(url, client=client(lambda r: httpx.Response(500)), ytdlp=faux).titre == "T"
    assert vus["noplaylist"] is True and vus["playlist_items"] == "1"
    assert vus["socket_timeout"] == 20 and vus["retries"] == 1
    assert "writesubtitles" not in vus and "subtitleslangs" not in vus


@pytest.mark.parametrize("url", ["https://www.instagram.com/p/ABC/", "https://www.instagram.com/reel/ABC/"])
def test_instagram_routage_extension(url):
    appels = []

    def faux(u, options):
        appels.append(options)
        assert options["noplaylist"] is True
        return {"description": "l", "uploader": "a"}

    e = video_en_ligne.extraire(url, faux)
    assert len(appels) == 1 and appels[0]["skip_download"] is True
    assert e.fichiers == [] and e.texte == "l" and e.meta["auteur"] == "a"


def test_ytdlp_info_none_ou_playlist():
    with pytest.raises(ExtractionError):
        video_en_ligne.extraire("https://youtu.be/x", lambda u, o: None)
    e = video_en_ligne.extraire("https://youtu.be/x", lambda u, o: {"entries": [{"title": "Premier", "description": "d"}]})
    assert e.titre == "Premier"


def test_github_un_fichier_en_echec_ignore():
    def h(request):
        p = request.url.path
        if p == "/repos/o/r/git/trees/main":
            return httpx.Response(200, json={"tree": [
                {"path": "skills/a/SKILL.md", "type": "blob"}, {"path": "skills/b/SKILL.md", "type": "blob"}]})
        if p == "/repos/o/r/contents/skills/a/SKILL.md":
            return httpx.Response(404)
        if p == "/repos/o/r/contents/skills/b/SKILL.md":
            return httpx.Response(200, json={"content": _b64("skill b"), "encoding": "base64"})
        return handler_repo(request)

    e = github.extraire("https://github.com/o/r", client(h))
    assert "skill b" in e.texte and "skills/a/SKILL.md" not in e.texte


def test_github_ref_respectee():
    vus = []

    def h(request):
        vus.append((request.url.path, dict(request.url.params)))
        if request.url.path == "/repos/o/r/git/trees/dev":
            return httpx.Response(200, json={"tree": [{"path": "skills/a/SKILL.md", "type": "blob"}]})
        if request.url.path == "/repos/o/r/contents/skills/a/SKILL.md":
            return httpx.Response(200, json={"content": _b64("sur dev"), "encoding": "base64"})
        return handler_repo(request)

    e = github.extraire("https://github.com/o/r/tree/dev/skills/a", client(h))
    assert "sur dev" in e.texte
    assert ("/repos/o/r/contents/skills/a/SKILL.md", {"ref": "dev"}) in vus


def test_github_readme_limite_a_la_moitie():
    def h(request):
        if request.url.path == "/repos/o/r/readme":
            return httpx.Response(200, json={"content": _b64("x" * 50_000), "encoding": "base64"})
        return handler_repo(request)

    e = github.extraire("https://github.com/o/r", client(h))
    assert "skill a" in e.texte and len(e.texte) <= github.MAX_CARACTERES
    assert e.texte.index("## skills/a/SKILL.md") <= github.MAX_CARACTERES // 2 + 20


def test_github_json_illisible():
    with pytest.raises(ExtractionError, match="illisible"):
        github.extraire("https://github.com/o/r", client(lambda r: httpx.Response(200, text="pas du json")))
