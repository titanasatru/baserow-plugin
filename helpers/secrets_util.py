"""Store and resolve Baserow credentials via Agent Zero's built-in SecretsManager."""
from helpers.secrets import get_default_secrets_manager


def _key_for(name: str, field: str) -> str:
    base = name.strip().upper().replace(" ", "_").replace("-", "_")
    if not base:
        base = "BASEROW"
    return f"BASEROW_{base}_{field.upper()}"


def save_connection_secret(name: str, field: str, value: str):
    """Write a secret (token or password) into the built-in secrets store."""
    if not value:
        return
    mgr = get_default_secrets_manager()
    secrets = mgr.load_secrets()
    key = _key_for(name, field)
    secrets[key] = value
    lines = [f"{k}={v}" for k, v in secrets.items()]
    mgr.save_secrets("\n".join(lines) + "\n")


def get_connection_secret(name: str, field: str) -> str:
    """Read a secret value from the built-in secrets store.

    Tries the exact connection-name key first, then falls back to the base
    BASEROW_<FIELD> key, so renamed connections still resolve their secrets.
    """
    mgr = get_default_secrets_manager()
    secrets = mgr.load_secrets()
    exact = secrets.get(_key_for(name, field), "")
    if exact:
        return exact
    # fallbacks: generic BASEROW_<FIELD> and legacy BASEROW_BASEROW_<FIELD>
    return secrets.get(
        f"BASEROW_{field.upper()}",
        secrets.get(f"BASEROW_BASEROW_{field.upper()}", ""),
    )


def clear_connection_secret(name: str, field: str):
    """Remove a secret from the store."""
    mgr = get_default_secrets_manager()
    secrets = mgr.load_secrets()
    key = _key_for(name, field)
    if key in secrets:
        del secrets[key]
        lines = [f"{k}={v}" for k, v in secrets.items()]
        mgr.save_secrets("\n".join(lines) + "\n")
