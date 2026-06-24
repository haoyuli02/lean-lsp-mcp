"""Centralized configuration: all lean-lsp-mcp environment variables in one place.

This module is the single source of truth for the environment variables the
server reads. Each value is resolved live from ``os.environ`` on every call so
that runtime changes (and test ``monkeypatch.setenv``) take effect — nothing is
cached at import time.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)


# --- Environment variable names (single source of truth) ---
ACTIVE_TRANSPORT_ENV = "LEAN_LSP_MCP_ACTIVE_TRANSPORT"
MAX_OPEN_FILES_ENV = "LEAN_LSP_MAX_OPEN_FILES"
TEST_MODE_ENV = "LEAN_LSP_TEST_MODE"
PROJECT_PATH_ENV = "LEAN_PROJECT_PATH"
AUTH_TOKEN_ENV = "LEAN_LSP_MCP_TOKEN"
BUILD_CONCURRENCY_ENV = "LEAN_BUILD_CONCURRENCY"
LOG_FILE_CONFIG_ENV = "LEAN_LOG_FILE_CONFIG"
LOG_LEVEL_ENV = "LEAN_LOG_LEVEL"
DISABLED_TOOLS_ENV = "LEAN_MCP_DISABLED_TOOLS"
TOOL_DESCRIPTIONS_ENV = "LEAN_MCP_TOOL_DESCRIPTIONS"
INSTRUCTIONS_ENV = "LEAN_MCP_INSTRUCTIONS"
LOOGLE_LOCAL_ENV = "LEAN_LOOGLE_LOCAL"
LOOGLE_CACHE_DIR_ENV = "LEAN_LOOGLE_CACHE_DIR"
LOOGLE_URL_ENV = "LOOGLE_URL"
LOOGLE_HEADERS_ENV = "LOOGLE_HEADERS"
REPL_ENV = "LEAN_REPL"
REPL_PATH_ENV = "LEAN_REPL_PATH"
REPL_TIMEOUT_ENV = "LEAN_REPL_TIMEOUT"
REPL_MEM_MB_ENV = "LEAN_REPL_MEM_MB"
STATE_SEARCH_URL_ENV = "LEAN_STATE_SEARCH_URL"
HAMMER_URL_ENV = "LEAN_HAMMER_URL"
# LSP inactivity timeouts (seconds, float).  Override the per-call inactivity
# windows the server passes to `client.get_diagnostics(...)`.  On a very large
# Lean file an elaboration legitimately takes several minutes; if the worker
# does not emit LSP progress notifications during that time, the old hardcoded
# 15s / 30s defaults killed the call, leading to repeated worker restarts and
# zero progress.  These knobs let callers raise the window to whatever fits
# their workload; the existing tight defaults are preserved when unset.
DIAG_INACTIVITY_TIMEOUT_ENV = "LEAN_LSP_DIAG_INACTIVITY_TIMEOUT"
GOAL_INACTIVITY_TIMEOUT_ENV = "LEAN_LSP_GOAL_INACTIVITY_TIMEOUT"
RUN_CODE_INACTIVITY_TIMEOUT_ENV = "LEAN_LSP_RUN_CODE_INACTIVITY_TIMEOUT"
RUN_CODE_AXIOM_INACTIVITY_TIMEOUT_ENV = "LEAN_LSP_RUN_CODE_AXIOM_INACTIVITY_TIMEOUT"

# --- Default backends (the shared public services) ---
DEFAULT_LOOGLE_URL = "https://loogle.lean-lang.org"
DEFAULT_STATE_SEARCH_URL = "https://premise-search.com"
DEFAULT_HAMMER_URL = "http://leanpremise.net"

_TRUTHY = ("1", "true", "yes")


# --- Transport / project ---
def active_transport() -> str:
    return os.environ.get(ACTIVE_TRANSPORT_ENV, "stdio").strip().lower() or "stdio"


def project_path() -> str:
    return os.environ.get(PROJECT_PATH_ENV, "").strip()


def auth_token() -> str | None:
    return os.environ.get(AUTH_TOKEN_ENV)


def test_mode() -> bool:
    return bool(os.environ.get(TEST_MODE_ENV))


def max_open_files() -> int:
    raw_value = os.environ.get(MAX_OPEN_FILES_ENV, "4")
    try:
        value = int(raw_value)
    except ValueError:
        logger.warning("Invalid %s=%s, defaulting to 4.", MAX_OPEN_FILES_ENV, raw_value)
        return 4
    if value < 1:
        logger.warning("Invalid %s=%s, defaulting to 4.", MAX_OPEN_FILES_ENV, raw_value)
        return 4
    return value


# --- Build / logging ---
def build_concurrency() -> str:
    mode = os.environ.get(BUILD_CONCURRENCY_ENV, "allow").strip().lower()
    if mode not in {"allow", "cancel", "share"}:
        logger.warning(
            "Invalid %s=%s, defaulting to allow.", BUILD_CONCURRENCY_ENV, mode
        )
        mode = "allow"
    return mode


def log_file_config() -> str | None:
    return os.environ.get(LOG_FILE_CONFIG_ENV, None)


def log_level() -> str:
    return os.environ.get(LOG_LEVEL_ENV, "INFO")


# --- Tool configuration overrides ---
def disabled_tools_raw() -> str | None:
    return os.environ.get(DISABLED_TOOLS_ENV)


def tool_descriptions_raw() -> str:
    return os.environ.get(TOOL_DESCRIPTIONS_ENV, "").strip()


def instructions_override() -> str | None:
    return os.environ.get(INSTRUCTIONS_ENV)


# --- Loogle ---
def loogle_local_enabled() -> bool:
    return os.environ.get(LOOGLE_LOCAL_ENV, "").lower() in _TRUTHY


def loogle_cache_dir() -> str | None:
    return os.environ.get(LOOGLE_CACHE_DIR_ENV)


def loogle_url() -> str:
    return os.environ.get(LOOGLE_URL_ENV, DEFAULT_LOOGLE_URL)


def loogle_headers_raw() -> str | None:
    return os.environ.get(LOOGLE_HEADERS_ENV)


# --- Remote search backends ---
def state_search_url() -> str:
    return os.environ.get(STATE_SEARCH_URL_ENV, DEFAULT_STATE_SEARCH_URL)


def hammer_url() -> str:
    return os.environ.get(HAMMER_URL_ENV, DEFAULT_HAMMER_URL)


def is_custom_backend(env_var: str, default_url: str) -> bool:
    """True when the user configured a self-hosted backend for a tool.

    A custom (non-default) URL means requests do not hit the shared public
    service, so the rate limit no longer applies.
    """
    configured = os.environ.get(env_var, "").strip()
    return bool(configured) and configured.rstrip("/") != default_url.rstrip("/")


# --- REPL ---
def repl_enabled() -> bool:
    return os.environ.get(REPL_ENV, "").lower() in _TRUTHY


def repl_path() -> str | None:
    return os.environ.get(REPL_PATH_ENV)


def repl_timeout() -> int:
    return int(os.environ.get(REPL_TIMEOUT_ENV, "60"))


def repl_mem_mb() -> int:
    return int(os.environ.get(REPL_MEM_MB_ENV, "8192"))


# --- LSP inactivity timeouts ---
def _float_env(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError:
        logger.warning("Invalid %s=%s, defaulting to %s.", name, raw, default)
        return default
    if value <= 0:
        logger.warning("Invalid %s=%s (must be > 0), defaulting to %s.", name, raw, default)
        return default
    return value


def diag_inactivity_timeout() -> float:
    """Inactivity timeout (s) for the `lean_diagnostic_messages` / `lean_code_actions`
    paths.  Upstream default is 15.0 — too short for large files where the
    elaborator can be CPU-busy for minutes without LSP progress notifications,
    leading to spurious LSP timeouts and worker restarts.
    """
    return _float_env(DIAG_INACTIVITY_TIMEOUT_ENV, 15.0)


def goal_inactivity_timeout() -> float:
    """Inactivity timeout (s) for the cold-file `get_goal` fallback that drives a
    full-file elaboration via `get_diagnostics`.  Upstream default 30.0.
    """
    return _float_env(GOAL_INACTIVITY_TIMEOUT_ENV, 30.0)


def run_code_inactivity_timeout() -> float:
    """Inactivity timeout (s) for the `lean_run_code` diagnostics fetch.
    Upstream default 15.0.
    """
    return _float_env(RUN_CODE_INACTIVITY_TIMEOUT_ENV, 15.0)


def run_code_axiom_inactivity_timeout() -> float:
    """Inactivity timeout (s) for the axiom-check step of `lean_run_code`.
    Upstream default 120.0.
    """
    return _float_env(RUN_CODE_AXIOM_INACTIVITY_TIMEOUT_ENV, 120.0)
