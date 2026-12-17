# Soyut Veri Tipleri ve Alternatif Veri Yapısı Ölçümü

Bu belge, ders raporuna eklenen soyut veri tipi (ADT) tanımlarının ve ölçüm
sonuçlarının depodaki kaynağıdır. Tablolardaki bütün sayılar
`benchmarks/compare_largest_files.py` betiğinin bu depoda çalıştırılmasıyla
üretilmiştir; önceki incelemelerden sayı kopyalanmamıştır.

## 1. Yeniden çalıştırma komutu

```
python -m benchmarks.compare_largest_files --repeats 15
```

Betik, sabit tohumlu (seed = 20251218) sentetik bir sanal ağaç kurar, aynı ağaç
üzerinde uygulamanın özel min-heap'ini ve yalnızca bu betikte tanımlı "bütün
adayları tutup sıralayan liste" yöntemini çalıştırır, iki yöntemin aynı sonucu
verdiğini doğrular, süreleri çok tekrarın ortancası olarak raporlar ve tepe ek
belleği ayrı bir koşuda `tracemalloc` ile ölçer. Sıralı liste yalnızca ölçüm
amacıyla vardır; arka uç onu hiçbir yerde içe aktarmaz ve uygulamanın min-heap'i
değiştirilmemiştir.

Ölçüm ortamı: Windows 11 (10.0.26300), Python 3.12.10, FastAPI 0.135.2,
Pydantic 2.12.5, pytest 9.1.1. Tüm süreler yereldir ve süreç içinde ölçülmüştür;
tarayıcı süreleri bu tablolara karıştırılmamıştır.

## 2. Genel ağaç ADT'si

| Başlık | Genel Ağaç (`backend/core`) |
|---|---|
| Arayüz / operasyonlar | `get_root()`, `find_node(id)`, `add_folder(parent_id, name)`, `add_file(parent_id, name, size)`, `delete_node(id)`, `move_node(id, target_id)`; dolaşma ve hesaplama: `dfs(node)`, `collect_files(root)`, `find_by_name(root, name)`, `calculate_size(node)`, `get_full_path(node)` |
| Bellekte temsil | Her düğüm bir `Node` nesnesidir: `id`, `name`, `type`, `size` alanları, tek bir `parent` işaretçisi ve çocukları tutan bir Python listesi. Klasör boyutu alan olarak saklanmaz; her sorguda alt ağaçtan türetilir. Kök `C:` sanal diskini temsil eder. |
| Korunan kurallar (invariant) | (1) **Ebeveyn–çocuk tutarlılığı:** bir düğüm bir klasörün `children` listesindeyse `node.parent` o klasördür; ekleme, silme ve taşıma işlemleri iki yönü birlikte günceller. (2) **Döngü yasağı:** kök taşınamaz, bir düğüm kendi içine veya kendi alt ağacındaki bir düğümün içine taşınamaz. (3) **Kardeş adlarının benzersizliği:** aynı klasörde iki düğüm aynı adı taşıyamaz. (4) Kök dışındaki her düğümün tam olarak bir ebeveyni vardır. (5) Dosyaların çocuğu olamaz ve dosya hedef klasör olarak kullanılamaz. (6) Boyutlar negatif olmayan tam sayılardır. (7) Geçersiz istek ağacı kısmen değiştirmez: doğrulamalar düğüm listelerden çıkarılmadan önce yapılır. |
| Zaman maliyeti | `find_node` O(V) — ayrı bir kimlik indeksi tutulmadığı için sabit zamanlı arama iddia edilmez. `add_folder` / `add_file`: ebeveyni bulma O(V) + kardeş adı denetimi O(C). `delete_node`: O(V) + listeden çıkarma O(C). `move_node`: O(V) + döngü denetimi O(S) + ad denetimi O(C). `calculate_size(node)` tek bir alt ağaç için O(V<sub>alt</sub>). `dfs` O(V). `get_full_path` O(H). |
| Ek bellek maliyeti | Ağacın kendisi O(V). Özyinelemeli `dfs`, `calculate_size` ve `_contains` çağrı yığını için O(H); `get_full_path` ad listesi için O(H). İşlem başına kalıcı ek yapı yoktur. |

V = ilgili alt ağaçtaki düğüm sayısı, C = kardeş sayısı, S = taşınan alt ağacın
düğüm sayısı, H = ağaç yüksekliği.

