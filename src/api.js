const API = "/api";

async function request(path, options) {
  const response = await fetch(`${API}${path}`, options);
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch {
      // Leave the HTTP status text as a useful fallback.
    }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

export const api = {
  session: () => request("/auth/session"),
  register: (username, password) => request("/auth/register", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username, password }) }),
  login: (username, password) => request("/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username, password }) }),
  logout: () => request("/auth/logout", { method: "POST" }),
  health: () => request("/health"),
  documents: () => request("/documents"),
  upload: (files, collectionName) => {
    const body = new FormData();
    files.forEach((file) => body.append("files", file));
    if (collectionName) body.append("collection_name", collectionName);
    return request(`/documents/upload${collectionName ? `?collection_name=${encodeURIComponent(collectionName)}` : ""}`, { method: "POST", body });
  },
  removeDocument: (id) => request(`/documents/${id}`, { method: "DELETE" }),
  retryDocument: (id) => request(`/documents/${id}/retry`, { method: "POST" }),
  collections: () => request("/collections"),
  createCollection: (name) => request("/collections", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name }) }),
  removeCollection: (name) => request(`/collections/${encodeURIComponent(name)}`, { method: "DELETE" }),
  conversations: () => request("/conversations"),
  messages: (id) => request(`/conversations/${id}/messages`),
  removeConversation: (id) => request(`/conversations/${id}`, { method: "DELETE" }),
  createConversation: (collectionName) => request("/conversations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ collection_name: collectionName }) }),
};

export async function streamChat({ query, collectionName, conversationId, signal, onEvent }) {
  const response = await fetch(`${API}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify({ query, collection_name: collectionName, conversation_id: conversationId }),
    signal,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || response.statusText);
  }
  if (!response.body) throw new Error("The server did not open a response stream");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";
    for (const part of parts) {
      const line = part.split("\n").find((entry) => entry.startsWith("data:"));
      if (!line) continue;
      const payload = line.slice(5).trim();
      if (payload === "[DONE]") return;
      let event;
      try {
        event = JSON.parse(payload);
      } catch {
        // Ignore malformed keepalive or partial events.
        continue;
      }
      onEvent(event);
    }
    if (done) break;
  }
}
