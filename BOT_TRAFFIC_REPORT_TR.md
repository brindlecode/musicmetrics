# MusicMetrics.net: Bot trafiği ve bant genişliği optimizasyonu raporu

Tarih: 20 Aralık 2026 · Dal: `claude/jolly-fermat-dw7i3h` · **Üretime deploy EDİLMEDİ.**

Etiketler: **[DOĞRULANDI]** ölçülmüş/gözlenmiş gerçek · **[ÖLÇÜLDÜ]** yerel build'de ölçülen iyileşme ·
**[TAHMİN]** varsayıma dayalı · **[VARSAYIM]** doğrulanamayan · **[ONAY GEREKİR]** sizin kararınız.

---

## 1. Yönetici özeti

- **[DOĞRULANDI]** Netlify Observability'nin bu planda erişilebilen 1 saatlik penceresinde (20.12.2026, ~08:06–09:06 UTC)
  sitenin toplam trafiği **~472 MB/saat** idi. Bunun **~365 MB'ı (%77)**, kısıtlanması istenen 11 ticari tarayıcıdan geliyordu.
  Tek başına **ShapBot 245 MB/saat (%52)** kullandı. İkinci bir 1 saatlik pencerede ShapBot 275 MB/saat ölçüldü.
- **Uygulandı (3 bağımsız commit):**
  1. `robots.txt`: 11 tarayıcı, resmi belgelerle doğrulanmış token'larıyla `Disallow: /` aldı. Arama motorları, reklam botları, AI arama ve
     kullanıcı-tetikli botlar ile sosyal önizleme botlarına dokunulmadı.
  2. **Önceden var olan ciddi bir SEO hatası düzeltildi.** İngilizce sitemap (317.722 URL; tüm sanatçı ve şarkı sayfaları) hiçbir arama
     motoruna ulaşmıyordu, çünkü `/en/sitemap.xml` → `301 → /sitemap.xml` yönleniyordu. Ayrıca dosya 50.000 URL sınırını aşıyordu.
     Sitemap artık 40.000 URL'lik 8 parçaya bölündü ve her parça 200 dönüyor.
  3. Ana sayfa RSS'i (`/index.xml`) **80,9 MB** idi (her istekte ~8,5 MB brotli). Artık 100 öğeyle sınırlı ve **32 KB**.
- **[ÖLÇÜLDÜ]** 351.326 HTML sayfasının **hiçbiri değişmedi**. Title, açıklama, canonical, hreflang, JSON-LD, GTM, reklam ve affiliate
  işaretleri birebir aynı. Sitemap URL kümesi ve hreflang kümesi birebir aynı.
- **[TAHMİN]** Tarayıcılar robots.txt'ye uyarsa gözlenen saatte bant genişliği **~%77** düşer. ShapBot uymazsa düşüş **~%25** olur.
  Bu bir garanti değildir (bkz. bölüm 13).
- Ücretli hizmet, DNS, plan veya altyapı değişikliği **yok**. Edge/serverless fonksiyon **yok**.

## 2. Kök neden analizi

| Bulgu | Durum |
|---|---|
| Bant genişliğinin %77'si ticari tarayıcılardan (ShapBot %52, ExaSearchBot %14, Epochal-Search %6) | [DOĞRULANDI] Observability |
| ShapBot'un saatlik 44.756 adet 301'i: bot URL'nin sonundaki `/` işaretini kendisi siliyor. Her sayfa için `/x` adresini **iki kez** istiyor (iki kez 301), sonra `/x/` adresini istiyor (200). Örnek: aynı IP'den `/songs/skusta-clee-can-t-sue-me` 144 ms arayla iki kez 301 aldı, ardından `/songs/skusta-clee-can-t-sue-me/` 200 döndü | [DOĞRULANDI] istek logları |
| Site sondaki `/` olmadan bağlantı üretmiyor: 4.000 sayfalık örneklemde 629.052 bağlantının **0**'ı bu türde. 351.310 sitemap URL'sinin tamamı `/` ile bitiyor ve gerçek bir dosyaya karşılık geliyor | [DOĞRULANDI] yerel build |
| Kimliğini gizleyen bir kazıyıcı: `Chrome/109` (Mac) UA'sı, 104.250.52.x–53.x adreslerinden saatte ~2.100 istek ve ~31 MB (%6,6). robots.txt bu trafiği durduramaz | [DOĞRULANDI] Observability |
| Kırık İngilizce sitemap (yukarıda) ve 80,9 MB'lık RSS | [DOĞRULANDI] üretimde HEAD isteği + yerel build |

