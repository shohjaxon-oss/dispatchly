# LGS Dispatch: Master Qurish va Rivojlantirish Rejasi (Build Spec & Master Plan v2)

**Mahsulot nomi:** LGS Dispatch (AQSh yuk tashuvchi BPO dispetcher jamoalarining AI ish stoli)  
**Versiya:** v2.0 Production-Ready · **Sana:** 2026-yil 24-noyabr  
**Asosiy maqsad:** O'zbekistondagi va xalqaro BPO logistika ofislarida kechki smenada (17:00–03:00 EST) ishlovchi dispetcherlarning yuk qidirish, brokerlar bilan kelishuv (negotiation), FMCSA tekshiruvi, haydovchilar bilan Telegram aloqasi va supervayzer sifat nazoratini to'liq avtomatlashtirish.

---

## 1. Loyihaning Arxitekturasi va Tanlangan Stek

| Qatlam | Tanlov | Afzalligi va Xavfsizlik Asosi |
|---|---|---|
| **Frontend** | React 18 + TypeScript + Vite | Yuqori tezlik, qat'iy tiplar, tezkor yuklanish |
| **Dizayn Tizimi** | Tailwind CSS v3.4 (Strict Core Monochrome) | `corePlugins` orqali `boxShadow`, `ringWidth`, `scale` butunlay o'chirilgan |
| **Ranglar Palitrasi** | Slate Monochrome (#0F172A, #1E293B, #F8FAFC, #F1F5F9, #E2E8F0, #334155, #64748B) | Minimalizm, ko'z toliqmasligi, kechki smena uchun past charchoq |
| **Komponentlar Qoidasi** | Shadcn-ui prinsiplari + majburiy `py-2.5` | Barcha `button`, `input`, `select`, `textarea` elementlari uchun `py-2.5` standartlashtirilgan |
| **Ma'lumotlar Qatlami** | Gibrid: Supabase (Postgres + RLS) + LGS Reactive Local DB | Supabase bo'lmaganda yoki oflayn rejimda uzluksiz ishlaydi |
| **Xavfsizlik** | Row Level Security (RLS) + Tenant Isolation | Har bir so'rovda `organization_id` majburiy, audit trail har bir harakatda |
| **AI / NLP Ingest** | Detallashtirilgan LLM parser + Regex Fallback | Broker emaillari, OCR skrinshotlar va ovozli xabarlarni ishonch darajasi (confidence) bilan ajratish |
| **Broker Tekshiruvi** | FMCSA DOT/MC Registry + BMC-84 Bond tekshiruv moduli | Qalloblik, soxta brokerlar va double-brokering xavflarini erta aniqlash |
| **Haydovchi Kanali** | Rasmiy Telegram Bot API + Simulyator | Haydovchi uchun uz/ru, dispetcher uchun en tarjima |

---

## 2. Dizayn Qoidalari va Guardrail Mezonlari

1. **Monoxrom Neytral Palitra:**
   - `#0F172A` (Ink / Slate 900): Asosiy sarlavhalar, matnlar, qora boshqaruv tugmalari.
   - `#1E293B` (Ink Hover / Slate 800): Tugmalar va interaktiv elementlarning hover holati.
   - `#F8FAFC` (Background / Slate 50): Barcha sahifalar foni.
   - `#F1F5F9` (Surface / Slate 100): Kartochkalar, bloklar va ichki panellar foni.
   - `#E2E8F0` (Line / Border / Slate 200): Bo'limlar, jadvallar va kartochkalar chegarasi.
   - `#334155` (Text-2 / Slate 700): Ikkilamchi muhim matnlar.
   - `#64748B` (Muted / Slate 500): Yordamchi yozuvlar, sanalar va placeholderlar.
   - `#FFFFFF` (Card highlight): Kartochkalar ichki kontrastli foni.
2. **Qat'iy taqiqlar:**
   - **NO box-shadow / shadow-*:** Birorta ham soya ishlatilmaydi.
   - **NO scale-*:** Zoom yoki scale animatsiyalari taqiqlangan.
   - **NO ring-*:** Ko'k yoki rangli fokus halqalari yo'q (aniq `border-ink` chegarasi ishlatiladi).
   - **NO random colors:** Qizil/yashil/sariq o'rniga monoxrom konturlar, qora nishonlar va piktogrammalar ishlatiladi.
3. **Majburiy padding:**
   - Har bir tugma (`button`) va input (`input`, `textarea`, `select`) maydoni `py-2.5` paddingiga ega bo'lishi shart.
4. **Tekshiruv skripti:**
   - `npm run guard` skripti orqali loyihaning barcha fayllari avtomatik tekshiriladi.

---

## 3. Loyihani To'liq Yakunlash Qadamlari (Steps Checklist)

### 1-qadam: Loyiha Praporsiyalari va Bog'liqliklar (Bajarildi)
- [x] Node.js, Vite, React 18, TypeScript, Tailwind CSS o'rnatilishi.
- [x] `@rollup/wasm-node` yordamida har qanday OT cheklovlariga chidamli build jarayoni.
- [x] `lucide-react` piktogrammalar to'plami.

### 2-qadam: Dizayn Tizimi va Guardrail Konfiguratsiyasi (Bajarildi)
- [x] `tailwind.config.js` da `boxShadow`, `ringWidth`, `scale` o'chirildi.
- [x] `src/index.css` da monoxrom silliq skelton (`animate-skeleton`) va scrollbar sozlandi.
- [x] `scripts/guard.js` avtomatik guardrail tekshiruv skripti integratsiya qilindi.

### 3-qadam: Xavfsiz Data Qatlami va Backend Dvigateli (Bajarildi)
- [x] `src/lib/types.ts`: Organization, CarrierClient, Driver, Broker, Load, LoadEvent modellari.
- [x] `src/lib/supabase.ts`: Supabase klientiga chidamli ulanish va placeholder muhofazasi.
- [x] `src/lib/dataService.ts`: BPO tenant izolyatsiyasi, reaktiv hodisalar, doimiy saqlash (local persistence) va audit jurnali.
- [x] `supabase/migrations/20261124100514_create_yolbars_console_tables.sql`: Postgres SQL sxemasi va RLS siyosatlari.

### 4-qadam: F1 - Yuk Kartochkasi (Load Copilot) (Bajarildi)
- [x] `src/lib/aiParser.ts`: Broker emaili, OCR matni yoki ovozli yozuvdan yuk ma'lumotlarini ajratib olish (Origin, Dest, Dates, Equipment, Weight, Rate).
- [x] Har bir maydon bo'yicha ishonch darajasi (Confidence score) va manba matn parchalari (Source spans).
- [x] `src/lib/fmcsa.ts`: FMCSA DOT/MC tekshiruvi (Faol litsenziya, $75,000 BMC-84 surety bond, xavfsizlik reytingi, double-brokering ogohlantirishlari).
- [x] `src/lib/calculator.ts`: Masofa, deadhead, yoqilg'i sarfi ($3.85/gal), pullik yo'llar, sof daromad va 90 kunlik bozor o'rtachasiga nisbatan tavsiya.
- [x] Kontekstli inglizcha javob qoralamalari (Qarshi taklif, aniqlashtirish, tasdiqlash) va dispetcher tasdig'i ("Approve & Send").

### 5-qadam: F2 - Haydovchi Aloqasi va Telegram Simulyatori (Bajarildi)
- [x] Haydovchi uchun o'zbek/rus tilidagi boshqaruv tugmalari (Qabul qildim, Yuklab oldim, Yo'ldaman, Yetib keldim, Tushirildi, Muammo).
- [x] Yuklash (BOL) va topshirish (POD) hujjatlari rasmlarini yuborish va ko'rish oynasi.
- [x] Haydovchi harakati bo'yicha broker uchun inglizcha avtomatik Check-Call yangilanish xati generatori.
- [x] Dispetcherdan to'g'ridan-to'g'ri xabar jo'natish.

