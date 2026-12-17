/**
 * Tree Explorer UI module: sidebar tree, folder contents, breadcrumb, and selected item info.
 */

import { fetchNodePath, fetchNodeSize, formatBytes } from "./api.js";

const expandedFolders = new Set();

export function findNodeById(node, targetId) {
  if (!node) return null;
  if (String(node.id) === String(targetId)) return node;
  if (Array.isArray(node.children)) {
    for (const child of node.children) {
      const match = findNodeById(child, targetId);
      if (match) return match;
    }
  }
  return null;
}

export function collectAllNodes(node, result = []) {
  if (!node) return result;
  result.push(node);
  if (Array.isArray(node.children)) {
    for (const child of node.children) {
      collectAllNodes(child, result);
    }
  }
  return result;
}

export function findAncestorChain(node, targetId, chain = []) {
  if (!node) return null;
  const nextChain = [...chain, node];
  if (String(node.id) === String(targetId)) {
    return nextChain;
  }
  if (Array.isArray(node.children)) {
    for (const child of node.children) {
      const found = findAncestorChain(child, targetId, nextChain);
      if (found) return found;
    }
  }
  return null;
}

/**
 * Expand every folder on the path from the root to the node with `targetId`.
 *
 * The node is located by ID in the freshly fetched tree, so a file that has
 * been moved is revealed at its current location rather than at a stale path.
 * Returns the ancestor chain, or null when the ID is no longer in the tree.
 */
export function expandAncestors(treeRoot, targetId) {
  const chain = findAncestorChain(treeRoot, targetId);
  if (!chain) return null;
  for (const ancestor of chain) {
    if (ancestor.type === "folder") {
      expandedFolders.add(String(ancestor.id));
    }
  }
  return chain;
}

/** Scroll the sidebar row of `nodeId` into view and flash it briefly. */
export function scrollTreeNodeIntoView(nodeId) {
  const container = document.getElementById("tree-container");
  if (!container) return false;

  const selector = `.tree-node-row[data-node-id="${CSS.escape(String(nodeId))}"]`;
  const row = container.querySelector(selector);
  if (!row) return false;

  row.scrollIntoView({ block: "center", inline: "nearest" });
  row.classList.add("tree-node-revealed");
  window.setTimeout(() => row.classList.remove("tree-node-revealed"), 1600);
  return true;
}

export function renderTreeSidebar(treeRoot, selectedId, onSelect) {
  const container = document.getElementById("tree-container");
  container.innerHTML = "";

  if (!treeRoot) {
    return;
  }

  // Ensure root is expanded initially.
  if (expandedFolders.size === 0) {
    expandedFolders.add(String(treeRoot.id));
  }

  const rootList = document.createElement("ul");
  rootList.className = "tree-list";
  rootList.appendChild(buildTreeItem(treeRoot, selectedId, onSelect));
  container.appendChild(rootList);
}

function buildTreeItem(node, selectedId, onSelect) {
  const li = document.createElement("li");
  const isFolder = node.type === "folder";
  const hasChildren = isFolder && Array.isArray(node.children) && node.children.length > 0;
  const isExpanded = expandedFolders.has(String(node.id));

  const row = document.createElement("div");
  row.className = "tree-node-row";
  row.dataset.nodeId = String(node.id);
  if (String(node.id) === String(selectedId)) {
    row.classList.add("selected");
  }

  if (hasChildren) {
    const toggleBtn = document.createElement("button");
    toggleBtn.type = "button";
    toggleBtn.className = "tree-toggle";
    toggleBtn.textContent = isExpanded ? "▾" : "▸";
    toggleBtn.setAttribute("aria-label", isExpanded ? "Collapse folder" : "Expand folder");
    toggleBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      const key = String(node.id);
      if (expandedFolders.has(key)) {
        expandedFolders.delete(key);
      } else {
        expandedFolders.add(key);
      }
      onSelect(selectedId, true);
    });
    row.appendChild(toggleBtn);
  } else {
    const spacer = document.createElement("span");
    spacer.className = "tree-toggle-spacer";
    row.appendChild(spacer);
  }

  const icon = document.createElement("span");
  icon.textContent = isFolder ? "📁" : "📄";
  row.appendChild(icon);

  const label = document.createElement("span");
  label.className = "tree-label";
  label.textContent = node.name;
  row.appendChild(label);

  const size = document.createElement("span");
  size.className = "tree-size";
  size.textContent = formatBytes(node.size);
  row.appendChild(size);

  row.addEventListener("click", () => {
    if (isFolder) {
      expandedFolders.add(String(node.id));
    }
    onSelect(node.id, false);
  });

  li.appendChild(row);

  if (hasChildren && isExpanded) {
    const childList = document.createElement("ul");
    childList.className = "tree-list";
    for (const child of node.children) {
      childList.appendChild(buildTreeItem(child, selectedId, onSelect));
    }
    li.appendChild(childList);
  }

  return li;
}