## 3. Mevcut altyapı bulguları

- **Framework [DOĞRULANDI]:** Hugo extended 0.142.0 (netlify.toml ve iş akışları). 7 dil var: EN kökte; TR, ES, PT, DE, FR ve JA alt dizinlerde.
  ~351 bin HTML sayfası üretiliyor.
- **Deploy [DOĞRULANDI]:** Yalnızca GitHub Actions `Update charts & deploy` (fetch-data.yml) iş akışı deploy ediyor. Bu iş akışı her gece
  02:00'de, varsayılan daldan (`claude/analyze-kworb-metrics-2mIwb`) `netlify deploy --prod` çalıştırıyor. Netlify'ın Git build'leri
  kapalı. `ci.yml` yalnızca build yapıyor. **Bu dala yapılan push deploy tetiklemez.**
- **robots.txt:** `layouts/robots.txt` şablonundan üretiliyor (`enableRobotsTXT = true`). Statik bir robots.txt yok.
- **_headers / _redirects:** `static/` içinde. HTML için `max-age=0, must-revalidate` (ETag ile 304). `/css` ve `/js` parmak izli ve
  `immutable`. `/fonts` `immutable` ama parmak izsiz (önceden var olan risk: dosya yerinde değişirse eski font önbellekte kalır).
- **Netlify Functions / Edge Functions / rate limiting:** yok.
- **Sitemap:** Hugo'nun çok dilli index'i + dil başına sitemap. Arama sayfası `noindex, follow`. Toplam 9 noindex sayfa var.
- **Canonical, hreflang, OG, Twitter, JSON-LD:** `baseof.html` ve `partials/schema/*`. Değişmedi.
- **GTM** `GTM-TFX57NZ5`, **AdSense** doğrulama meta etiketi ve `ads.txt`, **Adsterra** (onay sonrası yükleniyor), Amazon/Apple affiliate
  parametreleri: değişmedi.
- **Arama [DOĞRULANDI]:** `search-index.json` **32,5 MB** ham, **~7,0 MB** brotli. **Sayfa açılışında indirilmiyor.** Yalnızca arama
  diyaloğu açılınca veya yazmaya başlanınca indiriliyor (zaten lazy-load uygulanmış). Netlify bu dosyayı brotli ile sunuyor ve
  `max-age=1800` + ETag kullanıyor.
- Netlify Observability bu planda yalnızca **son 1 saati** gösteriyor. Aylık bot dağılımı ölçülemiyor.

## 4. Değiştirilen dosyalar