**Tek alt ağaç ile bütün klasörlerin yeniden hesaplanması aynı maliyet
değildir.** `calculate_size(node)` tek bir çağrıda yalnızca o alt ağacı gezer ve
O(V<sub>alt</sub>) maliyetlidir. Buna karşılık `GET /api/tree` yanıtı üretilirken
ve `GET /api/analysis/folders` çalışırken her klasör için bu hesap yeniden
yapılır; toplam iş bütün klasörlerin alt ağaç büyüklüklerinin toplamıdır, yani
dengeli ağaçta O(V·H), zincir biçimli en kötü durumda O(V²). Tablo 2'deki "tek
alt ağaç boyutu" ile "tüm klasör boyutları" sütunları bu ayrımın ölçülmüş
karşılığıdır.

## 3. Min-heap ADT'si

| Başlık | Özel Min-Heap (`backend/algorithms/min_heap.py`) |
|---|---|
| Arayüz / operasyonlar | `__init__(capacity)`, `insert(item)`, `extract_min()`, `peek()`, `heapify_up(index)`, `heapify_down(index)`, `__len__()` |
| Bellekte temsil | Tek bir Python listesi, tam ikili ağacın düzey sıralı dizilimi: `index` düğümünün çocukları `2*index+1` ve `2*index+2`, ebeveyni `(index-1)//2`. Öğeler `(boyut, dolaşma sırası, düğüm)` demetleridir; böylece eşit boyutlar karşılaştırılırken düğüm nesnesi değil dolaşma sırası kullanılır. |
| Korunan kurallar (invariant) | (1) **Sıralama özelliği:** her `i > 0` için `heap[(i-1)//2] <= heap[i]`; `insert` `heapify_up`, `extract_min` `heapify_down` ile bu kuralı işlem sonunda geri kurar. (2) **Kapasite sınırı:** `0 <= len(heap) <= capacity`; dolu yığına ekleme `OverflowError` yükseltir, bu yüzden en büyük N algoritması önce `extract_min` çağırır. (3) Liste boşluksuzdur, yani ağaç her zaman tamdır. (4) `capacity` sıfırdan büyük bir tam sayıdır. (5) Boş yığında `peek` ve `extract_min` `IndexError` yükseltir; sessizce varsayılan değer döndürülmez. |
| Zaman maliyeti | `insert` O(log K), `extract_min` O(log K), `heapify_up` / `heapify_down` O(log K), `peek` O(1), `__len__` O(1). En büyük N dosya algoritmasının tamamı O(V log K). |
| Ek bellek maliyeti | Yığının tamamı O(K); işlem başına ek yapı O(1). Kapasite istenen dosya sayısıyla sınırlı olduğu için ek bellek dosya sayısından bağımsızdır. |

K = istenen en büyük dosya sayısı (yığın kapasitesi), V = ziyaret edilen düğüm
sayısı.

## 4. Ölçüm sonuçları

Sabit tohum 20251218, N = 10, 15 tekrarın ortancası. "Aynı sonuç" sütunu, iki
yöntemin döndürdüğü dosya kimliği ve boyut dizilerinin birebir eşit olduğunu
gösterir.

### Tablo A. En büyük N seçimi: özel min-heap ile sıralı liste

| Dosya (V düğüm) | Yöntem | Ortanca (ms) | En az–en çok (ms) | Tepe ek bellek (KiB) | Aynı sonuç |
|---|---|---|---|---|---|
| 100 (114) | Özel min-heap (uygulama) | 0,146 | 0,074–0,164 | 0,4 | evet |
| 100 (114) | Sıralı liste (karşılaştırma) | 0,028 | 0,027–0,043 | 4,1 | evet |
| 10.000 (11.251) | Özel min-heap (uygulama) | 5,507 | 5,165–11,170 | 0,7 | evet |
| 10.000 (11.251) | Sıralı liste (karşılaştırma) | 7,645 | 7,132–12,388 | 1.756,9 | evet |

Ayrıca eşit boyutların bulunduğu bir ağaçta (200 dosya, yalnızca 30 farklı
boyut) iki yöntemin döndürdüğü boyut dizileri de aynıdır; eşitlik durumunda
hangi dosyanın seçildiği değişebilir, dönen boyut kümesi değişmez. Bu denetim
`tests/test_largest_files_equivalence.py` içinde otomatik testle de koşulur.

### Tablo B. Ölçek büyüdükçe dolaşma, istatistik ve tam ağaç yanıtı

| Dosya | DFS (ms) | İstatistik (ms) | Tek alt ağaç boyutu (ms) | Tüm klasör boyutları (ms) | Tam ağaç yanıtı (ms) | Yanıt (KiB) |
|---|---|---|---|---|---|---|
| 100 | 0,019 | 0,050 | 0,015 | 0,068 | 0,122 | 13,3 |
| 10.000 | 3,052 | 6,984 | 1,774 | 14,887 | 23,564 | 1.356,3 |

### Tablo C. Yerel API süreleri (süreç içi TestClient — tarayıcı süresi değildir)

