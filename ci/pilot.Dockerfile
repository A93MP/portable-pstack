FROM node:22-bookworm-slim@sha256:3f85f6ebae3420802287ac84c5d8f12390b5b594d1348c23940151ea59a2e3e6

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 git ca-certificates bubblewrap \
    && rm -rf /var/lib/apt/lists/* \
    && npm install --global @openai/codex@0.177.3

WORKDIR /workspace