| Commit | Dosya | Tür |
|---|---|---|
| `8c13738` robots.txt | `layouts/robots.txt` | değişti |
| | `scripts/check-robots.py` | yeni (doğrulama aracı) |
| | `BOT_TRAFFIC_POLICY.md` | yeni (politika, kontrol, geri alma) |
| | `docs/REHBER.md`, `README.md` | 1'er satır |
| `b9d1123` Sitemap | `layouts/sitemap.xml`, `layouts/sitemapindex.xml` | yeni (Hugo'nun yerleşik şablonlarının yerine) |
| | `layouts/partials/sitemap/chunks.html`, `layouts/partials/sitemap/urlset.xml` | yeni |
| | `hugo.toml` (`params.sitemapChunkSize = 40000`), `README.md` | küçük ekleme |
| `e799de8` RSS | `hugo.toml` (`[services.rss] limit = 100`) | küçük ekleme |
| (bu rapor) | `BOT_TRAFFIC_REPORT_TR.md` | yeni |

HTML şablonlarının, CSS'in, JS'in, `_headers`'ın, `_redirects`'in ve iş akışlarının hiçbirine dokunulmadı.

## 5. Değişikliklerin açıklaması

1. **robots.txt:** Her kısıtlı tarayıcı için ayrı bir grup ve `Disallow: /` eklendi. GPTBot'un mevcut `Allow: /` grubu kaldırıldı ve yerine
   `Disallow: /` kondu. Diğer gruplar (`*`, OAI-SearchBot, ChatGPT-User, ClaudeBot, Claude-User, Claude-SearchBot, PerplexityBot,
   Google-Extended, Applebot-Extended, CCBot) **olduğu gibi** kaldı. Yeni bir `Allow: /` eklenmedi.
2. **Sitemap:** URL sayısı `sitemapChunkSize` değerini aşan bir dilin sitemap'i, kökte `/sitemap-<dil>-<n>.xml` dosyaları olarak yazılıyor.
   Hiçbir `_redirects` kuralı bu yolları yakalamıyor. `/sitemap.xml` index'i bu parçaları listeliyor. Şu an bu yalnızca EN için geçerli
   ve 8 parça üretiyor. Diğer 6 dilin sitemap'i aynı adreste, Hugo'nun yerleşik şablonuyla aynı biçimde kaldı.
3. **RSS:** Hugo'nun `services.rss.limit` ayarı 100 yapıldı. Ana sayfa beslemesi daha önce sitedeki **tüm** sayfaları listeliyordu
   (317.711 öğe, hepsinin tarihi aynı). Haftalık RSS'te 13 öğe var ve etkilenmedi. Beslemeler hiçbir sayfadan bağlanmıyor.

## 6. Nihai robots.txt (üretilen dosya, birebir)

```
User-agent: *
Allow: /
Disallow: /search/?
Disallow: /*/search/?
Disallow: /admin/

# AI assistants & answer engines are welcome to read and cite MusicMetrics.
User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: CCBot
Allow: /

# Bandwidth protection (December 2026). These commercial crawlers used most of
# the site's Netlify bandwidth. Each one is named by its own robots.txt token
# (checked against the operator's crawler page); their user-initiated fetchers
# (Shap-User, ExaUser, Epochal-User, Keenable-User, ElevenlabsBot, ChatGPT-User)
# are separate tokens and are not affected. Search engines are not affected.
# Rollback: delete the groups below (see BOT_TRAFFIC_POLICY.md).

# Parallel Web Systems search index - https://parallel.ai/parallel-web-systems-bots
User-agent: ShapBot
Disallow: /

# Exa search index - https://crawler.exa.ai/
User-agent: ExaSearchBot
Disallow: /

# Epochal search index - https://epochal.com/crawler/epochal-search
User-agent: Epochal-Search
Disallow: /

# SEO data vendor - https://dataforseo.com/dataforseo-bot
User-agent: DataForSeoBot
Disallow: /

# Brand monitoring - https://awario.com/bots.html
User-agent: AwarioBot
Disallow: /

# Keenable search index - https://keenable.ai/bot
User-agent: KeenableBot
Disallow: /

# ElevenLabs AI training - https://elevenlabs.io/docs/bots
User-agent: ElevenlabsCrawler
Disallow: /

# Ahrefs SEO index - https://ahrefs.com/robot
User-agent: AhrefsBot
Disallow: /

# OpenAI model training only (OAI-SearchBot and ChatGPT-User stay allowed above)
# https://developers.openai.com/api/docs/bots
User-agent: GPTBot
Disallow: /

# ByteDance - token taken from its user agent; compliance is not documented
User-agent: Bytespider
Disallow: /

# Reflection AI training - https://reflection.ai/bot
User-agent: Reflectionbot
Disallow: /

Sitemap: https://musicmetrics.net/sitemap.xml
```

## 7. Kısıtlanan tarayıcılar

| Token | Resmi kaynak | robots.txt'ye uyum | Gözlenen yük (1 saat) | Kaybedilecek görünürlük |
|---|---|---|---|---|
| ShapBot | parallel.ai/parallel-web-systems-bots | Evet (belgelenmiş) | 67.286 istek, 245 MB | Parallel'in arama API'si ve onu kullanan AI ajanları |
| ExaSearchBot | crawler.exa.ai | Evet | 7.177 istek, 67,6 MB | Exa arama API'si (AI ajanları/araçları). `ExaUser` açık |
| Epochal-Search | epochal.com/crawler/epochal-search | Evet | 2.983 istek, 28,1 MB | Epochal araması. `Epochal-User` açık |
| DataForSeoBot | dataforseo.com/dataforseo-bot | Evet | 894 istek, 7,4 MB | DataForSEO verisini kullanan SEO araçları |
| AwarioBot | awario.com/bots.html | **Belirsiz**: örnekler yalnızca AwarioSmartBot ve AwarioRssBot için | 744 istek, 6,4 MB | Awario marka izleme |
| KeenableBot | keenable.ai/bot | Evet (RFC 9309) | 503 istek, 2,6 MB | Keenable araması. `Keenable-User` açık |
| ElevenlabsCrawler | elevenlabs.io/docs/bots | Belirsiz (eğitim kapsamı) | 218 istek, 1,9 MB | ElevenLabs model eğitimi. `ElevenlabsBot` açık |
| AhrefsBot | ahrefs.com/robot | Evet | 100 istek, 0,7 MB | Ahrefs'teki site/backlink verisi eskir. `AhrefsSiteAudit` açık |
| GPTBot | developers.openai.com/api/docs/bots | Evet | 71 istek, 0,6 MB | OpenAI **model eğitimi**. ChatGPT arama (OAI-SearchBot) ve ChatGPT-User etkilenmez |
| Bytespider | **Resmi sayfa yok** (token UA'dan alındı) | **Belgelenmemiş**; üçüncü taraf raporlar uymadığını söylüyor | 596 istek, 3,5 MB | ByteDance ürünleri |
| Reflectionbot | reflection.ai/bot | Evet (~1 gün içinde) | 43 istek, 0,4 MB | Reflection AI eğitimi |

Belirtilmemiş kardeş token'lar `ExaSearchBot-Images`, `AwarioSmartBot`, `AwarioRssBot` ve `TikTokSpider` kısıtlanmadı. Bunlar
gözlenmedi ve istenmedi. Gerekirse sonraki aşamada eklenebilir.

## 8. Korunan tarayıcılar (yeni kısıtlama YOK)

Googlebot, Googlebot-Image, Googlebot-Video, Googlebot-News, GoogleOther, Google-InspectionTool, Mediapartners-Google, AdsBot-Google,
AdsBot-Google-Mobile, Storebot-Google, bingbot, Applebot, OAI-SearchBot, ChatGPT-User, PerplexityBot, Perplexity-User,
Claude-SearchBot, Claude-User, facebookexternalhit, Twitterbot, LinkedInBot, WhatsApp, TelegramBot, Discordbot, Slackbot.

Ayrıca açık kalanlar: Shap-User, ExaUser, Epochal-User, Keenable-User, ElevenlabsBot ve AhrefsSiteAudit. Grup C (izlenenler):
YandexBot, Baiduspider, Amazonbot, meta-webindexer, meta-externalagent, HatchFeed ve diğerleri. Hiçbir güvenlik katmanında UA'ya
dayalı beyaz liste yok.

## 9. SEO regresyon test sonuçları [ÖLÇÜLDÜ]

| Test | Sonuç |
|---|---|
| robots.txt: `protego` (Google kurallarıyla uyumlu ayrıştırıcı). 11 kısıtlı bot için token ve tam UA, 23 yol (sayfalar, sitemap'ler, ads.txt, llms.txt, CSS/JS/font/görsel) | 11/11 her yolda engelli. **42** korunan/izlenen bot 23/23 yolda serbest. `*` grubunun `/search/?` ve `/admin/` kuralları korunuyor |
| robots.txt: `robots-parser` (bağımsız ikinci ayrıştırıcı) | 11 kısıtlı ve 35 korunan bot ile 10 yolda geçti. Bu ayrıştırıcı tam UA'dan token çıkaramıyor, bu yüzden token ile test edildi |
| Üretilen robots.txt ile şablon | birebir aynı |
| HTML sayfa sayısı | 351.326 → 351.326. **0 HTML dosyası değişti** (MD5) |
| noindex sayfaları | 9 → 9 |
| 35 temsilî sayfa: 7 dilde ana sayfa, sanatçı, şarkı, ülke, global, Spotify, YouTube (en çok izlenen, günlük, sanatçılar), Apple Music, Deezer, Shazam, iTunes, albüm listeleri, haftalık, arama, 404 | title, açıklama, robots, canonical, hreflang, JSON-LD, OG, Twitter, GTM, AdSense meta, reklam slotları, affiliate bağlantıları, CSS/JS/preload: **hepsi aynı** |
| Sitemap URL kümesi | 351.310 = 351.310 (birebir aynı küme) |
| Sitemap hreflang alternatifleri | 274.302 = 274.302 (birebir aynı küme) |
| Sitemap limitleri | Her parça ≤ 40.000 URL ve ≤ 9,9 MB. XML biçimi geçerli. Her sitemap URL'si gerçek bir dosyaya karşılık geliyor (0 eksik) |
| Yönlendirme simülasyonu (`_redirects` kuralları yerelde uygulandı; üretimdeki `/en/sitemap.xml` 301 ve sondaki `/` olmayan URL 301 davranışlarını birebir yeniden üretiyor) | Index'teki 14 sitemap girdisinin **tamamı 200**. Yeni yönlendirme, zincir veya döngü yok |
| İç bağlantılar (4.000 sayfa örneklemi, 629.052 bağlantı) | Sondaki `/` olmadan bağlantı: 0. Bu değişiklikle gelen yeni kırık bağlantı: 0 (HTML değişmedi). Önceden var olan kırık bağlantılar için bkz. bölüm 14 |
| Playwright, yerel sunucu, 12 sayfa × masaüstü/mobil | Tümü 200. 4xx/5xx yok, JS hatası yok. CSS ve fontlar yüklendi. `search-index.json` açılışta yüklenmedi; arama etkileşiminde yüklendi ve sonuç verdi. Klavye (↓) seçimi ve `/search/?q=` sayfası çalışıyor. İstek sayıları ve baytlar öncesiyle **birebir aynı** |
| `ads.txt`, `llms.txt`, `search-index.json`, haftalık RSS | bayt bayt aynı |

## 10. Öncesi / sonrası teknik ölçümler [ÖLÇÜLDÜ, yerel build, aynı veri]

| Ölçüm | Öncesi | Sonrası |
|---|---|---|
| Toplam dosya | 351.632 | 351.640 (+8 sitemap parçası) |
| Toplam build çıktısı | 14.174.778.320 B | 14.085.891.856 B (−88,9 MB) |
| Arama motorunun **okuyabildiği** sitemap URL'leri | 33.588 (yalnızca 6 dil) | **351.310** |
| robots.txt | 553 B | 2.107 B |
| `/index.xml` (EN RSS) | 80.865.173 B (~8,5 MB br) | 31.941 B |
| Diğer dillerin RSS'i (her biri) | ~1.366.000 B | 24.932 B |
| `/sitemap.xml` | 927 B | 1.734 B |
| Build süresi | 53 dk 49 sn | 37 dk 19 sn (tek ölçüm, kontrollü değil; RSS'in payı olası ama kanıtlanmadı) |
| Temsilî sayfalar (ham / gzip): ana sayfa 75.039 / 16.054; global 247.806 / 39.525; sanatçı 80.230 / 15.167; şarkı 37.448 / 8.406 | | **değişmedi** |
| İlk sayfa yükü (Playwright, 24 sayfa/cihaz) | ör. ana sayfa masaüstü 24 istek / 331.798 B | **aynı** |
| `search-index.json` | 32,5 MB ham / 7,0 MB br; açılışta yüklenmiyor | aynı |

## 11. Yönlendirme incelemesi

- **[DOĞRULANDI]** Üretimdeki 301'lerin %96'sı ShapBot'tan (44.756/46.653). Neden: bot URL'deki sondaki `/` işaretini kendisi siliyor ve
  aynı URL'yi tekrar deniyor. Netlify'ın "pretty URL" yönlendirmesi doğru çalışıyor ve tek adımda tamamlanıyor. Döngü yok: bot üçüncü
  isteğini doğru adrese yapıyor ve 200 alıyor.
- **[DOĞRULANDI]** Redirect yanıtlarının bant genişliği: ShapBot için 17,98 MB/saat. Bu, ShapBot trafiğinin %7'si; asıl yük 200 dönen
  sayfalar (~227 MB/saat). ShapBot robots.txt'ye uyarsa bu 301'ler de biter.
- Site tarafında `/` eksik bağlantı yok. HTTP→HTTPS ve www→apex yönlendirmeleri tek adımlı. Bu yüzden iç bağlantı düzeltmesi gerekmedi.
  Mevcut SEO yönlendirmelerine (`/en/*`, `/spotify`, `/youtube`, `/trending`) dokunulmadı.
- **[DOĞRULANDI]** Sitemap index'in yönlendirmeye giden tek girdisi `/en/sitemap.xml` idi. Bölüm 5.2'deki değişiklikle düzeltildi.

## 12. search-index.json bulguları

- **[DOĞRULANDI]** Dosya otomatik indirilmiyor. Zaten lazy-load uygulanmış (`assets/js/main.js` içindeki `loadIndex()` yalnızca arama
  açılınca veya yazılınca çalışıyor). Bu yüzden değişiklik yapılmadı.
- **[DOĞRULANDI]** Ölçülen saatte 5 indirme (~20 MB, %4). İsteyenler gerçek tarayıcılardı.
- **[ONAY GEREKİR]** Dosya ham 32,5 MB, aktarımda ~7 MB. Mobil kullanıcı için ağır. Küçültme seçenekleri: dosyayı ilk harfe göre parçalamak
  veya düşük ağırlıklı girdileri ayrı bir dosyaya almak. Bu seçenekler arama sonuçlarının kapsamını veya davranışını etkileyebileceği için
  uygulanmadı.

## 13. Tahmini tasarruf ve varsayımlar [TAHMİN]

Gözlenen 1 saat: toplam ~472 MB; Grup A ~365 MB (%77,2).

| Senaryo | Saatlik tasarruf | Oran |
|---|---|---|
| 11 tarayıcının hepsi uyar | ~365 MB | ~%77 |
| ShapBot hariç hepsi uyar | ~119 MB | ~%25 |
| Yalnızca ShapBot uyar | ~245 MB | ~%52 |

Varsayımlar:
1. Gözlenen saat temsil edicidir. **[VARSAYIM]** Aralık ortalaması günde ~4,2 GB, yani saatte ~173 MB. Gözlenen saat bunun ~2,7 katı;
   tepe saat olabilir.
2. Tarayıcılar robots.txt'yi ~24 saat içinde okur ve uyar. Parallel, Epochal ve Reflection'ın belgeleri bunu belirtiyor.
3. Aylık tahmin: Aralık'ta bu sitenin 83,1 GB'ının yaklaşık %50–77'si bu botlardan geliyorsa, kalan ayda kayda değer bir düşüş beklenir.
   Ancak aylık bot dağılımı bu planda ölçülemiyor.

RSS limitinin ölçülmüş bir tasarrufu yok (son 2 saatte RSS isteği 0). Bu değişiklik bir riski ortadan kaldırıyor: her istek ~8,5 MB idi.
**Artış beklentisi:** Sitemap düzeltmesinden sonra Google ve Bing, 317 bin EN URL'yi sitemap'ten öğrenecek. Googlebot'un tarama hacmi ve
dolayısıyla bant genişliği **artabilir**. Bu, SEO açısından istenen bir sonuçtur.

## 14. Kalan riskler ve sınırlamalar

- robots.txt gönüllü bir yönergedir. Bytespider'ın uyumu belgelenmemiştir. AwarioBot ve ElevenlabsCrawler için uyum belirsizdir.
- Kimliğini gizleyen `Chrome/109` kazıyıcısı (~%6,6) robots.txt ile durdurulamaz.
- Kullanıcı-tetikli botlar (Keenable-User, Perplexity-User, ChatGPT-User) robots.txt'yi yok sayabilir. Bunlar zaten bilinçli olarak açık.
- **Önceden var olan sorun:** Haftalık, liste, şarkı, sanatçı ve ülke sayfaları, var olmayan yerelleştirilmiş şarkı ve sanatçı URL'lerine
  bağlantı veriyor. Örnek: `/de/weekly/2026-w48/` → `/de/songs/abba-the-winner-takes-it-all/` (404). 4.000 sayfalık örneklemde
  353 farklı hedef bulundu. Üretimde saatte ~1.200 404 var. Neden veri hattındaki `sl`/`loc` bayraklarıdır; düzeltmek veri hattına
  dokunmayı gerektirdiği için bu çalışmaya dahil edilmedi. Ayrı bir görev olarak önerildi.
- Mevcut AI gruplarındaki `Allow: /` kuralları (OAI-SearchBot, ChatGPT-User, Claude*, PerplexityBot, CCBot…), bu botlara `*` grubunun
  `/search/?` ve `/admin/` yasaklarını uygulamıyor. Bu önceden var olan bir durum. Değiştirmek korunan botlara yeni kısıtlama getireceği
  için dokunulmadı. **[ONAY GEREKİR]**
- `/fonts/*` dosyaları parmak izsiz ama `immutable`. Font dosyası yerinde değişirse eski font tarayıcı önbelleğinde kalır. Önceden var olan
  durum.
- `/favicon.ico` 404 dönüyor (saatte birkaç istek, önemsiz).
- Hugo eşit ağırlıklı sayfaları build'den build'e farklı sırada yazabiliyor. TR, ES ve JA sitemap'leri bu yüzden bayt düzeyinde farklı
  ama içerikleri aynı.
- Sitemap parçalarındaki URL'ler zamanla dosyalar arasında kayabilir. Bu protokol açısından sorun değildir.
- Google Search Console'da `/en/sitemap.xml` doğrudan gönderildiyse kaldırın; yalnızca `/sitemap.xml` gönderin.

## 15. Ücretli hizmetler ve altyapı bağımlılıkları

**Yok.** Plan, kredi, add-on, DNS, Cloudflare, Edge Function veya serverless fonksiyon değişikliği yapılmadı. Doğrulama araçları (`protego`,
Playwright) yalnızca yerelde kullanıldı.

## 16. Geri alma talimatları

- **Anında (deploy sonrası sorun çıkarsa):** Netlify → musicmetrics-net → Deploys → önceki "Charts update …" deploy'u → *Publish deploy*.
  `site-watch` iş akışı yalnızca "Charts update" başlıklı olmayan deploy'lara müdahale ettiği için bu işlem geri alınmaz. Ancak sonraki
  gece deploy'u varsayılan daldan tekrar yayınlar; bu yüzden ikinci adımı da yapın.
- **Kalıcı:** Varsayılan dalda ilgili commit'i geri alın, ardından *Actions → Update charts & deploy → Run workflow* çalıştırın:

```bash
git revert <robots-commit>      # yalnız robots.txt politikası
```

```bash
git revert <sitemap-commit>     # yalnız sitemap bölme
```

```bash
git revert <rss-commit>         # yalnız RSS limiti
```

  Commit'ler birbirinden bağımsızdır; bu dalda sırasıyla `8c13738`, `b9d1123` ve `e799de8`. Merge/squash sonrası hash değişebilir.
- Tek bir botu serbest bırakmak için `layouts/robots.txt` içindeki ilgili `User-agent`/`Disallow` çiftini silip deploy edin.

## 17. Üretime deploy talimatları [ONAY GEREKİR]

1. `claude/jolly-fermat-dw7i3h` dalını inceleyin. İsterseniz bunun için PR açabilirim.
2. Dalı varsayılan dal `claude/analyze-kworb-metrics-2mIwb`'ye merge edin. Merge tek başına deploy etmez.
3. Ya gece 02:00 TSİ otomatik çalışmayı bekleyin ya da *Actions → Update charts & deploy → Run workflow (deploy: true)* çalıştırın.
4. Deploy'dan sonra şu tek istekleri yapın (tarama değil):
   - `https://musicmetrics.net/robots.txt` yeni içeriği göstermeli.
   - `https://musicmetrics.net/sitemap.xml` 8 adet `sitemap-en-N.xml` girdisi içermeli.
   - `curl -I https://musicmetrics.net/sitemap-en-1.xml` 200 dönmeli.
   - `/index.xml` ~32 KB olmalı.
5. Google Search Console ve Bing Webmaster Tools'ta `/sitemap.xml` index'ini yeniden gönderin.

## 18. Deploy sonrası izleme planı

| Zaman | Kontrol |
|---|---|
| İlk 24 saat | Netlify Observability (aynı saat dilimi, 1 saatlik pencere): ShapBot, ExaSearchBot ve Epochal-Search istekleri `/robots.txt` dışında azalıyor mu? Googlebot, bingbot, OAI-SearchBot, PerplexityBot ve tarayıcı trafiği aynı mı? 5xx/403 artışı var mı? GSC → Sitemaps: `/sitemap.xml` "Başarılı" mı, kaç URL keşfedildi? AdSense/Adsterra gösterimleri normal mi? |
| İlk 72 saat | Kısıtlı botlar hâlâ geliyorsa robots.txt'yi yok sayıyorlardır. Bunları listeleyin; zorlayıcı önlem için onayınız gerekir. GSC Crawl stats'ta Googlebot istekleri artabilir (beklenen). Netlify günlük bant genişliği eğilimine bakın. GA4: organik ve chatgpt.com, perplexity.ai, claude.ai referansları |
| İlk 7 gün | GSC Pages: indekslenen sayfa sayısı. Sitemap'ten keşfedilen EN URL'leri artmalı. GSC Performance: tıklama, gösterim, ortalama pozisyon bir önceki 7 günle karşılaştırılmalı. Netlify'daki aylık kullanım eğrisi |
| İlk 28 gün | Ay sonu Netlify bant genişliği ile Aralık'ın ilk 20 günü (83,1 GB) karşılaştırılmalı. GSC'de 28 günlük karşılaştırma. GA4 referans trafiği. Grup C botların yükü yeniden değerlendirilmeli. Kimliğini gizleyen kazıyıcının payı ölçülmeli |

**Uyarı eşikleri:** organik tıklamalarda 7 günlük düşüş > %15, GSC'de indekslenen sayfalarda belirgin düşüş, AdSense/Adsterra'da ani
düşüş veya Googlebot'un 4xx/5xx oranında artış görülürse geri alma (bölüm 16) değerlendirilmeli.

## 19. Kalan 30 Netlify projesi için öneriler

1. Netlify Observability'de bant genişliğine göre en üst UA'ları inceleyin. Yarinhava.com (10,9 GB) ile başlayın, ardından StayAtNiche.com
   (3,7 GB).
2. Aynı 11 token'ı her sitenin kendi robots.txt kaynağına ekleyin. Statik dosyaysa `static/robots.txt`, Hugo'da şablon. Bu depodaki
   `scripts/check-robots.py` doğrulama için kullanılabilir.
3. Büyük siteler için şu ölçümleri yapın: tek sitemap > 50.000 URL mi, sitemap index yönlendirmeye mi gidiyor, RSS tüm sayfaları mı
   listeliyor? Bu sitede üçü de vardı.
4. **[ONAY GEREKİR]** robots.txt'yi yok sayan botlar ve gizli kazıyıcılar için zorlama gerekir. Seçenekler:
   - (a) Netlify Firewall/Traffic Rules: bu Legacy Free planda kullanılabilir olup olmadığı **doğrulanmadı**.
   - (b) Cloudflare ücretsiz planı Netlify'ın önüne koymak: DNS değişikliği gerektirir. UA veya ASN kuralları ve önbellekleme ile
     tasarrufu büyük olabilir ama SSL ve Netlify uyumu açısından dikkatli kurulum ister.

   Hiçbiri etkinleştirilmedi. İsterseniz ayrı bir teklif hazırlayabilirim.
5. Edge Function ile UA engelleme **önerilmez**. Her istekte çalışır ve bu planda çağrı limiti ile ek maliyet riski taşır.
