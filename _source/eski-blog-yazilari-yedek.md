# gercekgrowth.com — eski blog yazıları yedeği

27 Ağustos 2026'da canlı siteden çekildi. Kaynak kod elde olmadığı için içerik
yayımlanmış sayfalardan alınmıştır. Eski Netlify sitesi silinmeden önceki yedek.

Yedi URL:

1. /blog/b2b-email-deliverability-checklist
2. /blog/dmarc-spf-dkim-setup-for-email-campaigns
3. /blog/healthy-cold-email-campaign
4. /blog/how-to-build-an-sdr-team
5. /blog/sdr-team-best-practices
6. /blog/hubspot-setup-for-b2b-sales-teams
7. /blog/hubspot-for-outbound-sales

---

## 1. B2B Email Deliverability Checklist
`/blog/b2b-email-deliverability-checklist` — Mayıs 2026

Giriş: Deliverability, e-posta göndermekle inbox'a ulaşmak arasındaki fark. B2B'de
cold outreach, nurture, newsletter, satış takibi ve müşteri iletişimini etkiler.
Zarar görmüş domain itibarı, kaliteli e-postaların bile filtrelenmesine yol açar.

1. **Gönderim domain'lerini teyit et** — ana domain, satış outreach domain'leri,
   pazarlama subdomain'leri, transactional, destek, tracking. İzleyemediğin
   domain'den gönderme.
2. **SPF** — tek SPF kaydı, tüm meşru araçlar dahil, eskiyenler çıkarılmış,
   10 DNS lookup sınırı, test e-postasında SPF pass.
3. **DKIM** — Google Workspace/M365, HubSpot/pazarlama platformu, satış engagement
   aracı, transactional araç için etkin; mümkünse 2048-bit anahtar; test'te pass.
4. **DMARC** — kayıt yayımlanmış, p=none ile başla, rua adresi, SPF veya DKIM
   hizalaması, raporların düzenli incelenmesi, zamanla sıkılaştırma.
5. **Gmail ve Yahoo gereksinimleri** — tüm göndericiler için SPF veya DKIM, spam
   şikâyeti %0,10 altında, toplu gönderimde tek tıkla çıkış, görünür opt-out,
   DNS kayıtlarının doğrulanması.
6. **Liste doğrulama** — göndermeden önce doğrula, mükerrerleri temizle, role-based
   adresleri gözden geçir, çıkanları ve bounce'ları suppress et, olumsuz cevapları
   suppress et, eski kayıtları yeniden doğrula.
7. **İçerik** — net gönderici kimliği, yanıltıcı "Re:"/"Fwd:" yok, cold'da kısa
   gövde, az link, ağır görsel yok, tek net CTA.
8. **Gönderim hacmi** — yeni inbox'ta ölçülü başla, kademeli artır, ani sıçrama yok,
   bounce ve şikâyet oranını izle, itibar düşerse durdur.
9. **İzleme** — Google Postmaster Tools, DMARC raporları, bounce/şikâyet/çıkış
   oranları, haftalık domain itibarı, sorunlu kampanyayı hızla durdur.
10. **İş sonucu takibi** — inbox'a ulaşmak amaç değil. Olumlu cevap, ayarlanan ve
    gerçekleşen toplantı, nitelikli fırsat, pipeline değeri, kapanan gelir, kayıp
    sebebi ölçülür.

