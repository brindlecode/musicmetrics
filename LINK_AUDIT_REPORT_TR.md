# MusicMetrics.net: Yerelleştirilmiş bağlantı düzeltmesi ve iç bağlantı denetimi raporu

Tarih: 20 Aralık 2026 · Dal: `claude/fix-localized-links` (PR #53, tabanı PR #52) · **Üretime deploy EDİLMEDİ.**

Etiketler: **[DOĞRULANDI]** ölçüldü/gözlendi · **[ÖLÇÜLDÜ]** yerel tam build'de ölçüldü · **[TAHMİN]** varsayıma dayalı ·
**[ONAY GEREKİR]** sizin kararınız.

## 1. Yönetici özeti

- **[ÖLÇÜLDÜ]** Tam üretim build'inde (351.326 HTML sayfası) **69,6 milyon iç bağlantının 13.705'i kırıktı** (9.031 benzersiz hedef).
  Hepsi haftalık özet sayfalarındaydı. Düzeltmeden sonra **0 kırık iç bağlantı** var.
- **Kök neden [DOĞRULANDI]:** Haftalık özetler, her şarkı ve sanatçının bağlantı bayraklarını (`s`, `sl`) **o haftanın** durumuyla arşivliyor.
  Bayraklar sonraki build'lerde değiştirilmeden kullanılıyor. Bir şarkı sonradan yerelleştirilmiş sayfasını (ya da 180 gün sonra sayfasını)
  kaybedince arşivdeki bağlantı kırılıyor.
- **Çözüm:** Tüm şarkı ve sanatçı bağlantıları artık tek bir merkezi çözümleyiciden geçiyor (`layouts/partials/func/entity-url.html`).
  Çözümleyici, sayfaları üreten içerik adaptörleriyle aynı veriyi kullanıyor ve şu sırayı uyguluyor:
  - **A.** Yerel sayfa varsa ona bağlan.
  - **B.** Yoksa İngilizce sayfaya bağlan.
  - **C.** O da yoksa düz metin göster.
- **[ÖLÇÜLDÜ]** Yalnızca **73 dosya** değişti; hepsi haftalık sayfa. Sitemap, canonical, hreflang, JSON-LD, robots.txt, RSS, reklam, analitik ve
  affiliate çıktıları birebir aynı. Yeni sayfa, yönlendirme veya çeviri üretilmedi.
- **[ÖLÇÜLDÜ]** Build süresi ve belleği artmadı: PR1 42 dk 33 sn / 10.862 MB, PR2 41 dk 34 sn / 10.792 MB (tek başına çalıştırılmış ölçümler).
- **CI:** PR #52'nin 3 CI çalışmasının üçü de başarılı.
  - PR #53'ün son kod commit'inin iki CI çalışması başarılı (34,1 ve 35,6 dk).
  - Aynı kodu içeren bir önceki commit'in iki çalışması ise **40 dakikalık zaman aşımıyla iptal edildi** (40 dk 17 sn).
  - Neden kod değil, CI süre sınırı. Yalnızca CI işinin sınırını 60 dakikaya çıkardım: PR #52'ye ayrı commit `b4d8e75`, PR #53'e merge.
- **Kritik altyapı riski [DOĞRULANDI]:** CI işi 40 dakikalık sınıra çok yakın: 34,7–38,9 dk. Gece deploy işi ise 210 dakikalık sınırda:
  18 Aralık'ta zaman aşımıyla iptal oldu. Bu sorun önceden vardı; bu PR'lardan kaynaklanmıyor (bkz. bölüm 9).

## 2. Kök neden analizi

| Bulgu | Kanıt |
|---|---|
| İçerik adaptörleri her katalog şarkı ve sanatçısı için İngilizce sayfa üretiyor. Diğer 6 dilde sayfa yalnızca `loc = true` ise üretiliyor | `content/_gen/songs/_content.gotmpl` ve `artists/_content.gotmpl` içindeki `if or $en $s.loc` koşulu |
| Bugünkü veride bayraklar tutarlı. `songLoc(k) = songPages.has(k) && locSongs.has(k)`, adaptörlerle aynı kümeler | `scripts/build-data.js`. Haftalık dışındaki tüm sayfa türlerinde 0 kırık bağlantı |
| Haftalık arşiv (`store/weekly/<hafta>.json`) `s` ve `sl` değerlerini haftanın kapandığı anki durumla saklıyor ve her build'de olduğu gibi `data/weekly/`a kopyalanıyor | `build-data.js` (`weekly` nesnesi ve `fs.cpSync(WEEKLY_STORE…)`) |
| `layouts/weekly/single.html` bu bayraklara körü körüne güveniyordu | şablon |
| Eski haftalarda (`2026-w39` vb.) `sl` alanı hiç yok. Bu yüzden yerel sayfa olsa bile İngilizceye bağlanıyordu | arşiv şeması |
| `2026-w39` haftası, bayrak dosyası olmayan `deezer_cs` ve `deezer_dd` grafik kimliklerini içeriyor (`/flags/cs.png`, `/flags/dd.png`) | denetim + arşiv |

## 3. Değiştirilen dosyalar (PR #53, 3 commit)

| Commit | Dosyalar |
|---|---|
| `ae8b359` Denetim aracı | `scripts/audit-links.py` (yeni) |
| `e4aa32b` Bayraklar | `layouts/partials/flag.html` |
| `be1bdf3` Merkezi çözümleyici | `layouts/partials/func/entity-url.html` (yeni), `scripts/build-data.js` (`data/song_pages.json`), 17 şablon: `index.html`, `index.llms.txt`, `weekly/single.html`, `partials/chart-list.html`, `partials/mini-list.html`, `charts/platform.html`, `chart-albums/single.html`, `most-viewed/single.html`, `yt-daily/single.html`, `yt-artists/single.html`, `spotify/single.html`, `artist/single.html`, `artists/list.html`, `country/single.html`, `song/single.html`, `partials/schema/entity.html`, `partials/func/crumbs.html` |
| (bu rapor) | `LINK_AUDIT_REPORT_TR.md` |
| `b4d8e75` (PR #52'de, PR #53'e merge) | `.github/workflows/ci.yml`: `timeout-minutes` 40 → 60 |

## 4. Uygulama ayrıntıları

- **Merkezi çözümleyici:** `partial "func/entity-url.html" (dict "kind" "song"|"artist" "slug" …)` bir URL ya da `""` döndürür.
  Şablonlar `""` gelirse metni bağlantısız gösterir. Hedefin var olup olmadığı iki harita aramasıyla belirlenir:
  sanatçılar için `site.Data.artists`, şarkılar için `site.Data.song_pages`. Dosya sistemi erişimi yok ve karmaşıklık O(1).
- **Önceden hesaplanmış arama tablosu:** Şarkı anahtarları (`sanatçı--başlık`) slug'dan farklı ve 3 slug çakışması var. Bu yüzden
  `build-data.js`, adaptörlerin kullandığı `songsOut` verisinden `data/song_pages.json` dosyasını yazıyor: 223.341 slug, 2.218'i
  yerelleştirilmiş, 7,5 MB.
- **Kapsanan bileşenler:** ana sayfa (öne çıkan şarkı ve sanatçılar, yükselenler, yeni girişler, sanatçı kartları), haftalık sayfalar,
  global, ülke ve platform listeleri, albüm listeleri, Spotify, YouTube (en çok izlenen, günlük, sanatçılar), sanatçı sayfaları
  (şarkılar, ilgili sanatçılar), sanatçı listesi, ülke sayfasındaki en iyi sanatçılar, şarkı sayfaları (sanatçılar, "diğer şarkıları"),
  breadcrumb, JSON-LD ve `llms.txt`.
  - Arama sonuçları zaten `site.Data.songs` ve `site.Data.artists`'ten üretiliyordu; yapısı gereği doğru olduğu için değiştirilmedi.
  - Dil seçicisi ve hreflang Hugo'nun gerçek çevirilerini (`.AllTranslations`) kullanıyor; çeviri yoksa dil seçicisi o dilin ana
    sayfasına gidiyor. 0 kırık.
- **Yapılmayanlar:** yeni sayfa, çeviri, yönlendirme veya soft-404 yok. Mevcut URL, canonical ve hreflang ilişkileri değişmedi.

## 5. İç bağlantı denetimi: öncesi / sonrası [ÖLÇÜLDÜ]

Araç: `scripts/audit-links.py`, HTML5 ayrıştırıcı (selectolax/Lexbor). Hedefler gerçek dosya envanteri ve `public/_redirects`
kurallarıyla çözüldü. HTML, CSS, JS, font, görsel, XML, JSON, harici URL, query, fragment ve geçerli yönlendirme hedefleri ayrı ayrı
sınıflandırıldı.

| Ölçüm | PR #52 build'i | PR #53 build'i |
|---|---|---|
| Taranan HTML sayfası | 351.326 | 351.326 |
| İncelenen iç bağlantı | 69.609.119 | 69.609.070 |
| — sayfa (HTML) / görsel / CSS / JS / font / XML / manifest | 45.956.817 / 21.863.552 / 351.325 / 383.287 / 351.325 / 351.326 / 351.325 | 45.956.782 / 21.863.538 / aynı |
| Harici URL (sayılmadı) | 7.958.418 | 7.958.418 |
| Yalnızca fragment (`#…`) / fragment'lı / query'li | 695.702 / 702.650 / 0 | aynı |
| **Kırık iç bağlantı** | **13.705** | **0** |
| Benzersiz kırık hedef | 9.031 | 0 |
| Dile göre kırık | TR, ES, PT, DE, FR, JA: 2.283'er; EN: 7 | hepsi 0 |
| Sayfa türüne göre kırık | weekly: 13.705; diğer tüm türler: 0 | 0 |
| Hedefe göre kırık | yerel şarkı: 13.656; İngilizce şarkı: 35; bayrak görseli: 14 | 0 |
| Geçerli yerel şarkı bağlantısı (yerel sayfalardan) | 603.337 | 604.165 (**+828**, A kuralıyla yükseltildi) |
| Geçerli yerel sanatçı bağlantısı (yerel sayfalardan) | 576.282 | 576.348 (**+66**) |
| İngilizce şarkı bağlantısı (yerel sayfalardan) | 510.479 | 523.307 |
| **Eklenen İngilizce geri dönüş (B)** | – | **13.656** |
| **Düz metne çevrilen bağlantı (C)** | – | **35** |
| Kaldırılan kırık bayrak görseli | – | 14 |
| Denetim süresi / işçi başına tepe bellek | 9,9 dk / 247 MB (html.parser) | 4,7 dk / 249 MB (Lexbor) |

Sağlama: 13.656 (B) + 35 (C) + 14 (bayrak) = 13.705 = önceki kırık sayısı.

## 6. Bütünlük kontrolleri [ÖLÇÜLDÜ]

| Kontrol | Sonuç |
|---|---|
| Üretilen sayfa sayısı | EN 317.733; diğer 6 dilde 5.603'er. Değişmedi |
| Değişen dosyalar (MD5, 351.640 dosya) | 73, hepsi `*/weekly/*/index.html`. HTML dışı değişen dosya 0 |
| Değişen sayfalarda head ve JSON-LD | title, canonical, hreflang, robots ve JSON-LD birebir aynı |
| Sitemap | 14 dosya byte-identical. 351.310 URL. En büyük dosya 40.000 URL / 9,4 MiB (sınır 50.000 / 50 MB). XML biçimi geçerli |
| Sitemap ve gerçek Netlify yönlendirmeleri | index'teki 14 girdinin tamamı `_redirects` simülasyonunda 200. `/en/sitemap.xml` artık index'te yok |
| hreflang ve dil seçicisi | denetimde `link[hreflang]` ve `a[hreflang]` bağlamlarında 0 kırık. Hedefler yalnızca gerçek çeviriler |
| robots.txt (PR #52 politikası) | `check-robots.py` geçti. Dosya değişmedi |
| RSS limiti, arama indeksi, `llms.txt`, `ads.txt` | değişmedi |

## 7. Tarayıcı regresyon testleri [ÖLÇÜLDÜ]

Playwright ile masaüstü ve mobil (390×844) testleri yapıldı. 7 dilin her birinde ana sayfa, haftalık, global liste, ülke ve sanatçı
sayfası test edildi; ayrıca şarkı, Spotify, YouTube, Apple ve güncel hafta sayfaları eklendi. Toplam 84 sayfa/cihaz kombinasyonu.

- Render edilmiş DOM'daki her site içi bağlantı yerel sunucudan istendi: **23.062 bağlantı, 0 kırık**. PR #52 build'inde 6 yerel
  `weekly/2026-w48` sayfasında 1.908 kırık vardı.
- 4xx/5xx yok, JS hatası yok. CSS ve fontlar yükleniyor.
- Arama yalnızca etkileşimde `search-index.json` indiriyor. Sonuçlar ve klavye seçimi doğru; `/search/?q=` sayfası çalışıyor.
- HTML'i değişmeyen 3 sayfada ±1 istek ve ~2 KB fark görüldü. Bu, tembel yüklenen görsellerin zamanlamasından kaynaklanan test gürültüsü;
  dosyalar MD5 ile aynı.

## 8. Build süresi ve bellek [ÖLÇÜLDÜ]

| Build | Duvar süresi | Tepe RSS | Kullanıcı CPU |
|---|---|---|---|
| PR #52 (tek başına, ölçümlü) | 42 dk 33 sn | 10.862 MB | 8.195 sn |
| PR #53 | 41 dk 34 sn | 10.792 MB | 7.944 sn |
| PR #52 (ilk ölçüm, eşzamanlı test varken) | 37 dk 19 sn | – | – |

Aynı kodun iki çalışması arasında ±%10 oynama var. PR #53 süreyi veya belleği ölçülebilir biçimde artırmıyor.

## 9. CI ve deploy zaman aşımı riski [DOĞRULANDI] — **[ONAY GEREKİR]**

| İş akışı | Sınır | Gözlenen |
|---|---|---|
| `ci.yml` build işi | `timeout-minutes: 40`, **60'a çıkarıldı** | PR #52: 34,7 / 35,8 / 38,9 dk (Hugo adımı 32,9–37,0 dk). PR #53: 34,1 / 35,6 dk başarılı; aynı kod 40 dk 17 sn'de **iptal**. Kasım ve Aralık başında 21–31 dk |
| `fetch-data.yml` update işi (gece deploy) | `timeout-minutes: 210` | 16.12: 3 sa 29 dk · 17.12: 2 sa 18 dk · **18.12: 210 dk'da iptal** (yedek cron 06:52'de deploy etti) · 19.12: 3 sa 26 dk |
| Bunun ayrıntısı (19.12) | | veri 7 dk, Hugo 36 dk, **Netlify yükleme 2 sa 36 dk** |

- Site her gün büyüyor (katalog). CI 40 dakikayı aşmaya başladı. Bu yalnızca CI'ı kırmızıya çevirir, deploy'u durdurmaz. Sınır artık 60 dakika.
- Gece deploy işi zaman aşımı sınırında. İptal olursa o gece site güncellenmez; yedek cron'lar 04:37 ve 07:17'de yeniden dener.
  PR #52 ve #53 bu süreyi artırmıyor. PR #52 yükleme boyutunu biraz azaltıyor (RSS 81 MB → 32 KB).
- **Öneri (onayınızla):**
  1. ~~`ci.yml` için `timeout-minutes: 60`~~: **uygulandı** (yalnızca CI; deploy etmez).
  2. `fetch-data.yml` update işi için 300–330 dk. GitHub'ın barındırılan runner sınırı 360 dk.
  3. Ayrı bir çalışma olarak, her gece ~200 bin dosyanın neden değiştiğinin incelenmesi. Değişmeyen sayfalar tarih damgası yüzünden
     değişiyor olabilir. Yükleme süresini kısaltmanın asıl yolu bu.

  2. ve 3. maddeleri yapmadım; deploy sürecini etkiledikleri için onayınız gerekiyor.

## 10. Kalan riskler ve sınırlamalar

- Arşivdeki eski `s`/`sl` bayrakları artık bağlantı üretiminde kullanılmıyor, ama `store/weekly` verisi olduğu gibi duruyor (tarihî kayıt).
- `data/song_pages.json` gece build'inde `build-data.js` tarafından üretilir. Dosya yoksa (yalnızca `hugo` çalıştırılırsa) tüm şarkı
  bağlantıları düz metne döner. CI ve deploy her zaman önce `build-data.js` çalıştırdığı için bu bir sorun oluşturmaz.
- Denetim aracı, JavaScript ile oluşturulan arama sonuçlarını HTML'den göremez. Bu sonuçlar yapısı gereği doğru veriden üretiliyor ve
  tarayıcı testinde kontrol edildi.
- `fileExists` kontrolü yalnızca `static/flags/` için yapılıyor ve ülke kodu başına bir kez çalışıyor.

## 11. Üretime hazırlık ve önerilen sıra

**Öneri:** Her iki PR da teknik olarak üretime hazır. Tüm yerel testler geçti ve iki PR'ın son kod commit'lerinin CI'ı başarılı.
En güvenli sıra:

1. PR'larda en son CI çalışmasının yeşil olduğunu kontrol edin.
2. **PR #52**'yi varsayılan dala (`claude/analyze-kworb-metrics-2mIwb`) merge edin.
3. İsterseniz önce yalnızca #52'yi bir gece yayında tutun; robots.txt ve sitemap'i 24 saat izleyin (PR #52 raporu, bölüm 18).
4. **PR #53**'ü merge edin. #52 merge edilince GitHub, #53'ün tabanını varsayılan dala çevirmeyi önerir; gerekirse tabanı değiştirin.
5. Deploy için gece 02:00 TSİ çalışmasını bekleyin ya da *Actions → Update charts & deploy → Run workflow* çalıştırın.
   Upload ~2,5 saat sürer.
6. Deploy sonrasında şunları tek tek isteyin (tarama değil): bir yerel haftalık sayfa, ör.
   `https://musicmetrics.net/tr/weekly/2026-w48/` (bağlantıları açılmalı), `/robots.txt`, `/sitemap.xml` ve `curl -I /sitemap-en-1.xml`.
7. Netlify Observability'de 404 sayısının düşmesini izleyin. Önceki ölçüm saatte ~1.200 idi; bunların bir kısmı eski sayfaların harici
   bağlantılarından gelir ve sürer.

**Geri alma:** varsayılan dalda `git revert be1bdf3` (bağlantılar) ve/veya `git revert e4aa32b` (bayraklar), ardından deploy iş akışını
çalıştırın. Commit'ler birbirinden bağımsızdır; squash-merge yapılırsa PR'ın birleşik commit'i geri alınır. Anında geri alma için
Netlify'da önceki "Charts update" deploy'unu yayınlayın (ayrıntılar: `BOT_TRAFFIC_REPORT_TR.md`, bölüm 16).

**Üretime deploy için açık onayınızı bekliyorum.**
