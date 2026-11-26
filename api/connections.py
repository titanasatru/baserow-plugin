from helpers.api import ApiHandler, Request
from usr.plugins.baserow.helpers.connection_store import load_connections, resolve_connection


class Connections(ApiHandler):
    """Return configured Baserow connections with credential-present status.

    Credentials live in the built-in SecretsManager, so the UI needs to know
    whether each connection has a stored secret to display a status badge.
    """

    @classmethod
    def get_methods(cls):
        return ["GET", "POST"]

    async def process(self, input: dict, request: Request) -> dict:
        conns = load_connections()
        result = []
        for name, meta in conns.items():
            resolved = resolve_connection(meta)
            has_secret = bool(
                resolved.get("token") or resolved.get("password") or resolved.get("email")
            )
            result.append({
                "name": name,
                "base_url": meta.get("base_url", ""),
                "auth_type": meta.get("auth_type", "token"),
                "has_secret": has_secret,
            })
        return {"connections": result}
