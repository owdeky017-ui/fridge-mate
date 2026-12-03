const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const PASSCODE_STORAGE_KEY = "fridgemate_passcode";

export function getStoredPasscode() {
  return localStorage.getItem(PASSCODE_STORAGE_KEY) || "";
}

export function setStoredPasscode(code) {
  localStorage.setItem(PASSCODE_STORAGE_KEY, code.trim());
}

export function clearStoredPasscode() {
  localStorage.removeItem(PASSCODE_STORAGE_KEY);
}

async function request(path, options = {}) {
  const passcode = getStoredPasscode();
  const headers = {
    "Content-Type": "application/json",
    ...(passcode ? { "X-Fridge-Passcode": passcode } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (data && data.detail) {
        detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore JSON parse failure on non-JSON error responses
    }
    const err = new Error(detail);
    err.status = response.status;
    throw err;
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}

export const api = {
  getHealth() {
    return request("/api/health");
  },

  getAuthStatus() {
    return request("/api/auth/status");
  },

  verifyPasscode(passcode) {
    return request("/api/auth/verify", {
      method: "POST",
      body: JSON.stringify({ passcode }),
    });
  },

  getPresets() {
    return request("/api/presets");
  },

  getItems({ storage_zone = "all", item_state = "all" } = {}) {
    const params = new URLSearchParams();
    if (storage_zone && storage_zone !== "all") {
      params.set("storage_zone", storage_zone);
    }
    if (item_state && item_state !== "all") {
      params.set("item_state", item_state);
    }
    const qs = params.toString();
    return request(`/api/items${qs ? `?${qs}` : ""}`);
  },

  createItem(payload) {
    return request("/api/items", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  parseItemsText(payload) {
    return request("/api/items/parse-text", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  createItemsBulk(items) {
    return request("/api/items/bulk", {
      method: "POST",
      body: JSON.stringify({ items }),
    });
  },

  updateItem(id, payload) {
    return request(`/api/items/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  openItem(id, payload = { portion: "half" }) {
    return request(`/api/items/${id}/open`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  freezeItem(id, payload = {}) {
    return request(`/api/items/${id}/freeze`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  consumeItem(id, reason = "eaten") {
    return request(`/api/items/${id}/consume`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    });
  },

  deleteItem(id) {
    return request(`/api/items/${id}`, {
      method: "DELETE",
    });
  },

  logCookedDish(payload) {
    return request("/api/items/cooked-dish", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  suggestRecipes(payload) {
    return request("/api/recipes/suggest", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getCookingHistory(days = null) {
    const qs = days ? `?days=${days}` : "";
    return request(`/api/cooking-history${qs}`);
  },

  addCookingHistory(payload) {
    return request("/api/cooking-history", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteCookingHistory(id) {
    return request(`/api/cooking-history/${id}`, {
      method: "DELETE",
    });
  },

  getShoppingList() {
    return request("/api/shopping");
  },

  planGroceries(payload) {
    return request("/api/shopping/plan", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  addShoppingItem(payload) {
    return request("/api/shopping/items", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  bulkAddShoppingItems(items, replaceExisting = false) {
    return request("/api/shopping/items/bulk", {
      method: "POST",
      body: JSON.stringify({ items, replace_existing: replaceExisting }),
    });
  },

  updateShoppingItem(id, payload) {
    return request(`/api/shopping/items/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deleteShoppingItem(id) {
    return request(`/api/shopping/items/${id}`, {
      method: "DELETE",
    });
  },

  clearShoppingItems(checkedOnly = false) {
    return request(`/api/shopping/items?checked_only=${checkedOnly ? "true" : "false"}`, {
      method: "DELETE",
    });
  },

  importCheckedGroceries() {
    return request("/api/shopping/import-checked", {
      method: "POST",
    });
  },

  getStaples() {
    return request("/api/staples");
  },

  createStaple(payload) {
    return request("/api/staples", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteStaple(id) {
    return request(`/api/staples/${id}`, {
      method: "DELETE",
    });
  },

  pushStaplesToShopping(stapleIds = null) {
    return request("/api/staples/to-shopping", {
      method: "POST",
      body: JSON.stringify({ staple_ids: stapleIds }),
    });
  },

  getPriceDashboard() {
    return request("/api/prices/summary");
  },

  createReceipt(payload) {
    return request("/api/prices/receipts", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteReceipt(id) {
    return request(`/api/prices/receipts/${id}`, {
      method: "DELETE",
    });
  },

  createPriceEntry(payload) {
    return request("/api/prices/entries", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deletePriceEntry(id) {
    return request(`/api/prices/entries/${id}`, {
      method: "DELETE",
    });
  },

  getIcsUrl(id) {
    const passcode = getStoredPasscode();
    const qs = passcode ? `?passcode=${encodeURIComponent(passcode)}` : "";
    return `${API_BASE}/api/items/${id}/ics${qs}`;
  },
};
