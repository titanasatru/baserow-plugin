"""Baserow REST API client (standard library only).

Endpoint reference (public Baserow API):
- JWT login:  POST /api/user/token-auth/  {"email", "password"} -> {"token"}
- API token:  Authorization: Token <token>
- Databases:   GET /api/applications/                     (application type "database")
- Tables:      GET /api/database/tables/database/{id}/
- Rows:        GET /api/database/rows/table/{table_id}/?page=&size=
- Row get:     GET /api/database/rows/table/{table_id}/{row_id}/
- Row create:  POST /api/database/rows/table/{table_id}/   (body: field_name -> value)
- Row update:  PATCH /api/database/rows/table/{table_id}/{row_id}/
- Row delete:  DELETE /api/database/rows/table/{table_id}/{row_id}/
"""

import json
import mimetypes
import os
import urllib.error
import urllib.request
from urllib.parse import urlencode, urljoin
from uuid import uuid4


class BaserowError(Exception):
    """Raised for API errors from Baserow."""


class BaserowClient:
    def __init__(self, base_url: str, token: str | None = None, jwt: str | None = None):
        self.base_url = base_url.rstrip("/") + "/"
        self.token = token
        self.jwt = jwt

    def _headers(self, json_body: bool = False) -> dict:
        headers = {"Accept": "application/json"}
        if json_body:
            headers["Content-Type"] = "application/json"
        if self.jwt:
            headers["Authorization"] = f"JWT {self.jwt}"
        elif self.token:
            headers["Authorization"] = f"Token {self.token}"
        return headers

    def _request(self, method: str, path: str, body: dict | None = None, params: dict | None = None) -> dict:
        url = self.base_url + path.lstrip("/")
        if params:
            suffix = urlencode(params)
            url += ("&" if "?" in url else "?") + suffix
        data = None
        headers = self._headers(json_body=body is not None)
        if body is not None:
            data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
                if not raw:
                    return {}
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")
            except Exception:
                pass
            raise BaserowError(f"{method} {url} -> HTTP {e.code}: {detail[:500]}") from e
        except urllib.error.URLError as e:
            raise BaserowError(f"Cannot reach {url}: {e.reason}") from e

    # ---- Connection / auth -------------------------------------------------
    @staticmethod
    def login(base_url: str, email: str, password: str) -> str:
        """Exchange email/password for a JWT token. Returns the token string."""
        client = BaserowClient(base_url)
        data = client._request("POST", "/api/user/token-auth/", {"email": email, "password": password})
        token = data.get("token")
        if not token:
            raise BaserowError("Login succeeded but no token returned.")
        return token

    def verify(self) -> bool:
        """Check credentials against the applications endpoint."""
        try:
            self.list_applications()
            return True
        except BaserowError:
            return False

    # ---- Databases (applications) -----------------------------------------
    @staticmethod
    def _as_list(payload) -> list:
        """Baserow returns plain JSON arrays for applications/tables; normalize."""
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            return payload.get("results", [])
        return []

    def list_applications(self) -> list:
        return self._as_list(self._request("GET", "/api/applications/"))

    def list_databases(self) -> list:
        """Return only database-type applications."""
        apps = self.list_applications()
        return [a for a in apps if a.get("type") in ("database", None)]

    def list_tables(self, database_id: int) -> list:
        return self._as_list(
            self._request("GET", f"/api/database/tables/database/{database_id}/")
        )

    # ---- Rows ---------------------------------------------------------------
    def list_rows(self, table_id: int, page: int = 1, size: int = 100, search: str | None = None, filter_field: str | None = None, filter_value=None) -> dict:
        params = {"page": page, "size": size}
        if search:
            params["search"] = search
        if filter_field and filter_value is not None:
            # Baserow filter syntax: queried_field, filter_type, value
            params["filter__field_" + str(filter_field)] = str(filter_value)
            params["filter__type_" + str(filter_field)] = "equal"
        return self._request("GET", f"/api/database/rows/table/{table_id}/", params=params)

    def get_row(self, table_id: int, row_id: int) -> dict:
        return self._request("GET", f"/api/database/rows/table/{table_id}/{row_id}/")

    def create_row(self, table_id: int, values: dict) -> dict:
        return self._request("POST", f"/api/database/rows/table/{table_id}/", body=values)

    def update_row(self, table_id: int, row_id: int, values: dict) -> dict:
        return self._request("PATCH", f"/api/database/rows/table/{table_id}/{row_id}/", body=values)

    def delete_row(self, table_id: int, row_id: int) -> bool:
        self._request("DELETE", f"/api/database/rows/table/{table_id}/{row_id}/")
        return True

    # ---- File upload ---------------------------------------------------------
    def upload_file(self, file_path: str) -> dict:
        """Upload a file to Baserow and return the file object for attachment.

        Uses the multipart endpoint `/api/user-files/upload-file/`.
        The returned `name` (hashed) must be used when attaching to a file field.
        """
        if not os.path.isfile(file_path):
            raise BaserowError(f"File not found: {file_path}")

        filename = os.path.basename(file_path)
        mime = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        boundary = f"----A0Boundary{uuid4().hex}"

        with open(file_path, "rb") as f:
            file_bytes = f.read()

        body = bytearray()
        body += f"--{boundary}\r\n".encode()
        body += f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode()
        body += f"Content-Type: {mime}\r\n\r\n".encode()
        body += file_bytes
        body += b"\r\n"
        body += f"--{boundary}--\r\n".encode()

        url = self.base_url.rstrip("/") + "/api/user-files/upload-file/"
        req = urllib.request.Request(url, data=bytes(body), method="POST")
        req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
        req.add_header("Accept", "application/json")
        for k, v in self._headers().items():
            req.add_header(k, v)

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8")
            except Exception:
                pass
            raise BaserowError(f"Upload failed: HTTP {e.code}: {detail[:500]}") from e
        except urllib.error.URLError as e:
            raise BaserowError(f"Cannot reach {url}: {e.reason}") from e

    def attach_file(self, table_id: int, row_id: int, field_id: int, file_obj: dict) -> dict:
        """Attach an uploaded file object to a file field on a row."""
        row = self.get_row(table_id, row_id)
        existing = row.get(f"field_{field_id}") or []
        return self.update_row(table_id, row_id, {f"field_{field_id}": existing + [file_obj]})

