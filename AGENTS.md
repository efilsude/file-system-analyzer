# AGENTS.md — File System Explorer & Disk Usage Analyzer

> Single source of truth. Every team member and AI agent must read this before writing or reviewing code.

---

# 1. PROJECT OVERVIEW

**Türkçe ad:** Dosya Sistemi Gezgini ve Disk Kullanımı Analizcisi

Web tabanlı **sanal** dosya sistemi yöneticisi. Dosya sistemi **General Tree** olarak modellenir. Klasör/dosya ekleme–silme–taşıma, özyinelemeli boyut hesabı, ağaç görünümü ve en büyük N dosyanın path ile listelenmesi yapılır.

**Amaç:** Genel ağaç, özyineleme, DFS dolaşma ve özel Min-Heap’in birlikte çalıştığını göstermek. Cilalı bir dosya yöneticisi yapmak değil.

**Yasak:** Hazır ağaç kütüphanesi, `heapq`, heap yerine sorting, gerçek OS dosya sistemine erişim.

**Kapsam dışı** (ekip onayı olmadan eklenmez): rename, copy, undo/redo, kalıcılık, veritabanı, authentication.

---

# 2. TECH STACK

| Alan | Teknoloji |
|------|-----------|
| Backend | Python 3.12+, FastAPI, Pydantic, Uvicorn |
| Frontend | HTML5, CSS3, Vanilla JS (ES6+), Fetch API |
| Test | Pytest + httpx |
| Depolama | Sadece bellek içi Python nesneleri |

`requirements.txt`: `fastapi`, `uvicorn`, `pydantic`, `pytest`, `httpx`

```bash
python -m venv venv && pip install -r requirements.txt
uvicorn backend.main:app --reload          # http://localhost:8000
python -m pytest
```

- Tek Uvicorn worker. Restart’ta state sıfırlanır.
- FastAPI `frontend/` klasörünü static olarak sunar (CORS gerekmez).
- Kod, yorum, commit mesajları İngilizce. UI metinleri varsayılan Türkçe (ekip karar verir).

---

# 3. ARCHITECTURE

Bağımlılık yönü tek yönlü:

```
frontend → api (routes, schemas) → services → core + algorithms
```

- `core` hiçbir şeye bağımlı değil.
- `algorithms` sadece `core`’a (Node + traversal) bağımlı.
- Route’lar ince: Pydantic doğrula → service çağır → exception’ı HTTP’ye map et.

```
file-system-analyzer/
├── AGENTS.md  README.md  requirements.txt  .gitignore
├── backend/
│   ├── __init__.py
│   ├── main.py                 # app = create_app(...), static mount
│   ├── api/        routes.py, schemas.py
│   ├── services/   file_service.py   # FileSystem instance + Node→dict
│   ├── core/
│   │   ├── exceptions.py
│   │   ├── node.py
│   │   ├── file_system.py      # tek mutasyon noktası
│   │   └── tree_operations.py  # DFS, size, tree view
│   └── algorithms/
│       ├── min_heap.py
│       ├── disk_analyzer.py
│       └── path_utils.py
├── frontend/   index.html, css/style.css, js/{api,tree,operations,dashboard}.js
├── tests/      conftest.py, test_node.py, test_tree.py, test_min_heap.py, test_disk_analyzer.py, test_api.py
└── docs/       architecture.md, algorithms.md, api_contract.md
```

`backend/` ve alt klasörlerinde `__init__.py` olmalı. Bu yapıya yeni katman/klasör eklenmez.

---

# 4. DOMAIN MODEL

## 4.1 Node

| Alan | Açıklama |
|------|----------|
| `id` | Unique int. Root = `0`. Diğerleri `FileSystem` sayacından (asla reuse yok). |
| `name` | Root = `"C:"` |
| `type` | `"file"` veya `"folder"` |
| `size` | Dosya: `≥ 0` int. Klasör: her zaman `None` (boyut saklanmaz). |
| `parent` | Parent `Node` (`None` root için) |
| `children` | Child listesi (dosyada her zaman boş kalmalı) |

