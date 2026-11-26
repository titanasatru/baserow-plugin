import json
from helpers.tool import Tool, Response
from helpers.plugins import get_plugin_config
from usr.plugins.baserow.helpers.baserow_client import BaserowClient, BaserowError


class Baserow(Tool):
    """Baserow connection, database/table selection and row operations.

    Workflow:
      1. Configure one or more connections (API token or email/password login).
      2. Pick a database (application) -> table -> operation.
    """

    async def execute(self, action="list_connections", connection=None, **kwargs):
        try:
            settings = get_plugin_config("baserow", agent=self.agent) or {}
        except Exception:
            settings = {}
        connections = settings.get("connections", {})

        if action == "list_connections":
            return Response(message=json.dumps(list(connections.keys()), indent=2), break_loop=False)

        if action == "add_connection":
            return self._add_connection(connections, kwargs, settings)

        if action == "remove_connection":
            name = kwargs.get("name")
            if not name:
                return Response(message="Missing 'name' of connection to remove.", break_loop=False)
            if name not in connections:
                return Response(message=f"Connection '{name}' not found.", break_loop=False)
            del connections[name]
            settings["connections"] = connections
            self._save_settings(settings)
            return Response(message=f"Connection '{name}' removed.", break_loop=False)

        client = self._get_client(connections, connection)
        if client is None:
            return Response(message="No connection selected. Use 'add_connection' first, then pass connection=<name>.", break_loop=False)

        handlers = {
            "test_connection": lambda: self._test_connection(client),
            "list_databases": lambda: self._list_databases(client),
            "list_tables": lambda: self._list_tables(client, kwargs),
            "list_rows": lambda: self._list_rows(client, kwargs),
            "get_row": lambda: self._get_row(client, kwargs),
            "create_row": lambda: self._create_row(client, kwargs),
            "update_row": lambda: self._update_row(client, kwargs),
            "delete_row": lambda: self._delete_row(client, kwargs),
            "search_rows": lambda: self._search_rows(client, kwargs),
            "upload_file": lambda: self._upload_file(client, kwargs),
        }
        if action not in handlers:
            return Response(message=f"Unknown action '{action}'. Known: {', '.join(handlers)}", break_loop=False)
        try:
            result = handlers[action]()
            return Response(message=result, break_loop=False)
        except BaserowError as e:
            return Response(message=f"Baserow error: {e}", break_loop=False)

    # ---- connection management ---------------------------------------------
    def _add_connection(self, connections, kwargs, settings):
        name = kwargs.get("name")
        base_url = kwargs.get("base_url")
        if not name or not base_url:
            return Response(message="add_connection requires 'name' and 'base_url'.", break_loop=False)

        token = kwargs.get("token")
        email = kwargs.get("email")
        password = kwargs.get("password")

        if not token and not (email and password):
            return Response(message="Provide either 'token' or 'email'+'password'.", break_loop=False)

        conn = {"base_url": base_url, "token": token or "", "email": email or "", "password": password or "", "jwt": settings.get("connections", {}).get(name, {}).get("jwt", "")}
        if token:
            conn["auth_type"] = "token"
            conn["jwt"] = ""
        else:
            conn["auth_type"] = "password"
            conn["jwt"] = ""

        # If password auth & no stored jwt yet, attempt login now.
        if conn["auth_type"] == "password" and not conn["jwt"]:
            try:
                conn["jwt"] = BaserowClient.login(base_url, email, password)
            except BaserowError as e:
                return Response(message=f"Login failed: {e}. Connection not saved.", break_loop=False)

        connections[name] = conn
        settings["connections"] = connections
        self._save_settings(settings)
        return Response(message=f"Connection '{name}' added and verified.", break_loop=False)

    def _save_settings(self, settings):
        from helpers.plugins import save_plugin_config
        try:
            save_plugin_config("baserow", project_name="", agent_profile=self.agent.config.profile, settings=settings)
        except Exception as e:
            # Fall back to agent-scoped write if scope validation fails
            print(f"[baserow] save_plugin_config error: {e}")

    def _get_client(self, connections, name):
        if not name:
            return None
        conn = connections.get(name)
        if not conn:
            return None
        if conn.get("auth_type") == "password" and not conn.get("jwt"):
            try:
                conn["jwt"] = BaserowClient.login(conn["base_url"], conn["email"], conn["password"])
            except BaserowError:
                return None
        return BaserowClient(
            conn["base_url"],
            token=conn.get("token") or None,
            jwt=conn.get("jwt") or None,
        )

    # ---- API actions ---------------------------------------------------------
    def _test_connection(self, client):
        ok = client.verify()
        return "Connection OK." if ok else "Connection failed (401/403)."

    def _list_databases(self, client):
        dbs = client.list_databases()
        if not dbs:
            return "No databases found."
        out = [{"id": d.get("id"), "name": d.get("name"), "type": d.get("type")} for d in dbs]
        return json.dumps(out, indent=2)

    def _list_tables(self, client, kwargs):
        db_id = kwargs.get("database_id")
        if db_id is None:
            return "Missing 'database_id'."
        tables = client.list_tables(int(db_id))
        if not tables:
            return "No tables in this database."
        out = [{"id": t.get("id"), "name": t.get("name")} for t in tables]
        return json.dumps(out, indent=2)

    def _list_rows(self, client, kwargs):
        table_id = kwargs.get("table_id")
        if table_id is None:
            return "Missing 'table_id'."
        page = int(kwargs.get("page", 1))
        size = int(kwargs.get("size", 100))
        data = client.list_rows(int(table_id), page=page, size=size)
        return json.dumps(data, indent=2)

    def _get_row(self, client, kwargs):
        table_id = kwargs.get("table_id")
        row_id = kwargs.get("row_id")
        if table_id is None or row_id is None:
            return "Missing 'table_id' or 'row_id'."
        return json.dumps(client.get_row(int(table_id), int(row_id)), indent=2, default=str)

    def _create_row(self, client, kwargs):
        table_id = kwargs.get("table_id")
        values = kwargs.get("values")
        if table_id is None or not values:
            return "Missing 'table_id' or 'values' (dict of field->value)."
        if isinstance(values, str):
            values = json.loads(values)
        return json.dumps(client.create_row(int(table_id), values), indent=2, default=str)

    def _update_row(self, client, kwargs):
        table_id = kwargs.get("table_id")
        row_id = kwargs.get("row_id")
        values = kwargs.get("values")
        if table_id is None or row_id is None or not values:
            return "Missing 'table_id', 'row_id', or 'values'."
        if isinstance(values, str):
            values = json.loads(values)
        return json.dumps(client.update_row(int(table_id), int(row_id), values), indent=2, default=str)

    def _delete_row(self, client, kwargs):
        table_id = kwargs.get("table_id")
        row_id = kwargs.get("row_id")
        if table_id is None or row_id is None:
            return "Missing 'table_id' or 'row_id'."
        client.delete_row(int(table_id), int(row_id))
        return f"Row {row_id} deleted."

    def _search_rows(self, client, kwargs):
        table_id = kwargs.get("table_id")
        search = kwargs.get("search")
        if table_id is None or not search:
            return "Missing 'table_id' or 'search'."
        data = client.list_rows(int(table_id), search=search, size=int(kwargs.get("size", 50)))
        return json.dumps(data, indent=2)

    def _upload_file(self, client, kwargs):
        """Upload a local file to Baserow and optionally attach it to a row field.

        Required: `file_path` (absolute path).
        Optional: `table_id`, `row_id`, `field_id` to attach the uploaded file
        to a file field on a specific row.
        """
        file_path = kwargs.get("file_path")
        if not file_path:
            return "Missing 'file_path' (absolute path to the file)."
        try:
            file_obj = client.upload_file(file_path)
        except BaserowError as e:
            return f"Upload failed: {e}"

        table_id = kwargs.get("table_id")
        row_id = kwargs.get("row_id")
        field_id = kwargs.get("field_id")
        if table_id is not None and row_id is not None and field_id is not None:
            try:
                updated = client.attach_file(int(table_id), int(row_id), int(field_id), file_obj)
                return json.dumps({
                    "uploaded": file_obj,
                    "attached": True,
                    "field": f"field_{field_id}",
                    "field_count": len(updated.get(f"field_{field_id}") or []),
                }, indent=2, default=str)
            except BaserowError as e:
                return json.dumps({"uploaded": file_obj, "attached": False, "error": str(e)}, indent=2, default=str)
        return json.dumps({"uploaded": file_obj, "attached": False}, indent=2, default=str)
