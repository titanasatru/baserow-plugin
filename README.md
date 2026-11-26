# Baserow plugin for Agent Zero

Tight n8n-style Baserow node clone: login/add a connection, pick a database → table, run row operations.

## Features
- **Connections** (n8n-style credentials manager)
  - API token OR email/password (JWT login).
  - `list_connections`, `add_connection`, `remove_connection`, `test_connection`.
- **Database/table selection**
  - `list_databases` (applications), `list_tables` (per database id).
  - Bank-level config UI (`webui/config.html`) with connection manager + test button.
- **Row operations** (table-level)
  - `list_rows`, `get_row`, `create_row`, `update_row`, `delete_row`, `search_rows`.

## Endpoints used (Baserow REST API)
- Auth: `POST /api/user/token-auth/` (JWT), `Authorization: Token <key>` or `Authorization: JWT <token>`.
- Databases: `GET /api/applications/`
- Tables: `GET /api/database/tables/database/{database_id}/`
- Rows:  `GET/POST /api/database/rows/table/{table_id}/`
         `GET/PATCH/DELETE /api/database/rows/table/{table_id}/{row_id}/`

## Note on database-scoped tokens
Baserow can issue **database tokens** that are scoped to one specific database (and only its tables). These tokens authenticate fine for row endpoints but typically cannot list applications/tables. The plugin handles this: `list_databases`/`list_tables` may return permission errors, while row operations on the permitted table work.

## Agent tool usage
Ask the agent to use the `baserow` tool, or compose JSON:
```json
{
  "tool_name": "baserow",
  "tool_args": {
    "action": "create_row",
    "connection": "my_baserow",
    "table_id": 204,
    "values": "{\"Name\": \"Acme\"}"
  }
}
```
