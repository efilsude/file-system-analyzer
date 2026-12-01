# AGENTS.md
# FILE SYSTEM EXPLORER & DISK USAGE ANALYZER

> This document is the single source of truth for the project.
> Every AI coding agent and every team member MUST follow these instructions before writing, modifying, or reviewing code.

---

# 1. PROJECT OVERVIEW

## 1.1 Project Name

**File System Explorer & Disk Usage Analyzer**

Türkçe: Dosya Sistemi Gezgini ve Disk Kullanımı Analizcisi

## 1.2 Project Description

This project is a web-based virtual file system management and disk usage analysis application developed for a Data Structures course.

The application simulates a computer's file system using a General Tree data structure.

Users can create folders and files, delete and move existing items, explore the hierarchical file structure, calculate folder sizes recursively, and identify the largest files using a custom Min-Heap implementation.

The primary purpose is not just to build a file manager interface. The primary purpose is to demonstrate the practical implementation and integration of fundamental data structures and algorithms.

## 1.3 Educational Objectives

The project MUST demonstrate the following concepts:

- General Tree
- Tree Nodes and Parent-Child Relationships
- Recursion
- Depth-First Search (DFS)
- Tree Traversal
- Min-Heap
- Algorithmic Time Complexity Analysis

**Important:** These data structures and algorithms must be implemented explicitly by the development team. They must not be replaced with ready-made alternatives.

---

# 2. TECHNOLOGY STACK

Use the following technologies unless the team explicitly agrees to change them.

### Backend
- Python 3.12+
- FastAPI
- Pydantic
- Uvicorn

### Frontend
- HTML5
- CSS3
- Vanilla JavaScript (ES6+)
- Fetch API

### Testing
- Pytest
- Python unittest-compatible test structure

### Development Tools
- Git
- GitHub
- Virtual Environment (venv)

### Data Storage
- In-memory Python objects.
- No database is required.
- No actual disk manipulation is allowed.

### Architecture

The application follows a modular three-layer architecture:

1. Frontend Layer: User interface and interactions.
2. API Layer: HTTP communication and request validation.
3. Core Layer: File system, data structures and algorithms.

---

# 3. CORE ARCHITECTURE

## 3.1 General Tree

The entire virtual file system MUST be represented using a General Tree.

Every file and folder is represented by a Node object.

Each Node must contain:

- id: Unique identifier.
- name: File or folder name.
- type: "file" or "folder".
- size: File size in bytes.
- parent: Reference to the parent Node.
- children: List of child Nodes.

### Node Rules

1. Files cannot have children.
2. Folders can contain multiple files and folders.
3. Every non-root node must have exactly one parent.
4. The root node represents the virtual disk (C:).
5. Every node must have a unique ID.
6. Duplicate names are not allowed within the same folder.
7. File sizes must be non-negative integers.
8. Folder sizes must be calculated dynamically, not stored as independent values.

## 3.2 Virtual File System

The FileSystem class is responsible for managing the entire tree.

Required operations:

- add_folder(parent_id, name)
- add_file(parent_id, name, size)
- delete_node(node_id)
- move_node(node_id, target_id)
- find_node(node_id)
- get_root()

The FileSystem class must be the central authority for modifying the tree.

Other modules must not directly modify the tree's children or parent references without going through the appropriate FileSystem operation.

## 3.3 Recursive Size Calculation

The total size of a folder must be calculated recursively.

Logic:

1. If the current node is a file, return its size.
2. If it is a folder, recursively calculate the sizes of all children.
3. Sum the results.
4. Return the total.

Required function:

calculate_size(node)

Expected complexity:

O(V)

Where V represents the number of nodes in the relevant subtree.

Folder sizes must always reflect the current state of the tree.

## 3.4 Tree Traversal

The project must implement Depth-First Search (DFS).

Required operations:

- Traverse the tree.
- Find nodes by name.
- Collect all files.
- Generate a hierarchical representation of the tree.

Recursive traversal is preferred where appropriate.

## 3.5 Custom Min-Heap

The project MUST implement its own Min-Heap class.

Using Python's heapq module as the actual implementation is NOT allowed.

Required methods:

- __init__(capacity)
- insert(item)
- extract_min()
- peek()
- heapify_up(index)
- heapify_down(index)
- __len__()

The heap must store a maximum of K elements, where K is the requested number of largest files.

### Largest N Files Algorithm

The algorithm must:

1. Traverse the General Tree using DFS.
2. Identify file nodes.
3. Insert each file into the custom Min-Heap.
4. If the heap exceeds its capacity, extract the minimum element.
5. Continue until all nodes have been visited.
6. Return the remaining files in descending size order.

Expected time complexity:

O(V log K)