**Path saklanmaz.** Parent zincirinden hesaplanır → taşıma sonrası tüm alt path’ler otomatik güncellenir.  
Format: `C:/Documents/Projects/project.py`

## 4.2 FileSystem

Tek mutasyon noktası. Root’u sahiplenir.

```python
add_folder(parent_id: int, name: str) -> Node
add_file(parent_id: int, name: str, size: int) -> Node
delete_node(node_id: int) -> int          # silinen node sayısı (subtree dahil)
move_node(node_id: int, target_id: int) -> Node
find_node(node_id: int) -> Node           # NodeNotFoundError
get_root() -> Node
```

İçinde `id → Node` lookup index’i tutulur (API O(1) için). Add/delete’te (subtree dahil) güncellenir; move index’i değiştirmez. Bu index alternatif ağaç değildir, sadece yardımcı yapıdır.

## 4.3 Zorunlu kurallar

1. Root silinemez / taşınamaz.
2. Parent / target kontrolü:
   - 2a. ID bulunamazsa → `NodeNotFoundError` (404)
   - 2b. Bulunur ama klasör değilse → `InvalidOperationError` (400)
3. Bir klasör kendisine veya kendi alt ağacına taşınamaz (target’tan root’a yürüyerek kontrol, O(H)).
4. Aynı klasör içinde isim unique (case-sensitive). Aynı klasöre taşıma da reddedilir.
5. İsimler önce `strip()` ile normalize edilir; saklanan değer strip edilmiş halidir. Strip sonrası boş olamaz; `/` veya `\` içeremez; `.` veya `..` olamaz. Duplicate kontrolü normalize edilmiş isim üzerinden yapılır.
6. Dosya boyutu `int ≥ 0` (float, bool, negatif reddedilir).
7. Klasör silinince tüm subtree silinir. Taşımada ID ve subtree korunur.
8. Boş klasör boyutu = 0.
9. **Atomicity:** Önce tüm validasyon, sonra mutasyon. Reddedilen istek ağacı değiştirmez.

## 4.4 Exceptions

| Exception | Kullanım | HTTP |
|-----------|----------|------|
| `FileSystemError` | Base | — |
| `NodeNotFoundError` | Bilinmeyen id/path (kural 2a) | 404 |
| `DuplicateNameError` | Kural 4 | 409 |
| `InvalidOperationError` | Kurallar 1, 2b, 3, 5, 6 + geçersiz N/capacity + heap dolu/boş | 400 |

- API katmanında Pydantic ile yakalanan hatalar (ör. `n < 1`) → **422**.
- Core / algorithms’e doğrudan verilen geçersiz N → `InvalidOperationError` (**400**).
- Core kendi validasyonunu yapar; API’ye güvenmez.

---

# 5. ALGORITHMS

## 5.1 Traversals (`tree_operations.py`) — imzalar

Recursive DFS. Hepsi Member 1’in; Member 3 bunları kullanır.

```python
dfs_preorder(node: Node) -> list[Node]          # node → children
dfs_postorder(node: Node) -> list[Node]         # children → node
find_by_name(node: Node, name: str) -> Node | None
collect_files(node: Node) -> list[Node]         # sadece type=="file"
calculate_size(node: Node) -> int               # byte; klasör için özyinelemeli toplam
build_tree_view(node: Node) -> dict             # {id, name, type, size, children}
```

- **Preorder:** tree view, dosya toplama, isimle arama.
- **Postorder:** boyut hesabı.

## 5.2 Recursive size

```text
calculate_size(node):
  file   → node.size          # byte (int ≥ 0)
  folder → sum(calculate_size(child) for child in children)
