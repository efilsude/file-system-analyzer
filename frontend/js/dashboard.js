/**
 * Main application coordinator and Disk Usage Dashboard renderer.
 */

import {
  fetchFolderSizes,
  fetchLargestFiles,
  fetchStatistics,
  fetchTree,
  formatBytes,
} from "./api.js";
import { bindOperations, handleDeleteNode, populateOperationSelectors } from "./operations.js";
import {
  expandAncestors,
  findNodeById,
  renderSelectedDetails,
  renderTreeSidebar,
  scrollTreeNodeIntoView,
} from "./tree.js";

const appState = {
  tree: null,
  selectedId: null,
  largestN: 5,
};

function showBanner(message, type = "info") {
  const banner = document.getElementById("status-banner");
  const text = document.getElementById("status-banner-text");
  banner.className = `status-banner ${type}`;
  text.textContent = message;
  banner.classList.remove("hidden");
}

function hideBanner() {
  const banner = document.getElementById("status-banner");
  banner.classList.add("hidden");
}

function setPanelState(elementId, message, isError = false) {
  const el = document.getElementById(elementId);
  if (!message) {
    el.textContent = "";
    el.className = "state-message hidden";
    return;
  }
  el.textContent = message;
  el.className = isError ? "state-message error" : "state-message";
}

function getActiveFolderId() {
  if (!appState.tree) return null;
  const selected = findNodeById(appState.tree, appState.selectedId);
  if (!selected) return appState.tree.id;
  if (selected.type === "folder") return selected.id;
  return selected.parent_id || appState.tree.id;
}

async function renderCurrentSelection() {
  const selectedNode =
    findNodeById(appState.tree, appState.selectedId) || appState.tree;
  if (selectedNode) {
    appState.selectedId = selectedNode.id;
  }

  renderTreeSidebar(appState.tree, appState.selectedId, handleNodeSelect);
  populateOperationSelectors(appState.tree, appState.selectedId);
  await renderSelectedDetails(
    appState.tree,
    selectedNode,
    handleNodeSelect,
    onDeleteItem
  );
}

async function handleNodeSelect(nodeId, toggleOnly) {
  if (!toggleOnly) {
    appState.selectedId = nodeId;
  }
  await renderCurrentSelection();
}

async function onDeleteItem(nodeId, nodeName) {
  const fallbackId = getActiveFolderId();
  await handleDeleteNode(nodeId, nodeName, fallbackId, {
    onSuccess: async (msg, nextSelectedId) => {
      showBanner(msg, "success");
      appState.selectedId = nextSelectedId;
      await refreshAll();
    },
    onError: (msg) => showBanner(msg, "error"),
  });
}

async function loadTree() {
  setPanelState("tree-status", "Loading directory tree...");
  try {
    const tree = await fetchTree();
    appState.tree = tree;
    if (!appState.selectedId || !findNodeById(tree, appState.selectedId)) {
      appState.selectedId = tree.id;
    }
    setPanelState("tree-status", null);
    await renderCurrentSelection();
  } catch (err) {
    appState.tree = null;
    renderTreeSidebar(null, null, handleNodeSelect);
    await renderSelectedDetails(null, null, handleNodeSelect, onDeleteItem);
    setPanelState("tree-status", err.message, true);
  }
}

async function loadStatistics() {
  const totalSizeEl = document.getElementById("stat-total-size");
  const totalBytesEl = document.getElementById("stat-total-bytes");
  const fileCountEl = document.getElementById("stat-file-count");
  const folderCountEl = document.getElementById("stat-folder-count");

  setPanelState("stats-status", "Loading statistics...");
  try {
    const stats = await fetchStatistics();
    totalSizeEl.textContent = formatBytes(stats.total_size);
    totalBytesEl.textContent = `${stats.total_size} bytes`;
    fileCountEl.textContent = String(stats.file_count);
    folderCountEl.textContent = String(stats.folder_count);
    setPanelState("stats-status", null);
  } catch (err) {
    totalSizeEl.textContent = "-";
    totalBytesEl.textContent = "-";
    fileCountEl.textContent = "-";
    folderCountEl.textContent = "-";
    setPanelState("stats-status", err.message, true);
  }
}

/**
 * Reveal a file from the "Largest Files" table inside the directory tree.
 *
 * The tree is re-fetched first and the node is then resolved by its ID, so a
 * file that has been moved since the table was rendered is revealed at its
 * current location instead of the path shown in the row. Nothing on the real
 * operating system is touched: only the virtual tree is navigated.
 */