| Dosya | Uç nokta | Ortanca (ms) | Yanıt (KiB) |
|---|---|---|---|
| 100 | `GET /api/tree` | 4,717 | 12,0 |
| 100 | `GET /api/analysis/statistics` | 4,319 | 0,1 |
| 100 | `GET /api/analysis/largest-files?n=10` | 4,971 | 1,0 |
| 100 | `GET /api/analysis/folders` | 5,058 | 1,1 |
| 10.000 | `GET /api/tree` | 77,374 | 1.225,7 |
| 10.000 | `GET /api/analysis/statistics` | 16,186 | 0,1 |
| 10.000 | `GET /api/analysis/largest-files?n=10` | 15,326 | 1,3 |
| 10.000 | `GET /api/analysis/folders` | 25,374 | 139,0 |

## 5. Yorum ve veri yapısı seçiminin gerekçesi

**Küçük ölçekte sıralı liste daha hızlıdır.** 100 dosyada bütün adayları tutup
sıralamak 0,028 ms, min-heap 0,146 ms sürmüştür; yani liste yaklaşık beş kat
hızlıdır. Nedeni açıktır: 100 öğelik bir listenin C ile yazılmış `list.sort`
çağrısıyla sıralanması, Python düzeyinde yürüyen `insert` / `extract_min`
döngülerinden ucuzdur. Bu sonuç raporda gizlenmemelidir.

**Ölçek büyüdükçe sıra değişir ve asıl fark bellekte ortaya çıkar.** 10.000
dosyada min-heap 5,507 ms ile listenin 7,645 ms'sinden yaklaşık 1,4 kat
hızlıdır. Tepe ek bellek ise 0,7 KiB'a karşı 1.756,9 KiB'dır: min-heap yaklaşık
2.500 kat daha az ek bellek kullanmıştır. Min-heap'in ek belleği dosya sayısı
100'den 10.000'e çıkarken 0,4 KiB'dan 0,7 KiB'a çıkmış, yani neredeyse sabit
kalmıştır; listenin ek belleği ise 4,1 KiB'dan 1.756,9 KiB'a, dosya sayısıyla
doğru orantılı biçimde büyümüştür. Bu, O(K) ile O(F) ek bellek farkının doğrudan
ölçülmüş hâlidir.

**Seçimin gerekçesi.** Uygulamada istenen aday sayısı küçüktür (arayüzün
varsayılanı N = 5, üst sınırı 100); dosya sayısının üst sınırı ise yoktur. Bu
nedenle ek belleği istenen aday sayısıyla sınırlayan, ölçekten bağımsız kalan ve
büyük ağaçlarda zaman olarak da geride kalmayan min-heap tercih edilmiştir.
Küçük ağaçlarda listenin mutlak üstünlüğü mikro saniyeler düzeyindedir ve
kullanıcı tarafından fark edilmez; buna karşılık 10.000 dosyada listenin ek
belleği 1,7 MiB'a çıkmaktadır. Ders kapsamı açısından ikinci bir gerekçe de
yığının O(V log K) sınırını ve sıralama özelliğini açıkça göstermesidir.

**Ölçek etkisi.** Düğüm sayısı yaklaşık 99 kat arttığında istatistik süresi 140,
tek alt ağaç hesabı 118 ve yanıt boyutu 102 kat artmıştır; bu üçü doğrusal
davranışla uyumludur. Buna karşılık bütün klasör boyutlarının hesaplanması 219,
tam ağaç yanıtının üretilmesi 193 kat artmıştır. Bu doğrusalüstü artış, her
klasör için alt ağaç boyutunun ayrı ayrı yeniden hesaplanmasından
kaynaklanmaktadır ve yukarıdaki O(V·H) analizini doğrular. Yerel API tarafında
da en pahalı uç nokta `GET /api/tree`'dir: 4,7 ms'den 77,4 ms'ye çıkar ve 1,2
MiB gövde üretir. 100 dosyadaki yaklaşık 4–5 ms'lik taban, algoritma maliyeti
değil ASGI istek döngüsünün sabit giderdir; bu yüzden küçük ölçekte uç noktalar
birbirinden ayırt edilemez. 100 dosya ölçeğindeki süreler mikro saniye
düzeyinde olduğundan oranlar gürültü taşır; anlamlı olan yön ve büyüklük
mertebesidir.

**Sonraki adım.** Klasör toplamlarını her klasör için ayrı ayrı değil,
çocuklardan ebeveyne doğru tek bir geçişte hesaplamak `GET /api/tree` ve
`GET /api/analysis/folders` maliyetini O(V)'ye indirecektir. Ölçüm betiği bu
iyileştirmenin etkisini aynı tohum ve ölçeklerle yeniden ölçmek için hazırdır.
