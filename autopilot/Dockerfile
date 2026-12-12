# Builder image: everything Claude Code needs to build and test ml-reels-agent unattended.
FROM node:22-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    UV_LINK_MODE=copy \
    PNPM_HOME=/home/node/.local/share/pnpm \
    PATH=/home/node/.local/bin:/home/node/.local/share/pnpm:$PATH

RUN apt-get update && apt-get install -y --no-install-recommends \
      git jq ripgrep curl ca-certificates ffmpeg postgresql-client procps tmux less \
      build-essential python3 python3-venv \
      fonts-noto-core fonts-noto-ui-core fonts-smc \
    && rm -rf /var/lib/apt/lists/*

# Chromium system libraries for Playwright and HyperFrames (browsers are downloaded per user later)
RUN npx -y playwright@latest install-deps chromium && rm -rf /var/lib/apt/lists/*

# Claude Code + pnpm
RUN npm install -g @anthropic-ai/claude-code && corepack enable && corepack prepare pnpm@latest --activate

USER node
WORKDIR /workspace

# uv + Python 3.12 for the API, Chromium for Playwright/HyperFrames
RUN curl -LsSf https://astral.sh/uv/install.sh | sh \
    && /home/node/.local/bin/uv python install 3.12 \
    && npx -y playwright@latest install chromium

RUN git config --global user.name "ml-reels autopilot" \
    && git config --global user.email "autopilot@localhost" \
    && git config --global --add safe.directory /workspace

CMD ["sleep", "infinity"]
