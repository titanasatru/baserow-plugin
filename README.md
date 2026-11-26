# Baserow plugin for Agent Zero

A complete Baserow integration: manage connections (API token or email/password), select databases and tables, run row operations, and upload/attach files.

## Features

- **Connections** — manage multiple named connections with API token or email/password (JWT) auth. Credentials are stored in Agent Zero's built-in SecretsManager, not in plaintext config.
- **Database / table selection** — `list_databases` (applications), `list_tables` (per database id).
- **Row operations** — `list_rows`, `get_row`, `create_row`, `update_row`, `delete_row`, `search_rows`.
- **File upload & attach** — `upload_file` uploads a local file to Baserow and can attach it to a file field on a row (`attach_file`).
- **WebUI settings page** — manage connections visually with credential-stored status badges and a connection test button.

## Endpoints used (Baserow REST API)

- Auth: `POST /api/user/token-auth/` (JWT), `Authorization: Token <key>` or `Authorization: JWT <token>`.
- Databases: `GET /api/applications/`
- Tables: `GET /api/database/tables/database/{database_id}/`
- Rows: `GET/POST /api/database/rows/table/{table_id}/`
         `GET/PATCH/DELETE /api/database/rows/table/{table_id}/{row_id}/`
- File upload: `POST /api/user-files/upload-file/`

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

### Upload a file (and attach it to a row field)

```json
{
  "tool_name": "baserow",
  "tool_args": {
    "action": "upload_file",
    "connection": "my_baserow",
    "file_path": "/path/to/image.png",
    "table_id": 189,
    "row_id": 1,
    "field_id": 1330
  }
}
```

## Development layout

```
api/                 API handlers (test_connection, connections)
helpers/             shared logic (client, connection store, secrets util)
prompts/             agent tool prompt docs
tools/               agent tool implementation
webui/               settings UI (config.html, store.js, thumbnail.png)
```