Where:
- V = Total number of nodes.
- K = Requested number of largest files.

Special cases:
- K must be greater than zero.
- If fewer than K files exist, return all available files.
- Empty file systems must be handled safely.
- Files with equal sizes must be handled correctly.

---

# 4. PROJECT FUNCTIONAL REQUIREMENTS

The application must support the following features.

## 4.1 File Management

- Create folders.
- Create files.
- Delete files.
- Delete folders and their entire subtrees.
- Move files between folders.
- Move folders between folders.

## 4.2 Tree Explorer

- Display the complete hierarchical structure.
- Expand and collapse folders.
- Display file and folder icons.
- Display file sizes.
- Show the selected item's information.
- Navigate through folder paths.

## 4.3 Disk Analysis

- Calculate total disk usage.
- Calculate folder sizes recursively.
- Display the number of files.
- Display the number of folders.
- List the largest N files.
- Display each file's full path.
- Display folder sizes.

## 4.4 Path Management

Every file and folder must have a dynamically calculated full path.

Example:

C:/Documents/Projects/project.py

Paths must reflect the current tree structure.

Moving a folder must automatically change the paths of all descendants.

## 4.5 User Interface

The interface should provide:

- Sidebar: Folder tree.
- Main area: Selected folder contents.
- Dashboard: Disk usage statistics.
- Largest files section.
- File/folder management controls.
- Breadcrumb navigation.

---

# 5. BUSINESS RULES AND VALIDATION

The following rules are mandatory.

1. The root directory cannot be deleted.
2. The root directory cannot be moved.
3. Files cannot contain other files or folders.
4. Files cannot be used as destination folders.
5. A folder cannot be moved into itself.
6. A folder cannot be moved into any of its descendants.
7. Duplicate names within the same folder must be rejected.
8. Negative file sizes must be rejected.
9. Invalid node IDs must return appropriate errors.
10. Deleting a folder must remove all descendants.
11. Moving a node must update both parent and child relationships.
12. All calculated sizes must reflect the latest tree state.
13. Empty folders must have a total size of zero.
14. Invalid requests must not partially modify the tree.

Use meaningful exceptions and error messages.

---

# 6. DIRECTORY STRUCTURE

Follow this project structure:

file-system-analyzer/

├── AGENTS.md
├── README.md
├── requirements.txt
├── .gitignore
│
├── backend/
│   ├── main.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── schemas.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── node.py
│   │   ├── file_system.py
│   │   └── tree_operations.py
│   │
│   ├── operations/
│   │   ├── __init__.py
│   │   └── file_operations.py
│   │
│   ├── algorithms/
│   │   ├── __init__.py
│   │   ├── min_heap.py
│   │   ├── disk_analyzer.py
│   │   └── path_utils.py
│   │
│   └── services/
│       └── file_service.py
│
├── frontend/
│   ├── index.html
│   │
│   ├── css/
│   │   └── style.css
│   │
│   ├── js/
│   │   ├── api.js
│   │   ├── tree.js
│   │   ├── operations.js
│   │   └── dashboard.js
│   │
│   └── assets/
│
├── tests/
│   ├── test_node.py
│   ├── test_tree.py
│   ├── test_operations.py
│   ├── test_min_heap.py
│   └── test_disk_analyzer.py
│
└── docs/
    ├── architecture.md
    ├── algorithms.md
    └── api_contract.md

Do not introduce unnecessary folders or architectural layers.

---

# 7. API CONTRACT

The backend must expose the following REST endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | /api/tree | Retrieve the complete tree |
| POST | /api/folders | Create a folder |
| POST | /api/files | Create a file |
| DELETE | /api/nodes/{id} | Delete a node |
| PUT | /api/nodes/{id}/move | Move a node |
| GET | /api/nodes/{id}/size | Calculate node size |
| GET | /api/nodes/{id}/path | Get full path |
| GET | /api/analysis/largest-files?n=5 | Get largest N files |
| GET | /api/analysis/statistics | Get disk statistics |
| GET | /api/analysis/folders | Get folder size information |

### API Rules

- Use JSON for request and response bodies.
- Validate inputs using Pydantic schemas.
- Return meaningful HTTP status codes.
- Use consistent response structures.
- Do not expose internal Python objects directly.
- Convert Node objects into JSON-serializable dictionaries.
- Keep API routes thin. Business logic belongs in service and core modules.

---

# 8. CODING STANDARDS

Every AI coding agent MUST follow these rules.

## 8.1 General Rules

1. Write clean, readable and modular Python code.
2. Follow PEP 8.
3. Use meaningful variable and function names.
4. Prefer type hints.
5. Add docstrings to important classes and methods.
6. Avoid unnecessary abstractions.
7. Avoid duplicated code.
8. Keep functions focused on a single responsibility.
9. Handle exceptions explicitly.
10. Never silently ignore errors.

