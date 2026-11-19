# Image unique : le paquet claude_toolkit (site + CLI). Les fiches (resources/, situations.yaml) vivent
# dans un clone git séparé, monté en volume sur /data/repo (voir deploy/docker-compose.yml).
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git openssh-client tini \
    && rm -rf /var/lib/apt/lists/* \
    # Le clone monté en volume peut appartenir à un autre utilisateur que celui du conteneur ;
    # sans ça, git refuse d'y opérer ("dubious ownership").
    && git config --system --add safe.directory '*'

RUN useradd --uid 1000 --create-home --shell /bin/bash app

WORKDIR /app
COPY pyproject.toml ./
COPY src/ src/
RUN pip install --no-cache-dir .

USER app
ENV PYTHONDONTWRITEBYTECODE=1 \
    HOME=/home/app

EXPOSE 8000
# tini en PID 1 récolte les processus orphelins de git/ssh ; sans lui, les zombies s'accumulent jusqu'à
# la limite de PID du conteneur et plus aucun git ne peut démarrer.
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["toolkit", "serve", "--root", "/data/repo", "--host", "0.0.0.0", "--port", "8000"]
