/**
 * Fetch API client for File System Explorer & Disk Usage Analyzer.
 * Communicates strictly with FastAPI endpoints defined in AGENTS.md Section 7.
 */

export class ApiError extends Error {
  constructor(message, status, errorCode = "api_error") {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.errorCode = errorCode;
  }
}

async function request(url, options = {}) {
  const config = {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  };

  let response;
  try {
    response = await fetch(url, config);
  } catch (networkErr) {
    throw new ApiError(
      "Could not reach the backend server. Check that FastAPI is running.",
      0,
      "network_error"
    );
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const detail =
      (data && (data.detail || data.message)) ||
      `Request failed with HTTP ${response.status}.`;
    const errorCode = (data && data.error_code) || "http_error";
    throw new ApiError(detail, response.status, errorCode);
  }

  return data;
}

export function fetchTree() {
  return request("/api/tree");
}

export function createFolder(parentId, name) {
  return request("/api/folders", {
    method: "POST",
    body: JSON.stringify({ parent_id: parentId, name }),
  });
}

export function createFile(parentId, name, size) {
  return request("/api/files", {
    method: "POST",
    body: JSON.stringify({ parent_id: parentId, name, size }),
  });
}

export function deleteNode(nodeId) {
  return request(`/api/nodes/${encodeURIComponent(nodeId)}`, {
    method: "DELETE",
  });
}

export function moveNode(nodeId, targetId) {
  return request(`/api/nodes/${encodeURIComponent(nodeId)}/move`, {
    method: "PUT",
    body: JSON.stringify({ target_id: targetId }),
  });
}

export function fetchNodeSize(nodeId) {
  return request(`/api/nodes/${encodeURIComponent(nodeId)}/size`);
}

export function fetchNodePath(nodeId) {
  return request(`/api/nodes/${encodeURIComponent(nodeId)}/path`);
}

export function fetchLargestFiles(n = 5) {
  const params = new URLSearchParams({ n: String(n) });
  return request(`/api/analysis/largest-files?${params.toString()}`);
}

export function fetchStatistics() {
  return request("/api/analysis/statistics");
}

export function fetchFolderSizes() {
  return request("/api/analysis/folders");
}

export function formatBytes(bytes) {
  const num = Number(bytes);
  if (!Number.isFinite(num) || num < 0) return "0 B";
  if (num < 1024) return `${num} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = num / 1024;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(2)} ${units[unitIndex]}`;
}