## 8.2 Data Structure Rules

1. Implement General Tree manually.
2. Implement Min-Heap manually.
3. Do not use ready-made tree libraries.
4. Do not use heapq for the largest-N algorithm.
5. Do not use sorting as a replacement for the Min-Heap algorithm.
6. Python lists may be used internally to store tree children and heap elements.
7. Built-in sorting may only be used to format the final heap results.
8. All important algorithms must be understandable and explainable by the students.

## 8.3 Frontend Rules

1. Use Vanilla JavaScript.
2. Do not introduce React, Vue, Angular or other frontend frameworks without team approval.
3. Keep HTML, CSS and JavaScript separate.
4. Communicate with the backend through Fetch API.
5. Do not duplicate business logic in JavaScript.
6. The backend is the single source of truth.
7. Handle loading, empty and error states.
8. Avoid unnecessary dependencies.

## 8.4 Architecture Rules

1. Do not mix API, business logic and data structures.
2. Keep the General Tree independent of FastAPI.
3. Keep Min-Heap independent of the UI.
4. Keep file system operations inside the appropriate core/service modules.
5. Do not create multiple competing versions of the same data structure.
6. Do not introduce a database unless explicitly approved.
7. Do not access or modify the real operating system's files.

---

# 9. AI CODING AGENT RULES

This section is especially important.

Every AI agent working on this project must follow these instructions.

## RULE 1 — READ BEFORE CODING

Before modifying anything:

- Read this AGENTS.md file.
- Inspect the existing project structure.
- Read relevant source files.
- Understand existing function signatures.
- Identify dependencies and relationships.

Never assume the project is empty.

## RULE 2 — RESPECT MODULE OWNERSHIP

The project is developed by three team members.

Each member has an assigned module.

AI agents must primarily work within the files assigned to their user.

Do not modify another member's module without explicit permission.

If a change in another module is necessary:

1. Explain why the change is needed.
2. Identify the affected files.
3. Describe the expected impact.
4. Ask for approval before modifying them.

## RULE 3 — DO NOT REWRITE EXISTING CODE UNNECESSARILY

Never rewrite an entire file just to implement a small feature.

Prefer minimal, targeted changes.

Preserve existing functionality.

Do not remove working features unless explicitly requested.

## RULE 4 — DO NOT INVENT ARCHITECTURE

Do not introduce:

- Unnecessary design patterns.
- Unrequested frameworks.
- Additional databases.
- Unnecessary services.
- Duplicate classes.
- Alternative data structures.
- Unapproved dependencies.

Follow the architecture defined in this document.

## RULE 5 — REAL IMPLEMENTATIONS ONLY

Do not create fake implementations.

Do not use placeholder functions that return hardcoded results.

Do not simulate a successful operation without actually updating the General Tree.

Do not generate fake disk statistics.

All displayed analysis results must come from the actual virtual file system.

## RULE 6 — TEST EVERYTHING

After implementing a feature:

- Run relevant tests.
- Test normal cases.
- Test edge cases.
- Check for regressions.
- Verify compatibility with existing modules.

Never claim a feature is complete without verifying it.

## RULE 7 — KEEP THE PROJECT SIMPLE

This is an undergraduate Data Structures project.

Code should be technically correct, understandable and explainable.

Avoid overly complicated enterprise-level architecture.

Do not sacrifice educational clarity for unnecessary sophistication.

## RULE 8 — EXPLAIN YOUR CHANGES

After every development task, provide:

1. What was implemented?
2. Which files were created?
3. Which files were modified?
4. What algorithms or data structures were used?
5. Which tests were executed?
6. Did all tests pass?
7. Are there any remaining issues?

## RULE 9 — PROTECT SHARED FILES

Never modify:

- AGENTS.md
- Core API contracts
- Shared architecture documents
- Other members' modules

without team approval.

## RULE 10 — NO UNAUTHORIZED FEATURE EXPANSION

Do not add features simply because they seem useful.

First complete the mandatory project requirements.

Optional features must be discussed and approved by the team.

---

# 10. TEAM WORKFLOW

The project is developed remotely by three students.

Each member works on an independent Git branch.

### Member 1 — Core Developer

Responsible for:

- backend/core/node.py
- backend/core/file_system.py
- backend/core/tree_operations.py
- tests/test_node.py
- tests/test_tree.py

Primary focus:

General Tree, Node management, recursive size calculation, DFS and tree operations.

### Member 2 — Backend & Frontend Developer

Responsible for:

- backend/main.py
- backend/api/
- backend/services/
- frontend/