SSS: Deliverability nedir / iyi spam şikâyet oranı nedir (Google %0,10 altı ve
%0,30'a ulaşmama, Yahoo %0,3 altı) / HubSpot deliverability'ye yardım eder mi
(kampanya, kontak, suppression, çıkış ve raporlamayı yönetir; DNS kimlik doğrulama
ve liste kalitesi ayrıca yönetilir).

---

## 2. DMARC, SPF, and DKIM Setup for Email Campaigns
`/blog/dmarc-spf-dkim-setup-for-email-campaigns`

Giriş: Kampanya performansı düşükse sebep mesaj değil kimlik doğrulama olabilir.
SPF, DKIM ve DMARC, inbox sağlayıcılarının e-postanın meşru olduğunu doğrulamasını
sağlar.

- **Neden önemli** — sağlayıcılar "bu e-posta gerçekten bu domain'den gelebilir mi"
  sorusunu soruyor. B2B için deliverability, gönderici itibarı, domain güvenliği,
  kampanya sonucu ve büyük sağlayıcıların gereksinimlerine uyum etkileniyor.
- **SPF nedir** — domain adına hangi sunucuların gönderebileceğini listeleyen DNS
  kaydı. SPF tek başına yeterli değil. Kurallar: domain başına tek kayıt, tüm meşru
  servisler dahil, eskiler çıkarılmış, 10 DNS lookup tavanı.
- **DKIM nedir** — giden e-postaya dijital imza ekler; alıcı yetkiyi doğrular ve
  değişikliği tespit eder. Mümkünse 2048-bit anahtar.
- **DMARC nedir** — SPF ve DKIM ile birlikte çalışır, başarısızlıkta ne yapılacağını
  söyler ve domain sahibine rapor verir. Üç seviye: sadece izleme, karantina, red.
  Çoğu kurum izlemeyle başlıyor.
- **Domain hizalaması** — görünen gönderici domain'i ile SPF/DKIM'in doğruladığı
  domain'in eşleşmesi.
- **Kurulum (5 adım)** — tüm gönderim platformlarını çıkar, SPF kaydını dikkatle
  birleştir, her serviste DKIM'i aç, DMARC'ı izlemeyle yayımla, e-posta başlıkları
  ve DNS araçlarıyla test et.
- **Yaygın hatalar (9 madde)** — mükerrer SPF kaydı, unutulmuş eski araçlar, kapalı
  DKIM, erken DMARC zorlaması, göz ardı edilen engagement metrikleri ve diğerleri.
- SSS: gerekli mi / hangi politikayla başlanmalı / inbox garantisi verir mi.

---

## 3. What a Healthy Cold Email Campaign Looks Like
`/blog/healthy-cold-email-campaign`

Giriş: Sağlıklı bir cold email kampanyası metinle başlamaz. Kitle seçimi, teklif
kalitesi, altyapı ve takip sistemi önce gelir. Cold email'i hacim oyunu gibi görmek
domain itibarını bozar ve düşük kaliteli lead üretir.

- **"Sağlıklı" ne demek** — doğru kişiye ulaşmak, cevap vermek için gerçek bir sebep
  sunmak, gönderici itibarını korumak, sadece cevap değil anlamlı konuşma üretmek.
  Yani mesajı iyileştirilmiş spam değil, disiplinli bir outbound sistemi.
- **Spesifik ICP ile başla** — sektör, şirket büyüklüğü, coğrafya, alıcı rolleri, iş
  problemleri, zamanlama sinyalleri, hariç tutulacak account'lar, mevcut yazılımlar.
  Örnek: "yakın zamanda SDR işe almış ve HubSpot outbound workflow'una ihtiyaç duyan
  B2B şirketleri" gibi dar bir tanım.
- **Kampanyayı gerçek bir iş problemi etrafında kur** — tek bir acil sorun seç:
  düşük performanslı rep toplantıları, dağınık CRM verisi, kötü deliverability,
  belirsiz lead attribution.
- **Temiz ve doğrulanmış veri** — şirket-prospect uyumu, doğru alıcı, doğrulanmış
  e-posta, güncel unvan, aktif şirket, önceki opt-out geçmişi, mevcut satış sahipliği.
- **Teknik temel** — SPF, DKIM, DMARC, ısınmış gönderim domain'i itibarı, doğru
  yapılandırılmış hesaplar, çalışan unsubscribe, aktif bounce yönetimi.
- **İnsan gibi ve alakalı yaz** — alakalı gözlem, problem tespiti, kısa değer önerisi,
  güvenilirlik kanıtı, net CTA.
- **Takip faydalı olsun** — farklı bakış açısı, kısa vaka, alakalı metrik, pratik araç,
  yaygın hata veya doğrudan soru. "Bumping this to your inbox" tarzı suçlayıcı takip
  kullanma.
- **Açılmadan fazlasını takip et** — açılma verisi gizlilik korumaları yüzünden
  güvenilmez. Deliverability, bounce, olumlu ve olumsuz cevap, çıkış oranı, ayarlanan
  ve gerçekleşen toplantı, nitelikli prospect, pipeline ve kapanan gelir.
- **Ne zaman durdurulur** — bounce artışı, spam şikâyeti, cevap kalitesinin düşmesi,
  alaka şikâyetleri, toplantıların dönüşmemesi, domain itibarının bozulması.
- SSS: cold email hâlâ işe yarıyor mu / neden spam'e düşüyor / CRM'e bağlanmalı mı.

---

## 4. How To Build an SDR Team for B2B Growth
`/blog/how-to-build-an-sdr-team`

Giriş: SDR ekibi öngörülebilir pipeline, yeni pazara giriş, mesaj testi ve AE'lere
daha nitelikli konuşma sağlar. Ama e-posta atıp telefon açan insan işe almaktan
fazlasını gerektirir: tanımlı ICP, doğru veri, güçlü mesaj, CRM süreci, koçluk,
raporlama ve temiz handoff.

1. **Hazır olduğunu teyit et** — net hedef pazar, spesifik teklif, doğrulanmış alıcı,
   en az bir tekrarlanabilir segment, nitelikli toplantıyı kapatabilen satış süreci,
   temel CRM, yönetim kapasitesi. Kurucular nitelikli konuşmadan deal kapatamıyorsa
   SDR bunu çözmez.
2. **ICP tanımla** — sektör, şirket büyüklüğü, coğrafya, gelir aralığı, iş modeli,
   tech stack, işe alım sinyalleri, büyüme aşaması, mevcut sorunlar, satın alma
   tetikleyicileri.
3. **SDR modelini seç** — inbound (form, içerik, reklam, webinar, referans, etkinlik),
   outbound (cold email, cold call, LinkedIn, account araştırması), hibrit.
4. **Koçlanabilirlik ve disiplin için işe al** — güçlü yazılı iletişim, araştırma
   becerisi, koçlanabilirlik, redde dayanıklılık, detay dikkati, iş problemlerine
   merak, sürece uyum.
5. **SDR playbook'u kur** — ICP, persona, account araştırma süreci, qualification
   kriterleri, mesaj çerçeveleri, e-posta örnekleri, çağrı açılışları, itiraz
   karşılama, takip kuralları, CRM güncelleme kuralları, toplantı ayarlama, handoff,
   KPI'lar.
6. **Tech stack** — CRM, sales engagement/sequence aracı, e-posta ve takvim bağlantısı,
   prospecting veri kaynağı, e-posta doğrulama, çağrı takibi, raporlama paneli.
   HubSpot öneriliyor çünkü pipeline, sequence, toplantı, task, sahiplik, raporlama ve
   pazarlama bağlamını tek yerde topluyor.
7. **Cadence kur** — Gün 1 kişiselleştirilmiş e-posta, Gün 2 arama, Gün 4 kanıtlı takip
   e-postası, Gün 7 LinkedIn görüntüleme/bağlantı, Gün 10 arama ve sesli mesaj,
   Gün 14 değer odaklı son e-posta. Her temas yeni değer taşımalı.
8. **Qualification kuralları** — şirket uyumu, persona uyumu, acı/ihtiyaç, zamanlama,
   mevcut süreç, karar yolu, aciliyet sinyali, sonraki adım.
9. **SDR-AE handoff** — isim ve unvan, şirket bağlamı, acı noktası, outreach
   tetikleyicisi, notlar, dile getirilen itirazlar, qualification özeti, toplantı
   hedefi, önerilen sonraki adım. Alıcı, SDR'a anlattığını tekrar anlatmak zorunda
   kalmamalı.
10. **Doğru KPI'larla yönet** — eklenen hedef account, gönderilen e-posta, yapılan
    arama, olumlu cevap, ayarlanan ve gerçekleşen toplantı, no-show oranı, oluşan
    nitelikli fırsat, oluşan pipeline, etkilenen kapanan gelir. Çok toplantı az fırsat
    varsa sorun hedefleme, qualification ya da mesajdır.
- SSS: ne zaman SDR ekibi kurulur / kaç SDR ile başlanır (çoğu şirket 1-2) / SDR
  satışa mı pazarlamaya mı bağlanır (genelde satış, pazarlamayla yakın çalışarak).

---

## 5. SDR Team Best Practices for B2B Pipeline
`/blog/sdr-team-best-practices`

Giriş: SDR başarısı yalnızca aktivite hacmiyle ölçülmez; ölçü nitelikli pipeline.
Çerçeve hassas hedefleme, alaka ve handoff kalitesi üzerine kuruluyor.

1. **Dar ICP ile başla** — şirket tipi, sektör, büyüklük, coğrafya, büyüme aşaması,
   tech stack, acı noktaları, satın alma tetikleyicileri, karar vericiler ve özellikle
   hariç tutma kriterleri.
2. **Statik liste değil, satın alma tetikleyicisi kullan** — gelir departmanına işe
   alım, yatırım turu, ürün lansmanı, araç değişimi, pazar genişlemesi.
3. **Teklifi spesifik yap** — "şirketlerin büyümesine yardım ediyorum" zayıf; kime,
   hangi problemi, hangi ölçülebilir sonuçla çözdüğün net olmalı.
4. **Alakaya göre kişiselleştir** — gözlemlenebilir sinyali iş problemine bağla,
   genel iltifat değil.
5. **Çok kanallı cadence** — e-posta, telefon, LinkedIn, sesli mesaj, takip task'ı.
   Her temas yeni değer taşımalı.
6. **CRM disiplini** — kontak durumu, şirket durumu, lead kaynağı, aktivite zaman
   damgaları, sonraki adım, toplantı sonucu, diskalifiye sebebi, sahiplik, handoff
   dokümantasyonu.
7. **Nitelikli toplantı tanımı** — doğru şirket profili, doğru persona, alakalı iş
   acısı, görüşme için net sebep, teyit edilmiş toplantı detayları, AE için notlar.
8. **SDR-AE handoff'unu iyileştir** — prospect'in toplantıyı neden kabul ettiği,
   dile getirilen acılar, tetikleyici, itirazlar, alıcının hedefi.
9. **Gerçek örneklerle koçluk** — e-postalar, çağrı kayıtları, cevap kalıpları,
   itirazlar ve sonuçlar üzerinden. Motivasyon değil teşhis.
10. **Pipeline kalitesini takip et** — olumlu cevap oranı, toplantı ayarlama oranı,
    katılım oranı, no-show, fırsat oluşturma oranı, oluşan pipeline, etkilenen gelir,
    kayıp analizi. Yüksek aktiviteye rağmen düşük pipeline, süreçte darboğaz demek.
- SSS: en önemli best practice'ler / SDR nasıl ölçülür / neden kötü toplantı ayarlanır
  (zayıf hedefleme, belirsiz qualification, hacim baskısı, bozuk geri bildirim döngüsü).

---

## 6. HubSpot Setup for B2B Sales Teams
`/blog/hubspot-setup-for-b2b-sales-teams`

Giriş: HubSpot kurulumu gerçek satış sürecine göre yapılmalı. Kontak import edip deal
aşaması açmak yeterli değil. Lead giriş mekanizması, SDR akışı, AE süreci, yönetici
raporlaması ve veri bakımı ele alınmalı.

- **Neden HubSpot** — CRM verisi, satış aktiviteleri, e-posta sequence'leri, toplantı,
  deal, task, otomasyon ve raporlamayı tek platformda birleştirir. Çok kontaklı, uzun
  döngülü ve pazarlama-SDR-AE-CS arası handoff içeren B2B için değerli.
1. **Önce gelir sürecini tanımla** — lead kaynakları, ICP kriterleri, persona,
   qualification kuralları, lifecycle stage'ler, SDR/AE sorumlulukları, pipeline
   aşamaları, handoff kuralları, raporlama ihtiyaçları.
2. **Net lifecycle stage'ler** — Subscriber, Lead, MQL, SQL, Opportunity, Customer,
   Disqualified. Her aşama objektif kritere bağlı olmalı; SQL "toplantı ayarlandı" ya
   da "fiyat istendi" gibi ölçülebilir sinyal.
3. **Pipeline'ı gerçek alıcı hareketine göre kur** — Meeting Booked, Discovery
   Completed, Qualified Opportunity, Solution Presented, Proposal Sent, Negotiation,
   Closed Won, Closed Lost. Her aşamaya giriş ve çıkış kuralı.
4. **Lead routing ve sahiplik** — hangi lead SDR'a hangisi AE'ye, bölge ataması,
   inbound dağıtımı, lead'in geri dönüşüm zamanlaması.
5. **SDR workflow'ları** — prospecting view'ları, kontak durumu alanları, çağrı ve
   e-posta task kuyrukları, sequence'ler, toplantı linkleri, takip hatırlatmaları,
   olumlu cevap otomasyonları, handoff dokümantasyonu.
6. **Zorunlu CRM alanlarını standartlaştır** — lead kaynağı, ICP uyumu, sektör, şirket
   büyüklüğü, persona, satın alma tetikleyicisi, lifecycle stage, kontak durumu, lead
   sahibi, deal kaynağı, kayıp sebebi, sonraki adım. Zorunlu alanı az tut.
7. **E-posta, takvim ve toplantı linklerini bağla** — aktivite loglamayı otomatikleştir.
8. **Satış dashboard'ları** — kaynağa göre yeni lead, MQL-SQL dönüşümü, SDR toplantı
   sayısı, fırsat oluşturma oranı, oluşan pipeline, aşama dönüşümü, satış döngüsü
   uzunluğu, aylık tahmin, kaynağa göre gelir, kayıp analizi.
9. **CRM hijyen kuralları** — aşama ilerlemeden önce zorunlu alanlar, mükerrer yönetimi,
   sahiplik standartları, kayıp sebebi dokümantasyonu, hareketsizlik uyarıları, geçersiz
   e-posta suppression'ı. Haftalık yönetici incelemesi.
10. **Ekibi "neden" üzerinden eğit** — CRM'in kendi satışlarına faydası, lead
    önceliklendirme, hızlı aktivite loglama, sequence kullanımı, veri kalitesinin prim
    doğruluğu ve tahmin güvenilirliğiyle ilişkisi.
- SSS: HubSpot B2B için iyi mi / önce ne kurulmalı (lifecycle, pipeline aşamaları, lead
  kaynakları, zorunlu alanlar, sahiplik kuralları; otomasyon sonra) / en büyük hata
  (satış süreci tanımlanmadan rastgele alan ve workflow kurmak; CRM işi yansıtmalı,
  icat etmemeli).

---

## 7. HubSpot for Outbound Sales
`/blog/hubspot-for-outbound-sales`

Giriş: Outbound hızla dağınıklaşır. SDR araştırma, e-posta, arama, LinkedIn, toplantı,
not ve deal işlerini birlikte yürütür. Sistem yoksa kontak mükerrerleşir, takipler
kaçar, yönetici görünürlüğü olmaz.

- **Neden HubSpot** — prospecting, sequence, pipeline, toplantı, task, deal yönetimi,
  otomasyon ve raporlama CRM verisine bağlı. Asıl avantaj hacim değil, outbound'u
  ölçülebilir ve yönetilebilir kılmak.
1. **Hedef account listeleri kur** — sektör, büyüklük, bölge, ICP uyumu, satın alma
   sinyalleri, teknolojiler, lifecycle stage, sahiplik ve etkileşim tazeliğine göre
   filtrelenmiş view'lar.
2. **Kontak durumu kuralları** — New, Researching, In Sequence, Contacted, Replied,
   Meeting Booked, No Response, Not a Fit, Do Not Contact. Sadelik şart.
3. **Sequence'leri dikkatli kullan** — persona veya senaryoya göre segmentle, e-postayı
   kısa tut, manuel araştırma adımı koy, arama ve LinkedIn task'ı karıştır, sonuçları
   sequence tipine göre analiz et.
4. **Toplantıları satış sürecine bağla** — toplantı aracı standardı, qualification
   kapısı, handoff öncesi zorunlu alanlar, no-show protokolü, deal oluşturma zamanı.
5. **Deal kuralları** — her cevap deal değildir. Nitelikli account, tamamlanmış
   discovery ve AE kabulü gibi koşullar tanımla.
6. **SDR dashboard'ları** — işlenen account, gönderilen e-posta, arama, olumlu cevap,
   ayarlanan ve gerçekleşen toplantı, no-show, oluşan fırsat, pipeline, etkilenen gelir,
   sequence performansı. Yüksek aktivite düşük kalite varsa hedef artırmak değil koçluk
   gerekir.
7. **Handoff için otomasyon** — toplantı bildirimi, olumlu cevap sonrası task, lifecycle
   güncellemesi, qualification sonrası deal, hareketsizlik bildirimi, cevapsız lead'in
   geri dönüşümü.
8. **Outbound verisini temiz tut** — mükerrer önleme, zorunlu alanlar, kontak ataması,
   geçersiz e-posta, unsubscribe'a saygı, kayıp dokümantasyonu, eski sequence temizliği,
   pasif account yönetimi.
9. **Deliverability'yi outbound raporlamasına bağla** — ölçeklemeden önce SPF, DKIM,
   DMARC, liste doğrulama, bounce izleme ve opt-out uyumu doğrulanmalı.
- SSS: HubSpot outbound için iyi mi / SDR sequence kullanabilir mi / outbound takibi
  neleri içermeli.
