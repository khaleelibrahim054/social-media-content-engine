"""Names used by the generation pipeline: agent commands and the files it exchanges with the agent."""

SCRIPT_COMMAND = "/write-script"
COMPOSE_COMMAND = "/compose"
CHECK_COMMAND = "/check-frames"
ERRORS_FILE = "agent_errors.txt"
BYTES_PER_MB = 1024 * 1024

# environment variables a subprocess (claude, HyperFrames) may inherit; secrets are added one by one
CHILD_ENV_PASSTHROUGH = (
    "PATH", "HOME", "USER", "LANG", "LC_ALL", "TMPDIR", "TZ",
    "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "PUPPETEER_CACHE_DIR", "PLAYWRIGHT_BROWSERS_PATH",
    "NPM_CONFIG_CACHE", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY",
)  # fmt: skip
