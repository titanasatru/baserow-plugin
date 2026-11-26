import { createStore } from "/js/AlpineStore.js";
import * as API from "/js/api.js";
import { toastFrontendSuccess, toastFrontendError } from "/components/notifications/notification-store.js";

const API_BASE = "/api/plugins/baserow";

export const store = createStore("baserowConfig", {
  config: null,
  status: "idle",

  init() {},
  onOpen() {},
  cleanup() {},

  async load(config) {
    this.config = config;
    if (!config.connections) config.connections = [];
    await this.loadStatus();
    this.status = "ready";
  },

  async loadStatus() {
    if (!this.config) return;
    try {
      const data = await API.callJsonApi(`${API_BASE}/connections`);
      const statusMap = {};
      for (const c of data.connections || []) {
        statusMap[c.name] = { has_secret: !!c.has_secret, auth_type: c.auth_type };
      }
      for (const conn of this.config.connections) {
        const s = statusMap[conn.name];
        conn.has_secret = s ? s.has_secret : false;
      }
    } catch (e) {
      // keep current state on failure
    }
  },

  addConnection() {
    if (!this.config) return;
    this.config.connections.push({
      name: "",
      base_url: "",
      auth_type: "token",
      token: "",
      email: "",
      password: "",
      testing: false,
      statusText: "",
      has_secret: false,
    });
  },

  removeConnection(idx) {
    if (!this.config) return;
    this.config.connections.splice(idx, 1);
  },

  async testConnection(conn) {
    if (!conn) return;
    if (!conn.name) {
      conn.statusText = "Enter a connection name first.";
      toastFrontendError("Connection name required before testing", "Baserow");
      return;
    }
    if (!conn.base_url) {
      conn.statusText = "Enter the base URL first.";
      toastFrontendError("Base URL required before testing", "Baserow");
      return;
    }
    conn.testing = true;
    conn.statusText = "Testing…";
    const originalText = conn.statusText;
    try {
      const data = await API.callJsonApi(`${API_BASE}/test_connection`, { connection: conn });
      if (data.ok) {
        conn.statusText = "Connected ✓";
        conn.has_secret = true;
        toastFrontendSuccess("Baserow connection works", "Baserow");
        if (data.jwt) conn.jwt = data.jwt;
      } else {
        conn.statusText = "Failed: " + (data.error || "unknown");
        conn.has_secret = false;
        toastFrontendError("Baserow connection failed", "Baserow");
      }
    } catch (e) {
      conn.statusText = "Error: " + e.message;
      toastFrontendError("Baserow connection error", "Baserow");
    } finally {
      conn.testing = false;
      // ensure the label always refreshes
      if (conn.statusText === originalText && conn.testing === false) {
        // no-op
      }
    }
  },
});
