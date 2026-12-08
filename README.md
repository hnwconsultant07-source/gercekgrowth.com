# gercekgrowth website

gercekgrowth.com'un yeni sürümü. Statik site — build aracı, framework ya da
sunucu gerektirmiyor. İki dilli: İngilizce kök dizinde, Türkçe `/tr/` altında.

```
gercekgrowth website/
├── site/            ← YAYINLANACAK KLASÖR. Hosting'e bunu yükle.
├── _source/         ← içerik + üreteç. Yayınlanmaz.
│   ├── content.json     tek gerçek kaynak: sitedeki her metin, her rakam
│   ├── build.py         content.json → site/
│   ├── check.py         üretilen HTML'i denetler
│   └── assets/          CSS, JS, og görseli (build sırasında kopyalanır)
└── README.md
```

## Metni değiştirmek

Sayfaların HTML'ini **elle düzenleme.** Her metin `_source/content.json`
içinde bir kere yazılı; sayfalar, `sitemap.xml` ve `llms.txt` hep oradan
üretiliyor. Bir başlığı iki yerde tutmadığın sürece iki yerde farklılaşamaz.

```bash
cd "_source"
python3 build.py     # site/ klasörünü yeniden üretir
python3 check.py     # üretilen HTML'i denetler, hata varsa sıfırdan farklı kod döner
```

`build.py` bir meta description 160 karakteri geçerse **derlemeyi durdurur** —
Google orada kesiyor. `check.py` ise şunları ölçer: sayfa başına tek `<main>`,
tek canonical, hreflang karşılıklılığı, kırık iç link, geçersiz JSON-LD,
etiketsiz `<svg>`, sitemap ile sayfaların uyuşması, `llms.txt`'in
`content.json`'dan sapması ve her renk çiftinin WCAG kontrast oranı.

Not: bu klasörde dosya silme izni yok, o yüzden `build.py` `site/` klasörünü
silip yeniden kurmuyor, üzerine yazıyor. Bir sayfayı yeniden adlandırırsan
eski dosya kalır — `build.py` bunu "WARNING" olarak listeler, elle silersin.

## Yayınlama

`site/` klasörünü olduğu gibi Netlify, Cloudflare Pages ya da Vercel'e
sürükle. `_redirects` (Netlify/Cloudflare) ve `vercel.json` (Vercel) içeride;
temiz URL'ler ve `.html` → uzantısız yönlendirmeler zaten tanımlı.

Yayına almadan önce yapılması gerekenler:

- Search Console'da domain sahipliğini **geçiş öncesi** doğrula.
- Yayına aldıktan sonra `https://gercekgrowth.com/sitemap.xml` adresini gönder.

## ⚠ Geçiş öncesi: taşınmamış 11 URL

Bu build kapsam gereği 4 sayfa içeriyor (ana sayfa, outbound-audit, tools,
iletişim) — her biri iki dilde. Canlı sitede indekslenmiş **11 URL bu klasörde
yok.** `site/` klasörünü olduğu gibi domain'in üzerine alırsan bu adresler
404 döner ve sıralamaları biter:

```
/tools/lead-calculator
/tools/email-auth-checker
/tools/automation-builder
/resources/email-deliverability-checklist
/blog/hubspot-setup-for-b2b-sales-teams
/blog/hubspot-for-outbound-sales
/blog/how-to-build-an-sdr-team
/blog/sdr-team-best-practices
/blog/healthy-cold-email-campaign
/blog/dmarc-spf-dkim-setup-for-email-campaigns
/blog/b2b-email-deliverability-checklist
```

Aynı liste `site/_redirects` dosyasının sonunda yorum satırı olarak duruyor.
İki seçenek: ya bu sayfaları da yeni tasarıma taşırız, ya da yeni siteyi
mevcut sitenin yanına kurup bu yolları eski sürüme bırakırız. Karar senin;
ikisini de yapabilirim.

`/tools` sayfasındaki dört kart şu an **canlı sitedeki** adreslere gidiyor —
yani bugün çalışıyorlar, geçişten sonra ancak o sayfalar taşınırsa çalışırlar.

## Bilinçli olarak yapılmayanlar

- **İletişim formu yok.** Statik sitede form için üçüncü parti servis gerekir;
  yapılandırılmamış bir form sessizce çalışmaz ve bunu kimse fark etmez.
  Yerine Calendly, e-posta ve LinkedIn kartları var. Form istersen Netlify
  Forms veya Formspree ile bağlarım.
- **Fiyat yazmıyor.** Canlı sitede de yazmıyor; uydurmadım.
- **Müşteri logosu / referans yok.** Yazılı izin almadan konulmaz.

## Kontrol etmen gereken iki şey

1. `content.json` içindeki `stats` bölümünde stack sayısı **23** olarak
   geçiyor ve bu rakam listelenen araçlardan otomatik hesaplanıyor. Canlı
   sitende "50+ tool" yazıyor ama görünen liste 23. Gerçekten 50+ ise
   `toolstack` listesine eksik araçları ekle — rakam kendiliğinden güncellenir.
2. Ana sayfadaki "Open to GTM Engineering, Growth Ops, RevOps and outbound
   systems work — consulting or full-time." satırı canlı siteden geldi. Bir
   danışmanlık sitesinde iş arama sinyali olarak da okunabilir; kalsın mı,
   çıksın mı senin kararın (`content.json` → `about.en_open` / `about.tr_open`).

## Adding a video

Videos live in the `videos` list in `_source/content.json`. With the list empty
nothing video-related is built: no page, no nav item, no home section.

```json
{
  "slug": "apollo-review",
  "youtube_id": "<the 11-character id>",
  "publishedAt": "2026-12-15",
  "duration": "PT12M30S",
  "lang": "tr",
  "tools": [{"name": "Apollo", "url": "https://www.apollo.io"}],
  "chapters": [{"t": 0, "en": "What it is", "tr": "Ne işe yarıyor"}],
  "en": {"title": "...", "description": "...", "summary": ["..."], "verdict": "..."},
  "tr": {"title": "...", "description": "...", "summary": ["..."], "verdict": "..."}
}
```

Each entry gets a watch page in both languages (`/videos/<slug>`), a card on
`/videos` and on the home page, `VideoObject` and `Clip` structured data, a
video entry in `sitemap.xml` and a line in `llms.txt`. Titles stay under 60
characters and descriptions under 160. Write the summary and the verdict as
real text: that text, not the video, is what search and AI answer engines read.
Set `site.youtube_channel` once the channel exists.
