/**
 * File and folder management controls (Create Folder, Create File, Move, Delete).
 */

import { createFile, createFolder, deleteNode, moveNode } from "./api.js";
import { collectAllNodes } from "./tree.js";

export function populateOperationSelectors(treeRoot, selectedId) {
  const sourceSelect = document.getElementById("move-source-select");
  const targetSelect = document.getElementById("move-target-select");

  sourceSelect.innerHTML = "";
  targetSelect.innerHTML = "";

  if (!treeRoot) return;

  const nodes = collectAllNodes(treeRoot);
  const rootId = String(treeRoot.id);

  for (const node of nodes) {
    if (String(node.id) !== rootId) {
      const opt = document.createElement("option");
      opt.value = String(node.id);
      opt.textContent = `${node.type === "folder" ? "📁" : "📄"} ${node.name} (${node.id})`;
      if (String(node.id) === String(selectedId)) {
        opt.selected = true;
      }
      sourceSelect.appendChild(opt);
    }

    if (node.type === "folder") {
      const targetOpt = document.createElement("option");
      targetOpt.value = String(node.id);
      targetOpt.textContent = `📁 ${node.name} (${node.id})`;
      targetSelect.appendChild(targetOpt);
    }
  }

  if (sourceSelect.options.length === 0) {
    const emptyOpt = document.createElement("option");
    emptyOpt.value = "";
    emptyOpt.textContent = "No movable items";
    sourceSelect.appendChild(emptyOpt);
  }
}

export function bindOperations({ getActiveFolderId, onSuccess, onError }) {
  const folderForm = document.getElementById("create-folder-form");
  const fileForm = document.getElementById("create-file-form");
  const moveForm = document.getElementById("move-node-form");

  folderForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const input = document.getElementById("folder-name-input");
    const submitBtn = folderForm.querySelector("button[type='submit']");
    const parentId = getActiveFolderId();

    if (!parentId) {
      onError("Please select a valid folder first.");
      return;
    }

    const name = input.value.trim();
    if (!name) {
      onError("Folder name cannot be empty.");
      return;
    }

    submitBtn.disabled = true;
    try {
      const created = await createFolder(parentId, name);
      input.value = "";
      await onSuccess(`Folder '${created.name}' created.`, created.id);
    } catch (err) {
      onError(err.message || "Failed to create folder.");
    } finally {
      submitBtn.disabled = false;
    }
  });

  fileForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const nameInput = document.getElementById("file-name-input");
    const sizeInput = document.getElementById("file-size-input");
    const submitBtn = fileForm.querySelector("button[type='submit']");
    const parentId = getActiveFolderId();

    if (!parentId) {
      onError("Please select a valid folder first.");
      return;
    }

    const name = nameInput.value.trim();
    const size = Number(sizeInput.value);

    if (!name) {
      onError("File name cannot be empty.");
      return;
    }
    if (!Number.isInteger(size) || size < 0) {
      onError("File size must be a non-negative integer.");
      return;
    }

    submitBtn.disabled = true;
    try {
      const created = await createFile(parentId, name, size);
      nameInput.value = "";
      sizeInput.value = "";
      await onSuccess(`File '${created.name}' created.`, parentId);
    } catch (err) {
      onError(err.message || "Failed to create file.");
    } finally {
      submitBtn.disabled = false;
    }
  });

  moveForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const sourceSelect = document.getElementById("move-source-select");
    const targetSelect = document.getElementById("move-target-select");
    const submitBtn = moveForm.querySelector("button[type='submit']");

    const nodeId = sourceSelect.value;
    const targetId = targetSelect.value;

    if (!nodeId || !targetId) {
      onError("Select both an item to move and a destination folder.");
      return;
    }

    submitBtn.disabled = true;
    try {
      const moved = await moveNode(nodeId, targetId);
      await onSuccess(`'${moved.name}' moved successfully.`, targetId);
    } catch (err) {
      onError(err.message || "Failed to move item.");
    } finally {
      submitBtn.disabled = false;
    }
  });
}

export async function handleDeleteNode(nodeId, nodeName, fallbackFolderId, { onSuccess, onError }) {
  try {
    const result = await deleteNode(nodeId);
    await onSuccess(result.message || `'${nodeName}' deleted.`, fallbackFolderId);
  } catch (err) {
    onError(err.message || "Failed to delete item.");
  }
}