```

- Boyutlar her zaman **byte** cinsinden tutulur ve döndürülür (KB/MB sadece frontend’de).
- On-demand, asla cache’lenmez. `move_node` ID’leri ve subtree’yi korur; size cache’siz olduğu için ekstra “yeniden hesaplama” adımı gerekmez.
- Birden fazla klasör boyutu gerektiğinde (tree view, `/analysis/folders`) **tek postorder geçiş** kullanılır. Her klasör için ayrı `calculate_size` yasak (O(V·H)).
- Recursion zorunlu. Test derinliği ≤ 500.

## 5.3 Custom Min-Heap (`min_heap.py`)

```python
class MinHeap:
    def __init__(self, capacity: int) -> None
    def insert(self, item: Node) -> None        # item = file Node
    def extract_min(self) -> Node
    def peek(self) -> Node
    def heapify_up(self, index: int) -> None
    def heapify_down(self, index: int) -> None
    def __len__(self) -> int
```

- Heap’e **sadece file Node** konur (folder değil).
- Karşılaştırma anahtarı: `(size, -id)`  
  → küçük size önce çıkar; eşit size’da daha yeni dosya (büyük id) önce çıkar.
- `capacity < 1` → `InvalidOperationError`.
- Dolu heap’te `insert` / boş heap’te `extract_min`·`peek` → `InvalidOperationError`.
- Kapasite yönetimini `largest_files` yapar.

## 5.4 Largest N files (`disk_analyzer.py`)

```python
largest_files(root: Node, n: int) -> list[tuple[Node, str]]
# her eleman: (file_node, path); sıralı: size azalan, sonra id artan
```

1. DFS ile sadece dosyaları gez.
2. Heap’te < n eleman varsa → insert.
3. Aksi halde dosyanın anahtarı `peek()`’ten büyükse → extract_min + insert; değilse atla.
4. Heap’i boşalt (veya sadece final ≤ N elemanı sırala).
5. Path’leri sadece final sonuçlar için hesapla (O(N·H)).

Kenar durumlar: core’a `n < 1` → `InvalidOperationError`; dosya < n → hepsini döndür; dosya yok → `[]`.

## 5.5 Diğer analiz

```python
statistics(root: Node) -> dict
# {total_size: int, file_count: int, folder_count: int}
# total_size = calculate_size(root); folder_count root’u SAYMAZ

folder_sizes(root: Node) -> list[dict]
# [{id, name, path, size}, ...]  tek postorder
# root DAHİL (id=0, path="C:")
```

## 5.6 Paths (`path_utils.py`)

```python
get_path(node: Node) -> str
# root → "C:"; diğerleri → "C:/Documents/..." 