export async function renderSelectedDetails(treeRoot, selectedNode, onSelect, onDelete) {
  const breadcrumbNav = document.getElementById("breadcrumb-nav");
  const pathBadge = document.getElementById("backend-path-badge");
  const nameEl = document.getElementById("selected-name");
  const typeEl = document.getElementById("selected-type");
  const sizeEl = document.getElementById("selected-size");
  const idEl = document.getElementById("selected-id");
  const contentsHeading = document.getElementById("contents-heading");
  const contentsBody = document.getElementById("folder-contents-body");
  const contentsStatus = document.getElementById("contents-status");

  breadcrumbNav.innerHTML = "";
  contentsBody.innerHTML = "";
  contentsStatus.classList.add("hidden");

  if (!selectedNode) {
    pathBadge.textContent = "Path: -";
    nameEl.textContent = "-";
    typeEl.textContent = "-";
    sizeEl.textContent = "-";
    idEl.textContent = "-";
    contentsHeading.textContent = "Folder Contents";
    return;
  }

  // Breadcrumb navigation from tree hierarchy
  const chain = findAncestorChain(treeRoot, selectedNode.id) || [selectedNode];
  chain.forEach((ancestor, idx) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "breadcrumb-btn";
    btn.textContent = ancestor.name;
    btn.addEventListener("click", () => onSelect(ancestor.id, false));
    breadcrumbNav.appendChild(btn);

    if (idx < chain.length - 1) {
      const sep = document.createElement("span");
      sep.textContent = "/";
      breadcrumbNav.appendChild(sep);
    }
  });

  nameEl.textContent = selectedNode.name;
  typeEl.textContent = selectedNode.type;
  sizeEl.textContent = `${formatBytes(selectedNode.size)} (${selectedNode.size} B)`;
  idEl.textContent = String(selectedNode.id);

  // Fetch authoritative size & path from backend
  pathBadge.textContent = "Path: loading...";
  try {
    const [pathRes, sizeRes] = await Promise.all([
      fetchNodePath(selectedNode.id),
      fetchNodeSize(selectedNode.id),
    ]);
    pathBadge.textContent = `Path: ${pathRes.path}`;
    sizeEl.textContent = `${formatBytes(sizeRes.size)} (${sizeRes.size} B)`;
  } catch (err) {
    pathBadge.textContent = `Path: ${err.message}`;
  }

  // Folder contents table
  if (selectedNode.type !== "folder") {
    contentsHeading.textContent = `File Selected: ${selectedNode.name}`;
    contentsStatus.textContent =
      "Files cannot contain child items. Select a folder to inspect its contents.";
    contentsStatus.classList.remove("hidden", "error");
    return;
  }

  contentsHeading.textContent = `Contents of ${selectedNode.name}`;
  const children = Array.isArray(selectedNode.children) ? selectedNode.children : [];

  if (children.length === 0) {
    contentsStatus.textContent = "This folder is empty.";
    contentsStatus.classList.remove("hidden", "error");
    return;
  }

  for (const child of children) {
    const tr = document.createElement("tr");

    const nameTd = document.createElement("td");
    const openBtn = document.createElement("button");
    openBtn.type = "button";
    openBtn.className = "btn btn-secondary btn-small";
    openBtn.textContent = `${child.type === "folder" ? "📁" : "📄"} ${child.name}`;
    openBtn.addEventListener("click", () => onSelect(child.id, false));
    nameTd.appendChild(openBtn);
    tr.appendChild(nameTd);

    const typeTd = document.createElement("td");
    typeTd.textContent = child.type;
    tr.appendChild(typeTd);

    const sizeTd = document.createElement("td");
    sizeTd.textContent = `${formatBytes(child.size)} (${child.size} B)`;
    tr.appendChild(sizeTd);

    const actionTd = document.createElement("td");
    actionTd.className = "action-cell";

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-danger btn-small";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", () => onDelete(child.id, child.name));
    actionTd.appendChild(delBtn);

    tr.appendChild(actionTd);
    contentsBody.appendChild(tr);
  }
}
