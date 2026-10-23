"""Extraction du contenu d'un lien, sans IA."""

import ssl

import httpx
import truststore

UA = "Mozilla/5.0 (Claude Toolkit)"


def client_http() -> httpx.Client:
    """Client HTTP qui utilise le magasin de certificats du système (proxys TLS d'entreprise inclus)."""
    return httpx.Client(
        verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),
        timeout=httpx.Timeout(20),
        follow_redirects=True,
        headers={"User-Agent": UA},
    )
