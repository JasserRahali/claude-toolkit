"""Extraction du contenu des fichiers : PDF."""

from pathlib import Path

from .liens import ExtractionError, Extrait

MAX_PAGES = 200
MAX_PDF = 100 * 1024 * 1024


def extraire_pdf(chemin: Path) -> Extrait:
    from pypdf import PdfReader

    chemin = Path(chemin)
    if chemin.stat().st_size > MAX_PDF:
        raise ExtractionError("PDF trop gros (> 100 Mo).")
    try:
        lecteur = PdfReader(str(chemin))
        if lecteur.is_encrypted:
            raise ExtractionError("PDF protégé par un mot de passe.")
        titre = ""
        try:
            titre = ((lecteur.metadata.title if lecteur.metadata else "") or "").strip()
        except Exception:
            pass
        pages = []
        for page in lecteur.pages[:MAX_PAGES]:
            pages.append((page.extract_text() or "").strip())
        total = len(lecteur.pages)
    except ExtractionError:
        raise
    except Exception as e:
        raise ExtractionError(f"PDF illisible ({type(e).__name__}).") from e
    meta = {"pages": total}
    if total > MAX_PAGES:
        meta["tronque"] = True
    return Extrait(
        titre=titre or chemin.stem.replace("-", " ").replace("_", " "),
        texte="\n\n".join(p for p in pages if p),
        meta=meta,
    )