resolve_path(root: Node, path: str) -> Node
# "C:" ve "C:/" → root; sondaki / yok sayılır
# bilinmeyen segment → NodeNotFoundError
```

## 5.7 Complexity

| İşlem | Karmaşıklık |
|-------|-------------|
| DFS / recursive size | O(V) |
| Largest N | O(V log K) |
| Heap insert / extract / peek | O(log K) / O(log K) / O(1) |
| ID lookup | O(1) |
| Add (duplicate check) | O(C) |
| Delete | O(S) |
| Move (cycle + duplicate) | O(H + C) |
| get_path / resolve_path | O(H) / O(H·C) |

V = düğüm sayısı, K = N, H = yükseklik, C = bir klasördeki çocuk sayısı, S = silinen subtree boyutu.

Detaylar `docs/algorithms.md` içinde tutulur.

---

# 6. API CONTRACT

Sadece JSON. Hata formatı: `{"detail": "<message>"}`.  
Node objesi doğrudan dönülmez; service dict’e çevirir (klasör size’ı hesaplanmış olur).

**Strict types:** `schemas.py` içinde `size`, `parent_id`, `target_id` alanları `StrictInt` olmalı (Pydantic’in `5.0` / `"5"` gibi değerleri sessizce int’e çevirmesini engeller). Core ayrıca kendi kontrolünü yapar.

**Route sırası:** `/api/nodes/by-path`, `/api/nodes/{id}` route’larından **önce** tanımlanmalıdır. Aksi halde FastAPI `"by-path"` değerini id olarak parse etmeye çalışır.

| Method | Endpoint | Body / Query | Response |
|--------|----------|--------------|----------|
| GET | `/api/tree` | — | Nested tree: `{id, name, type, size, children}` |
| GET | `/api/nodes/by-path` | `?path=C:/a/b` | Node info |
| GET | `/api/nodes/{id}` | — | `{id, name, type, size, path, parent_id, children?}` |
| POST | `/api/folders` | `{parent_id, name}` | Created node (201) |
| POST | `/api/files` | `{parent_id, name, size}` | Created node (201) |
| DELETE | `/api/nodes/{id}` | — | `{deleted_count}` |
| PUT | `/api/nodes/{id}/move` | `{target_id}` | Updated node + new path |
| GET | `/api/nodes/{id}/size` | — | `{id, size}` |
| GET | `/api/nodes/{id}/path` | — | `{id, path}` |
| GET | `/api/analysis/largest-files` | `?n=5` (default 5, ≥1) | `[{id, name, size, path}, ...]` |
| GET | `/api/analysis/statistics` | — | `{total_size, file_count, folder_count}` |
| GET | `/api/analysis/folders` | — | `[{id, name, path, size}, ...]` |

Tam şemalar `docs/api_contract.md`’de. Contract değişikliği ekip onayı ister.

---

# 7. FRONTEND

Zorunlu arayüz:
- Sol: genişletilebilir klasör ağacı (ikonlar)
- Orta: seçili klasör içeriği + seçili öğe bilgisi
- Breadcrumb
- Dashboard: toplam boyut, dosya sayısı, klasör sayısı
- En büyük N dosya listesi (N girişi + full path)
- Ekle / sil / taşı kontrolleri

Kurallar:
1. Sadece Vanilla JS. Framework yok. HTML / CSS / JS ayrı dosyalar.
2. Backend tek kaynak. JS’te size, path veya analiz mantığı yazılmaz (KB/MB formatı serbest).
3. Her değişiklikten sonra API’den yeniden yükle.
4. Loading / empty / error state’leri göster; silmeden önce onay al.
5. Taşıma için target-folder seçici yeterli. Drag-and-drop opsiyonel.

---

# 8. CODING STANDARDS

1. PEP 8, type hints, önemli sınıflarda/metodlarda docstring.
2. Küçük, tek iş yapan fonksiyonlar. Gereksiz abstraction yok.
3. Exception’ları yutma.
4. `children` ve heap için list kullanılabilir.
5. Her veri yapısının tek implementasyonu.
6. Gerçek OS dosya sistemine dokunulmaz.
7. Kod, sorumlu öğrencinin rahatça anlatabileceği kadar basit olmalı.

---

# 9. AI AGENT RULES

1. Önce bu dosyayı, proje yapısını ve ilgili kaynak kodu oku. Boş proje varsayma.
2. Sadece kendi ownership alanındaki dosyalarda çalış (Bölüm 10). Paylaşılan contract / imza değişecekse önce gerekçe + etki listesi ile onay iste.
3. Minimal değişiklik yap. Çalışan kodu ve testleri bozma / zayıflatma.
4. Yeni framework, dependency, klasör, alternatif veri yapısı ekleme.
5. Sahte sonuç / hardcode yok. Her şey gerçek sanal ağaçtan gelsin.
6. İlgili testleri (normal + edge + regression) çalıştırmadan “bitti” deme.
7. İstenmedikçe commit / push / merge yapma. `main` üzerinde çalışma.
8. Her görev sonunda raporla: ne yapıldı, hangi dosyalar, hangi algoritmalar, test sonuçları, kalan sorunlar.
9. **AGENTS.md paylaşılan proje sözleşmesidir.** Tüm ekip üyelerinin açık onayı olmadan değiştirilmez.

---

# 10. TEAM & GIT

| Üye | Branch | Sahiplik |
|-----|--------|----------|
| 1 — Core | `feature/core-tree` | `backend/core/*`, `tests/test_node.py`, `tests/test_tree.py`, `docs/architecture.md` |
| 2 — Backend & UI | `feature/backend-ui` | `backend/main.py`, `backend/api/`, `backend/services/`, `frontend/`, `tests/test_api.py`, `tests/conftest.py`, `docs/api_contract.md`, `README.md`, `requirements.txt`, `.gitignore` |
| 3 — Algorithms | `feature/heap-analysis` | `backend/algorithms/*`, `tests/test_min_heap.py`, `tests/test_disk_analyzer.py`, `docs/algorithms.md` |

**Bağımlılık:** Phase 1’de `Node`, `FileSystem` imzaları ve exception’lar netleşip merge edilmeden diğerleri bunlara bağımlı kod yazmamalı. Member 3 heap’i bağımsız geliştirebilir.

Git: `main`’e commit yok. Anlamlı commit mesajı. PR aç → review → test → merge.

---

# 11. TESTING

Her modülü sahibi test eder. Zorunlu senaryolar:

- **Tree:** boş root, iç içe klasör, farklı klasörlerde dosya, parent–child doğru, ID index tutarlılığı.
- **Operations:** dosya sil, dolu klasör sil (index’ten de silinsin), dosya/klasör taşı, taşımadan sonra path’ler, reddetme durumları (self/descendant move, duplicate, root, invalid name/size, file’a taşıma). Red sonrası ağaç değişmemeli.
- **Size:** boş klasör = 0, dosyalı klasör, derin ağaç, add/delete/move sonrası güncelleme.
- **Min-Heap:** insert, extract, sıra, capacity (`capacity < 1` reddedilir), eşit key, boş heap, tek eleman.
- **Analysis:** N=1 ve N=5, N > dosya sayısı, dosya yok, geçersiz N, eşit size, doğru path’ler, statistics + folder_sizes. Sonuçlar bağımsız oracle (tüm dosyaları topla → sırala → top N) ile karşılaştırılmalı.
- **Paths:** get_path ↔ resolve_path round-trip, bilinmeyen path → hata.
- **API:** her endpoint success + Section 4.4 hata kodları.

---

# 12. PHASES & DEFINITION OF DONE

1. **Foundation** — klasör yapısı, Node, exceptions, FileSystem iskeleti + imzalar
2. **Core** — add/delete/move, traversal, size, path + Min-Heap (paralel)
3. **Analysis** — largest-N, statistics, folder_sizes
4. **API & UI** — endpoint’ler, ağaç gezgini, dashboard
5. **Integration** — merge, tüm testler, tutarlılık
6. **Delivery** — docs, ekran görüntüleri, sunum, veri yapılarının demosu

**Done kriteri:** Mimariye uygun, gerçek operasyon yapıyor, geçersiz girdide side-effect yok, testleri geçiyor, başka modülü kırmıyor, doğru branch’te, sorumlu öğrenci anlatabiliyor. Sadece UI’da “çalışıyor gibi” görünen özellik done değildir.

---

# 13. STARTUP DEMO DATA

`main.py` startup’ta örnek bir ağaç yükler (UI boş açılmasın). Örnek yapı:

```
C:/
├── Documents/
│   ├── report.pdf (2_500_000)
│   └── notes.txt (1_200)
├── Projects/
│   ├── app.py (8_400)
│   └── data/
│       └── big.bin (50_000_000)
└── Photos/
    └── img.jpg (3_200_000)
```

**Zorunlu kurallar:**
- `FileSystem` modül seviyesinde global olmaz; app / service örneğine bağlıdır.
- `main.py` modül seviyesinde `app = create_app(seed_demo=True)` tanımlar (`uvicorn backend.main:app` bunu kullanır). Testler `create_app(seed_demo=False)` çağırır.
- İmza: `create_app(seed_demo: bool = True) -> FastAPI`. Demo yükleme: `seed_demo_data(fs: FileSystem) -> None` (sadece `add_folder` / `add_file` çağırır).
- Demo data **sadece** `add_folder` / `add_file` üzerinden yüklenir. Ağaca doğrudan node eklemek “tek mutasyon noktası” kuralını bozar.
- Demo data sadece giriş verisidir; analiz sonuçları (size, largest-N vb.) asla hardcode edilmez, her zaman ağaçtan hesaplanır.
- Her test yeni bir app örneğiyle başlar. Bunun için `tests/conftest.py` fixture’ı kullanılır (Member 2 sorumluluğu).
- API istekleri sırasında demo data tekrar eklenmez / duplicate oluşturulmaz.
