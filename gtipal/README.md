# Gtipal — TR-EU / EU-TR Gümrük Asistanı

## Bu ne yapar
1. Kullanıcı ürün fotoğrafı yükler (birden fazla açı desteklenir).
2. Sistem fotoğrafları çapraz değerlendirip ürünü tanımlar (`/upload/product-images`).
3. GTİP sınıflandırması için netleştirici sorular üretir (`/qa/clarify`).
4. Kullanıcı TR→EU veya EU→TR yönünü seçer.
5. Depolanmış resmi mevzuat/tarife belgelerinden **sadece eşleşen** bilgiyle
   cevap üretir (`/rag/query`) — eşleşme yoksa uydurmaz, açıkça belirtir.
6. Döviz çevirici (`/currency/convert`).
7. Gümrük müşaviri / fuar / lojistik / seyahat yönlendirme uç noktaları
   (şu an entegrasyon noktası olarak duruyor — gerçek veri kaynağı
   bağlanınca aktif olur, bkz. `app/routers/services_directory.py`).

## Codespaces'te çalıştırma
1. Bu repoyu GitHub'a push et.
2. GitHub'da **Code → Codespaces → Create codespace on main**.
3. Codespace açılınca `.devcontainer/setup.sh` otomatik çalışır ve
   bağımlılıkları kurar, `.env` dosyasını oluşturur.
4. `.env` dosyasını aç, `ANTHROPIC_API_KEY` değerini gir
   (Codespaces Secrets'a da eklenebilir: repo Settings → Secrets →
   Codespaces → `ANTHROPIC_API_KEY`).
5. Terminalde:
   ```bash
   bash run.sh
   ```
6. **Ports** sekmesinden 8000 (API) ve 5173 (Web) portlarını **Public**
   yap veya önizlemeyi aç.

## Gerçek mevzuat/tarife verisini yükleme (KRİTİK)
Sistem hiçbir tarife numarası veya vergi oranını uydurmaz. Gerçek cevap
alabilmek için resmi kaynaklardan indirdiğin belgeleri şuraya koy:

```
backend/app/data/tariff_docs/
```

Desteklenen formatlar: `.pdf`, `.txt`, `.md`

Sonra vektör veritabanına yükle:
```bash
cd backend
source .venv/bin/activate
python -m app.services.ingest_service
```

Önerilen resmi kaynaklar:
- Türkiye: Ticaret Bakanlığı — Türk Gümrük Tarife Cetveli
- AB: TARIC (Integrated Tariff of the European Union)
- İlgili mevzuat, KDV/ÖTV oranları, gerekli belge/sertifika listeleri

## Mimari — halüsinasyon önleme katmanı
`app/services/rag_service.py` ve `app/routers/rag.py` şu akışı zorunlu kılar:
- Vektör aramasında benzerlik skoru `RAG_MIN_SIMILARITY` (varsayılan 0.55)
  altındaysa LLM'e hiç gidilmez, kullanıcıya "veri yok" denir.
- Eşik üstündeyse LLM'e SADECE eşleşen metin parçaları bağlam olarak verilir
  ve sistem promptu "sadece bu bağlamdan cevap ver, uydurma" der.
- Her cevap, kullanılan kaynak belge + benzerlik skoru ile birlikte döner.
- Cevabın sonunda her zaman "gümrük müşavirine teyit ettirin" uyarısı olur.

Bu, riski mimari olarak azaltır ama **%100 garanti değildir** — hiçbir LLM
sistemi bunu veremez. Üretim ortamına geçmeden önce hukuki/uyum ekibinin
onayı ve gümrük müşaviri doğrulama katmanı önerilir.

## Klasör yapısı
```
gtipal/
├── .devcontainer/          # Codespaces otomatik kurulum
├── backend/
│   └── app/
│       ├── main.py         # FastAPI giriş noktası
│       ├── config.py       # Ortam değişkenleri
mi│       ├── routers/        # API uç noktaları
│       ├── services/       # İş mantığı (RAG, görüntü, LLM, döviz)
│       └── data/
│           ├── tariff_docs/   # ← resmi belgeleri buraya koy
│           ├── vectorstore/   # otomatik oluşur (chroma db)
│           └── uploads/       # kullanıcı fotoğrafları
├── frontend/
│   └── index.html          # tek dosyalık web arayüzü
└── run.sh                  # backend + frontend'i birlikte başlatır
```

## Sırada ne var
- [ ] Gerçek gümrük müşaviri veritabanı/partner API entegrasyonu
- [ ] Fuar takvimi API entegrasyonu
- [ ] Uçuş/otel partner API entegrasyonu (Amadeus, Booking vb.)
- [ ] Kullanıcı hesabı / oturum kalıcılığı (şu an session_id geçici)
- [ ] Gerçek tarife/mevzuat verisinin yüklenmesi ve doğrulanması
- [ ] Prod dağıtımı için CORS/güvenlik sıkılaştırması
