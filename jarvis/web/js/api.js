const HEADERS = { "X-Jarvis": "1" };

export class ApiError extends Error {
  constructor(message, status, code) {
    super(message);
    this.status = status;
    this.code = code || "";
  }
}

async function request(method, path, body, raw = false) {
  const options = { method, headers: { ...HEADERS }, credentials: "same-origin" };
  if (body instanceof Blob) {
    options.body = body;
    options.headers["Content-Type"] = body.type || "application/octet-stream";
  } else if (body !== undefined) {
    options.body = JSON.stringify(body);
    options.headers["Content-Type"] = "application/json";
  }
  const response = await fetch(path, options);
  if (!response.ok) {
    let payload = {};
    try { payload = await response.json(); } catch (error) {}
    throw new ApiError(payload.error || `HTTP ${response.status}`, response.status, payload.code);
  }
  if (raw) return response.blob();
  const kind = response.headers.get("content-type") || "";
  return kind.includes("json") ? response.json() : response.text();
}

export const api = {
  get: (path) => request("GET", path),
  post: (path, body = {}) => request("POST", path, body),
  blob: (path, body) => request("POST", path, body, true),
  upload: (path, blob) => request("POST", path, blob),
};

export function subscribe(kind, onEvent, onStatus) {
  let source = null;
  let retry = 800;
  let closed = false;
  const open = () => {
    source = new EventSource(`/api/events?kind=${kind}`);
    source.onopen = () => {
      retry = 800;
      onStatus(true);
    };
    source.onmessage = (message) => {
      try {
        onEvent(JSON.parse(message.data));
      } catch (error) {
        console.error(error);
      }
    };
    source.onerror = () => {
      onStatus(false);
      source.close();
      if (!closed) setTimeout(open, retry);
      retry = Math.min(retry * 1.7, 8000);
    };
  };
  open();
  return () => {
    closed = true;
    source && source.close();
  };
}
