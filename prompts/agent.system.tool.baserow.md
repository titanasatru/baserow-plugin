### baserow:
Baserow (no-code database) integration. Manage connections (login/token), select a database and table, then run row operations, search rows, or upload/attach files.

#### Actions

| Action | Required args | Description |
|---|---|---|
| `add_connection` | `name`, `base_url`, and (`token` OR `email`+`password`) | Save a Baserow connection. With `email`+`password` the plugin logs in and stores a JWT. With `token`, it stores the API token. |
| `list_connections` | – | List saved connection names. |
| `remove_connection` | `name` | Delete a saved connection. |
| `list_databases` | `connection` | List databases (applications) in the connection. |
| `list_tables` | `connection`, `database_id` | List tables inside a database. |
| `list_rows` | `connection`, `table_id`, optional `page`, `size` | Paginated rows in a table. |
| `get_row` | `connection`, `table_id`, `row_id` | Get one row. |
| `create_row` | `connection`, `table_id`, `values` | Create a row; `values` is JSON `{"field_name": value}`. |
| `update_row` | `connection`, `table_id`, `row_id`, `values` | Update fields of a row. |
| `delete_row` | `connection`, `table_id`, `row_id` | Delete a row. |
| `search_rows` | `connection`, `table_id`, `search` | Search rows (free-text). |

#### Example (create row)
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