async function revealFileInTree(fileId, fileName) {
  if (!fileId) {
    showBanner("This row has no node ID, so it cannot be located in the tree.", "error");
    return;
  }

  try {
    appState.tree = await fetchTree();
    setPanelState("tree-status", null);
  } catch (err) {
    showBanner(err.message, "error");
    return;
  }

  const node = findNodeById(appState.tree, fileId);
  if (!node) {
    showBanner(
      `'${fileName ?? fileId}' is no longer in the virtual disk. Refreshing the analysis.`,
      "error"
    );
    await Promise.all([loadStatistics(), loadLargestFiles(), loadFolderSizes()]);
    await renderCurrentSelection();
    return;
  }

  expandAncestors(appState.tree, fileId);
  appState.selectedId = node.id;
  await renderCurrentSelection();
  scrollTreeNodeIntoView(node.id);
  showBanner(`'${node.name}' selected in the directory tree.`, "success");
}

async function loadLargestFiles() {
  const tbody = document.getElementById("largest-files-body");
  tbody.innerHTML = "";
  setPanelState("largest-files-status", "Loading largest files...");

  try {
    const data = await fetchLargestFiles(appState.largestN);
    const files = Array.isArray(data.files) ? data.files : [];

    if (files.length === 0) {
      setPanelState("largest-files-status", "No files found in the virtual disk.");
      return;
    }

    setPanelState("largest-files-status", null);
    files.forEach((file, index) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${index + 1}</td>
        <td></td>
        <td class="monospace"></td>
        <td></td>
        <td class="action-cell"></td>
      `;
      tr.children[1].textContent = file.name ?? "-";
      tr.children[2].textContent = file.path ?? "-";
      tr.children[3].textContent = `${formatBytes(file.size ?? 0)} (${file.size ?? 0} B)`;

      const revealBtn = document.createElement("button");
      revealBtn.type = "button";
      revealBtn.className = "btn btn-secondary btn-small";
      revealBtn.textContent = "Ağaçta göster";
      revealBtn.title = "Reveal this file at its current location in the directory tree";
      revealBtn.disabled = !file.id;
      revealBtn.addEventListener("click", () => revealFileInTree(file.id, file.name));
      tr.children[4].appendChild(revealBtn);

      tbody.appendChild(tr);
    });
  } catch (err) {
    setPanelState("largest-files-status", err.message, true);
  }
}

async function loadFolderSizes() {
  const tbody = document.getElementById("folder-sizes-body");
  tbody.innerHTML = "";
  setPanelState("folder-sizes-status", "Loading folder sizes...");

  try {
    const data = await fetchFolderSizes();
    const folders = Array.isArray(data.folders) ? data.folders : [];

    if (folders.length === 0) {
      setPanelState("folder-sizes-status", "No folder analysis data available.");
      return;
    }

    setPanelState("folder-sizes-status", null);
    for (const folder of folders) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td></td>
        <td class="monospace"></td>
        <td></td>
      `;
      tr.children[0].textContent = folder.name ?? "-";
      tr.children[1].textContent = folder.path ?? "-";
      tr.children[2].textContent = `${formatBytes(folder.size ?? 0)} (${folder.size ?? 0} B)`;
      tbody.appendChild(tr);
    }
  } catch (err) {
    setPanelState("folder-sizes-status", err.message, true);
  }
}

async function refreshAll() {
  await Promise.all([
    loadTree(),
    loadStatistics(),
    loadLargestFiles(),
    loadFolderSizes(),
  ]);
}

function initApp() {
  document.getElementById("status-banner-close").addEventListener("click", hideBanner);
  document.getElementById("refresh-all-btn").addEventListener("click", async () => {
    hideBanner();
    await refreshAll();
  });

  document.getElementById("largest-n-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const nInput = document.getElementById("largest-n-input");
    const parsed = Number(nInput.value);
    if (!Number.isInteger(parsed) || parsed <= 0) {
      showBanner("N must be a positive integer.", "error");
      return;
    }
    appState.largestN = parsed;
    await loadLargestFiles();
  });

  bindOperations({
    getActiveFolderId,
    onSuccess: async (msg, nextSelectedId) => {
      showBanner(msg, "success");
      if (nextSelectedId) {
        appState.selectedId = nextSelectedId;
      }
      await refreshAll();
    },
    onError: (msg) => showBanner(msg, "error"),
  });

  refreshAll();
}

document.addEventListener("DOMContentLoaded", initApp);