### 6-qadam: F3 - Supervayzer Konsoli va Smena Tahlili (Bajarildi)
- [x] Real vaqtli smena nazorati: Faol yuklar, kechikkan yuklar, javobsiz xabarlar (>30 daq), xavfli brokerlar ogohlantirishi.
- [x] Dispetcherlar jadvali: yuklar soni, o'rtacha javob vaqti, AI qoralamani tasdiqlash foizi, sifat bayroqlari.
- [x] Ko'p mijozli boshqaruv: Tashuvchi mijozlar (MC#) bo'yicha yuklarni saralash.
- [x] Smena yakuniy hisoboti generatori (TXT / Print formatida eksport).

### 7-qadam: Yangi Yuk Kiritish Modali (NewLoadModal) (Bajarildi)
- [x] Broker xabarini nusxalab joylashtirish (Paste / Email / OCR / Voice).
- [x] 1-klikda namuna broker xabarlarini tanlash.
- [x] AI bilan avtomatik maydonlarni ajratish va ishonch darajasini tekshirib kartochkaga saqlash.

### 8-qadam: Ko'p Tillilik va Foydalanuvchi Tajribasi (Bajarildi)
- [x] `src/lib/i18n.ts`: O'zbekcha (uz), Ruscha (ru) va Inglizcha (en) to'liq interfeys.
- [x] Global qidiruv (Ctrl+K orqali yuk, shahar, broker yoki MC# bo'yicha lahzali filtr).

### 9-qadam: Sifat Nazorati va Ishga Tushirish (Bajarildi)
- [x] `npm run lint` — 0 xato.
- [x] `npm run guard` — barcha dizayn guardrail qoidalari tasdiqlandi.
- [x] `npm run build` — 100% muvaffaqiyatli ishlab chiqarish paketi yaratildi.

---

## 4. Ishga Tushirish va Testlash Buyruqlari

### Ishlab chiqish serverini yoqish (Dev Server):
```bash
npm run dev
```

### Dizayn qoidalarini tekshirish (Design Guard):
```bash
npm run guard
```

### Kod sifatini tekshirish (Lint):
```bash
npm run lint
```

### Ishlab chiqarish paketini yig'ish (Production Build):
```bash
npm run build
```

---

## 5. Xulosa va Keyingi Bosqichlar (v2.5 & v3.0)

1. **DAT / Truckstop Emaillari Integratsiyasi:** Dispetcherning pochta qutisi (Gmail / Outlook) ga kelgan broker rate con xabarlarini webhook orqali avtomatik tahlil qilish.
2. **Telegram Webhook (Supabase Edge Function):** Haqiqiy haydovchilar bilan jonli Telegram Bot API orqali ikki tomonlama avtomatlashgan aloqa.
3. **TMS & Faktoring Hamkorliklari:** BPO orqali bajarilgan yuklarning hisob-fakturalarini (invoices) avtomatik shakllantirish va faktoring kompaniyalariga uzatish.