Primary focus:

FastAPI integration, REST endpoints, user interface and application integration.

### Member 3 — Algorithm Developer

Responsible for:

- backend/algorithms/min_heap.py
- backend/algorithms/disk_analyzer.py
- backend/algorithms/path_utils.py
- tests/test_min_heap.py
- tests/test_disk_analyzer.py

Primary focus:

Custom Min-Heap, largest-N algorithm, path generation and disk analysis.

### Git Workflow

Branch names:

- feature/core-tree
- feature/backend-ui
- feature/heap-analysis

Rules:

1. Never commit directly to main.
2. Create descriptive commits.
3. Push changes to the assigned branch.
4. Open Pull Requests.
5. Review changes before merging.
6. Run tests before merging.
7. Keep main stable.

---

# 11. TESTING REQUIREMENTS

The following scenarios must be tested.

### General Tree

- Create an empty root.
- Add multiple folders.
- Add files to different folders.
- Create nested folders.
- Verify parent-child relationships.
- Find nodes by ID.

### File Operations

- Delete a file.
- Delete a non-empty folder.
- Move a file.
- Move a folder.
- Reject moving a folder into itself.
- Reject moving a folder into its descendants.
- Reject duplicate names.
- Reject invalid parent IDs.

### Recursion

- Calculate the size of an empty folder.
- Calculate the size of a folder containing files.
- Calculate the size of deeply nested folders.
- Verify size updates after adding files.
- Verify size updates after deleting files.
- Verify size updates after moving files.

### Min-Heap

- Insert elements.
- Extract the minimum.
- Check heap ordering.
- Test capacity restrictions.
- Insert elements with equal sizes.
- Handle an empty heap.
- Handle a heap containing one element.

### Disk Analysis

- Find the largest 1 file.
- Find the largest 5 files.
- Request more files than actually exist.
- Test an empty file system.
- Verify file paths.
- Verify folder sizes.
- Compare results with an independent test oracle.

---

# 12. PERFORMANCE AND COMPLEXITY

The following complexity targets must be documented.

| Operation | Expected Complexity |
|---|---|
| Recursive folder size | O(V) |
| DFS traversal | O(V) |
| Largest N files | O(V log K) |
| Min-Heap insertion | O(log K) |
| Min-Heap extract_min | O(log K) |
| Min-Heap peek | O(1) |
| Path calculation | O(H) |

Where:

- V = Number of visited nodes.
- K = Heap capacity / requested number of largest files.
- H = Tree height.

Some operations, such as node lookup using DFS, may take O(V). Do not claim constant-time lookup unless an additional index is actually implemented and maintained.

---

# 13. DEVELOPMENT PRIORITIES

Development must follow this order.

### Phase 1 — Foundation
- Establish project structure.
- Create Node class.
- Create General Tree.
- Establish shared contracts.

### Phase 2 — Core Features
- Implement file and folder operations.
- Implement recursive size calculation.
- Implement DFS.
- Implement path generation.
- Implement custom Min-Heap.

### Phase 3 — Analysis
- Implement largest-N algorithm.
- Implement disk statistics.
- Implement folder size analysis.

### Phase 4 — API & Interface
- Implement FastAPI endpoints.
- Connect frontend and backend.
- Build tree explorer.
- Build disk analysis dashboard.

### Phase 5 — Integration
- Integrate all modules.
- Run unit and integration tests.
- Fix bugs.
- Verify data consistency.

### Phase 6 — Delivery
- Complete documentation.
- Prepare screenshots.
- Prepare presentation.
- Demonstrate the data structures and algorithms.

Do not start optional enhancements before mandatory features work correctly.

---

# 14. DEFINITION OF DONE

A feature is considered complete only if:

- Its implementation follows the architecture.
- It performs the actual requested operation.
- It handles invalid inputs.
- It has appropriate tests.
- Existing functionality still works.
- It does not break another member's module.
- It is committed to the correct branch.
- Its implementation can be explained by the responsible student.

A visually complete feature is NOT necessarily a technically complete feature.

---

# 15. FINAL PROJECT PRINCIPLES

Every team member and every AI coding agent must prioritize the following principles:

1. Correct data structures over visual complexity.
2. Real algorithms over hardcoded results.
3. Modular code over monolithic implementations.
4. Simplicity over unnecessary abstraction.
5. Consistency over individual coding preferences.
6. Tested functionality over unverified claims.
7. Team compatibility over isolated implementations.
8. Educational understanding over blind AI-generated code.

**The final application must clearly demonstrate how a General Tree, Recursion, DFS and a Custom Min-Heap work together to manage and analyze a virtual file system.**

This is the central purpose of the project. Every technical decision must support this goal.