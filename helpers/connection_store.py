"""Connection metadata + secret resolution for the Baserow plugin.

Connection metadata (name, base_url, auth_type) is stored in plugin config.
Credentials (token / email / password) are stored in Agent Zero's built-in
SecretsManager (usr/secrets.env) and referenced by key.
"""
import copy
from helpers.plugins import get_plugin_config, save_plugin_config
from usr.plugins.baserow.helpers.secrets_util import (
    save_connection_secret,
    get_connection_secret,
    clear_connection_secret,
)


def load_connections(agent=None):
    """Return a dict {name: metadata} from config, normalized from list form."""
    cfg = get_plugin_config("baserow", agent=agent) or {}
    raw = cfg.get("connections", []) or []
    out = {}
    if isinstance(raw, dict):
        for name, meta in raw.items():
            out[str(name)] = dict(meta or {})
    else:
        for item in raw:
            if isinstance(item, dict) and item.get("name"):
                out[str(item["name"])] = dict(item)
    return out


def save_connections(connections, agent=None):
    """Save connection metadata (no secrets) to plugin config."""
    items = []
    for name, c in connections.items():
        items.append({
            "name": str(name),
            "base_url": c.get("base_url", ""),
            "auth_type": c.get("auth_type", "token"),
        })
    profile = ""
    try:
        if agent and getattr(agent, "config", None):
            profile = agent.config.profile
    except Exception:
        profile = ""
    save_plugin_config(
        "baserow",
        project_name="",
        agent_profile=profile,
        settings={"connections": items},
    )


def store_connection_secrets(conn):
    """Persist secret fields (token/email/password) into SecretsManager."""
    name = conn.get("name", "") or "default"
    auth = conn.get("auth_type", "token")
    if auth == "token":
        tok = conn.get("token", "")
        if tok:
            save_connection_secret(name, "TOKEN", tok)
    else:
        email = conn.get("email", "")
        pw = conn.get("password", "")
        if email:
            save_connection_secret(name, "EMAIL", email)
        if pw:
            save_connection_secret(name, "PASSWORD", pw)


def resolve_connection(conn):
    """Return a connection dict with secrets resolved from SecretsManager."""
    out = copy.deepcopy(conn)
    name = conn.get("name", "") or "default"
    auth = conn.get("auth_type", "token")
    if auth == "token":
        out["token"] = get_connection_secret(name, "TOKEN")
    else:
        out["email"] = get_connection_secret(name, "EMAIL")
        out["password"] = get_connection_secret(name, "PASSWORD")
    return out


def clear_connection_secrets(conn):
    name = conn.get("name", "") or "default"
    auth = conn.get("auth_type", "token")
    if auth == "token":
        clear_connection_secret(name, "TOKEN")
    else:
        clear_connection_secret(name, "EMAIL")
        clear_connection_secret(name, "PASSWORD")
