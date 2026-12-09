# DESIGN.md — SpiralNovel (Webnovel Publishing Platform)

> **"สำหรับผม spiral คือวังวนที่กักขังไม่ให้เราไปต่อ แต่ในขณะเดียวกันมันก็เป็นดั่งหัวสว่านที่จะทะลวงทุกอุปสรรคและพาเราไปสู่พรุ่งนี้ ขึ้นอยู่กับว่าคุณจะมีความกล้าพอที่จะเผชิญหน้ากับปัญหาเพื่อเปลี่ยน 'วังวน' ให้กลายเป็น 'สว่าน' ที่จะทะลวงไปสู่วันพรุ่งได้หรือเปล่า"**

เอกสารนี้กำหนด **หน้าตา** ของเว็บเท่านั้น ส่วน **พฤติกรรม** (ฟีเจอร์ ปุ่มทำอะไร หน้าไหนมีอะไร) ยึดตาม `PRD.md` / `ROADMAP.md` / `API_SPEC.md` และกฎโค้ดยึดตาม `CLAUDE.md` ถ้าเอกสารนี้ขัดกับไฟล์เหล่านั้น ให้ถือไฟล์เหล่านั้นเป็นหลัก

| ยึดตาม | เรื่อง |
|---|---|
| `CLAUDE.md` §3 Frontend | Tailwind 4 + `@theme` ใน `src/index.css` ไฟล์เดียว, semantic tokens เท่านั้น (TC-G-05), ห้าม inline style, mobile-first (req_030) |
| `frontend/nginx.conf` | CSP `'self'` ทั้ง font / style / script / img (รูปภายนอกได้แค่ avatar จาก `lh3.googleusercontent.com`) → ทุก asset ต้อง self-host, ห้าม inline script / style |
| PRD req_006 | Reader toolbar (Previous · Contents · Next) ติดจอตลอด, header ซ่อนเมื่อ scroll ลง |
| PRD req_008 | ส่วนต่างๆ ของหน้า Home |
| PRD req_019 | หน้าสถิติ (กราฟ) — Phase 5 |
| PRD req_025 | ป้าย 18+ และการยืนยัน "I am 18 or older" |
| PRD req_026 + `API_SPEC.md` `Me.theme` | Light + Dark, ค่าเริ่มต้นตาม system theme, guest เก็บในเบราว์เซอร์ / ผู้ใช้ที่ล็อกอินเก็บในบัญชี, ไม่มีธีมกะพริบ |
| PRD req_027 | หน้าอ่านเลือก / คัดลอกข้อความไม่ได้ |
| PRD req_030 | 360 px → desktop, ไม่มี action ที่ต้อง hover |
| PRD req_031 | หน้า Profile (ที่อยู่ของตัวเลือกธีม) |

---

## 1. Brand & Core Philosophy
* **ชื่อเว็บ: SpiralNovel** (ตัดสินใจ 2026-12-09) — เขียนติดกัน S กับ N ตัวใหญ่ ไม่มีเว้นวรรค ใช้ทุกที่ที่แสดงชื่อเว็บ: header, หัวข้อหน้า Home, `<title>`, โลโก้; ในข้อความ alt / `aria-label` ใช้ "SpiralNovel" เหมือนกัน · คำว่า "SPIRAL" ในเอกสารนี้หมายถึงแนวคิดของแบรนด์ (วังวน → สว่าน)
* **Platform Type:** Webnovel Publishing & Reading Platform (แพลตฟอร์มเผยแพร่และอ่านนิยายออนไลน์ ทั้งนิยายแต่งและนิยายแปล)
* **Core Concept:** **"From Vortex to Drill"** (จากวังวนที่กักขัง สู่หัวสว่านที่ทะลวงสู่วันพรุ่งนี้)
* **User Journey Mapping:**
  * **Writer:** เปลี่ยน Writer's Block (The Vortex) ให้เป็นพลังสร้างสรรค์ (The Drill)
  * **Reader:** ดำดิ่งในเรื่องราว (Immersion) และพบจุดหักเห (Breakthrough) ในทุกบท
* **สองธีม หนึ่งแบรนด์** (req_026):
  * **Abyss** (Dark) — ห้วงลึกของวังวน: พื้นน้ำเงินดำ, ทอง = สว่าน, cyan = ประกายไฟ
  * **Dawn** (Light) — แสงหลังทะลวง: พื้นสว่าง, ทองเข้ม (burnt gold) เพื่อให้อ่านออกบนพื้นขาว
  * เมื่อมีครบสองธีม (Phase 5) ค่าเริ่มต้นตาม system theme ของเครื่อง ไม่ได้บังคับ Dark
* **ก่อน Phase 5 ใช้ Abyss เป็นธีมเดียว** (ตัดสินใจ 2026-12-09): ค่า Abyss อยู่ใน `@theme` โดยตรง ยังไม่มี `data-theme`, ตัวเลือกธีม หรือ `theme-init.js` เมื่อทำ req_026 ค่อยเพิ่ม Dawn และการตาม system theme (§7)

---

## 2. Color System

### 2.1 หลักการ
* Component ใช้ **ชื่อ token ตามหน้าที่** ที่มีอยู่แล้วใน `src/index.css` (`bg-surface`, `text-fg-muted`, `border-line`, `bg-brand-600` …) ห้ามใช้ hex หรือสี palette ของ Tailwind ใน JSX
* ธีม = ชุดค่าของ token ชุดเดียวกัน → เปลี่ยนธีมแก้แค่ `index.css` ไม่ต้องแตะ component
* บทบาทสีของ SpiralNovel:
  * **Gold = The Drill → `brand-*`**: ปุ่มหลัก (CTA), ลิงก์, focus ring, ชื่อเว็บใน header (ตรงกับที่ `brand-*` ใช้อยู่แล้วใน `buttonClasses.js`)
  * **Cyan = The Pivot → `accent-*`** (token ใหม่): progress, active state, เส้นขอบตอน hover, เงาเรืองแสง ใช้เพื่อตกแต่ง/แสดงสถานะ ไม่ใช้เป็นสีตัวอักษรเนื้อหา
* ทุกคู่ตัวอักษร/พื้นผ่าน **WCAG AA 4.5:1** ทั้งบน `surface`, `canvas` และ `surface-muted` (แถวที่ hover) ค่าในวงเล็บวัดบน `surface` ยกเว้น `disabled` ซึ่ง WCAG ไม่บังคับ
* เส้นขอบที่บอกขอบเขตของปุ่ม / input (`line-strong`, `danger-300`) ≥ **3:1** บน `surface` ส่วน `line` / `line-soft` เป็นเส้นแบ่งตกแต่ง ไม่ต้องถึง 3:1

### 2.2 Token values

| Token (`--color-…`) | ใช้กับ | Dawn (Light) | Abyss (Dark) |
|---|---|---|---|
| **Backgrounds** | | | |
| `canvas` | พื้นหลังหน้า | `#F8FAFC` | `#080C16` |
| `surface` | card, panel, input, header, bar | `#FFFFFF` | `#0F172A` |
| `surface-muted` | แถวที่ hover, หัวตาราง, input ที่ disabled | `#F1F5F9` | `#1E293B` |
| `surface-strong` | ปุ่มรองที่ hover | `#E2E8F0` | `#283548` |
| `overlay` | หลัง dialog (ใช้กับ `/50`) | `#080C16` | `#000000` |
| **Text** | | | |
| `fg` | หัวข้อ, ชื่อนิยาย | `#0F172A` (17.9) | `#F8FAFC` (17.1) |
| `fg-soft` | ตัวอักษรปุ่มรอง, เนื้อหาบท | `#1E293B` (14.6) | `#E2E8F0` (14.5) |
| `fg-body` | body, label | `#334155` (10.4) | `#CBD5E1` (12.0) |
| `fg-muted` | คำโปรย, ชื่อผู้แต่ง | `#475569` (7.6) | `#94A3B8` (7.0) |
| `fg-subtle` | วันที่, ยอดวิว, hint, placeholder | `#5B6B80` (5.4; 5.0 บน `surface-muted`) | `#8B9AB0` (6.3; 5.1 บน `surface-muted`) |
| `disabled` | ตัวอักษร/ปุ่มที่กดไม่ได้ | `#94A3B8` | `#64748B` |
| **Lines** | | | |
| `line-soft` | เส้นแบ่งใน dialog | `#F1F5F9` | `#1E293B` |
| `line` | ขอบ panel, header, แถว, ขอบปก | `#E2E8F0` | `#283548` |
| `line-strong` | ขอบ input, ปุ่มรอง | `#8391A6` (3.2) | `#5F6E84` (3.4) |
| **Brand — Gold (The Drill)** | | | |
| `brand-50` | พื้นอ่อน (ไฮไลต์, selected) | `#FFF7E6` | `#1F1708` |
| `brand-100` | พื้นอ่อนกว่า, avatar ตัวอักษร, `::selection` | `#FFEBC2` | `#33240A` |
| `brand-600` | ปุ่มหลัก, ลิงก์, focus ring | `#B45309` (5.0) | `#FF9E00` (8.6) |
| `brand-700` | hover ปุ่มหลัก, ชื่อเว็บ, ตัวอักษรบน `brand-50/100` | `#92400E` (7.1; 6.1 บน `brand-100`) | `#FFB333` (10.0; 8.4 บน `brand-100`) |
| `on-brand` | ตัวอักษรบน `brand-600/700` | `#FFFFFF` (5.0) | `#080C16` (9.4) |
| **Accent — Cyan (The Pivot)** *(ใหม่)* | | | |
| `accent-500` | progress, active, ขอบ hover, glow | `#0891B2` (3.7, ไม่ใช่ตัวอักษร) | `#00E5FF` (11.6) |
| **Status** | | | |
| `danger-50` / `-200` / `-300` | พื้น / ขอบ error, ขอบปุ่ม Delete (`-300`) | `#FEF2F2` / `#FECACA` / `#FCA5A5` | `#2A1215` / `#5C1D24` / `#B4505A` (3.6) |
| `danger-500` / `-600` / `-700` | ขอบ input ที่ผิด / ข้อความ error ใต้ช่อง / ตัวอักษรปุ่ม Delete, กล่อง error | `#EF4444` / `#DC2626` / `#B91C1C` | `#EF4444` / `#F87171` / `#FCA5A5` |
| `warning-50` / `-200` / `-300` | พื้น / ขอบ (`RestoreList`, แถบ preview ของ editor / upload) | `#FFFBEB` / `#FDE68A` / `#FCD34D` | `#2A1E08` / `#5A3F0E` / `#7A5512` |
| `warning-800` | ตัวอักษร warning | `#92400E` (6.8 บน 50) | `#FCD34D` (11.3 บน 50) |
| `info-50` / `-200` / `-900` | notice (`DraftNotice`) | `#F0F9FF` / `#BAE6FD` / `#0C4A6E` | `#082A33` / `#0E4A57` / `#A5F3FC` |
| `success-700` | สำเร็จ ("Saved."), ตอนใหม่ | `#15803D` (5.0) | `#34D399` (9.3) |

> **Dawn ใช้ทองเข้ม `#B45309` แทน `#FF9E00`** เพราะ `brand-600` เป็นทั้งสีปุ่มและสีลิงก์ และ `#FF9E00` บนพื้นขาวได้แค่ 2.07:1 ทองสว่างยังใช้ได้ในงานตกแต่งที่ไม่ใช่ตัวอักษร เช่น gradient

### 2.3 Gradient & Glow (ประกาศใน `@theme` ไม่ hardcode ใน JSX)
* **Breakthrough gradient:** `bg-linear-135 from-accent-500 to-brand-600` (Tailwind 4) ใช้กับไฮไลต์พิเศษและ progress เท่านั้น
* **Glow shadow:** `--shadow-glow: 0 8px 24px -4px color-mix(in srgb, var(--color-accent-500) 15%, transparent);` → class `shadow-glow`

### 2.4 Shadows (token ใหม่ แทนค่าที่ hardcode อยู่)
| Token (`--shadow-…`) | ใช้กับ | Dawn | Abyss |
|---|---|---|---|
| `card` | `NovelCard`, panel ที่ลอย (แทน `shadow-sm`) | `0 1px 2px 0 rgb(15 23 42 / 0.05)` | `0 1px 2px 0 rgb(0 0 0 / 0.4)` |
| `bar` | `StickyActions` / reader toolbar (แทน `shadow-[0_-2px_6px_rgba(15,23,42,0.06)]`) | `0 -2px 6px rgb(15 23 42 / 0.06)` | `0 -2px 8px rgb(0 0 0 / 0.5)` |

* บน Abyss เงาเห็นยาก จึงต้องมีขอบ `border-line` คู่กับเงาเสมอ (การ์ด, แถบติดจอ)

### 2.5 Browser chrome
* `color-scheme`: Dawn = `light`, Abyss = `dark` (scrollbar, checkbox, date picker ของเบราว์เซอร์จะเปลี่ยนตาม)
* `<meta name="theme-color">` (แถบเบราว์เซอร์บนมือถือ) = ค่า `canvas` ของธีมที่ใช้อยู่: `#F8FAFC` / `#080C16`
* `::selection`: พื้น `brand-100` ตัวอักษร `fg` (หน้าอ่านเลือกข้อความไม่ได้อยู่แล้วตาม req_027)

### 2.6 รูปภาพ
* ปกนิยายและรูปในบทแสดงสีจริงทั้งสองธีม ห้ามใส่ filter / ลดความสว่าง (เป็นงานของ writer)
* ปกมีขอบ `border border-line` เพื่อให้ขอบปกสีเข้มไม่จมหายในพื้น Abyss
* `placeholder-cover.webp` (req_011): พื้นน้ำเงินเข้มไล่สี + เรือง cyan จางๆ + logo mark จาง 45% กลางภาพ, 600×900 (2:3), 7.6 KB · ไฟล์เดียวใช้ทั้งสองธีม (บน Dawn ก็อ่านออกเพราะปกมีขอบ `border-line`)
* Avatar จาก Google แสดงตามจริง; avatar ตัวอักษรใช้ `bg-brand-100 text-brand-700` (มีอยู่แล้วใน `UserAvatar.jsx`)

### 2.7 สีกราฟ (หน้าสถิติ req_019, Phase 5)
* Series 1 = `brand-600`, series 2 = `accent-500`; เส้น grid `line`, ตัวอักษรแกน / label `fg-subtle`, tooltip `bg-surface border-line text-fg`
* ถ้ากราฟต้องการมากกว่า 2 series ให้เพิ่ม token `--color-chart-3` … ใน `@theme` (ทั้งสองธีม) ก่อนใช้ และตรวจ contrast ≥ 3:1 กับพื้น
* ทุกกราฟต้องมีตัวเลขหรือตารางให้อ่านได้โดยไม่ต้อง hover (req_030)

---

## 3. Typography

### 3.1 Font families (self-host เท่านั้น เพราะ CSP `font-src 'self'`)
| Token | ใช้กับ | Stack |
|---|---|---|
| `--font-display` *(ใหม่)* | hero, หัวข้อหน้า, ชื่อนิยาย, ชื่อเว็บ | `"Prompt", "IBM Plex Sans Thai", system-ui, sans-serif` |
| `--font-sans` | UI ทั้งเว็บ | `"IBM Plex Sans Thai", system-ui, "Segoe UI", sans-serif` |
| `--font-reading` | เนื้อหาบท (`ChapterContent.jsx` เท่านั้น) | `"Noto Serif Thai", Georgia, serif` |

* ทั้ง 3 ตระกูลมีทั้งตัวไทยและละติน (ตรวจแล้วตอนดาวน์โหลด: Google Fonts ให้ subset `thai` และ `latin` ครบทั้ง 3 ตัว) ใช้เฉพาะ 2 subset นี้ ประกาศแยก `unicode-range` ให้เบราว์เซอร์โหลดเฉพาะไฟล์ที่หน้านั้นใช้
* Noto Serif Thai เป็น variable font (ไฟล์เดียวครอบ 400–700); IBM Plex Sans Thai 600 ใช้แทน 700 ด้วย (ไม่โหลดไฟล์ 700 เพิ่ม)
* ขนาดจริงรวม 12 ไฟล์ = **217 KB** (งบ 600 KB)
* ไฟล์ `.woff2` (subset thai + latin) อยู่ใน `frontend/public/fonts/` และประกาศด้วย `@font-face { font-display: swap; }` ใน `src/index.css` (global base style ที่ `CLAUDE.md` อนุญาต) ไม่ต้องเพิ่ม npm dependency และไม่ต้องแก้ CSP
* น้ำหนักที่โหลด: Prompt 600/700, IBM Plex Sans Thai 400/500/600, Noto Serif Thai 400/700
* **งบขนาด:** รวมทุกไฟล์ไม่เกิน **600 KB**; `<link rel="preload" as="font" crossorigin>` ใน `index.html` เฉพาะ IBM Plex Sans Thai 400 ตัวอื่นโหลดเมื่อใช้ (Noto Serif Thai โหลดเฉพาะหน้าอ่าน)
* ฟอนต์ทั้งหมดเป็น SIL Open Font License

### 3.2 Type scale (mobile-first; ภาษาไทยต้องใช้ line-height อย่างน้อย 1.3 เพื่อให้สระบน/วรรณยุกต์ไม่ชนกัน)
| ใช้กับ | มือถือ | `md:` ขึ้นไป | Weight / Line-height |
|---|---|---|---|
| Hero headline | `text-3xl` (30px) | `md:text-4xl` (36px) – `lg:text-[2.5rem]` | 700 / 1.3 |
| Page title (`PageTitle`) | `text-2xl` (24px) | เท่าเดิม | 700 / 1.35 |
| Novel card title | `text-lg` (18px) | เท่าเดิม | 600 / 1.4 |
| UI body | `text-base` (16px) | `md:text-sm` (14px) ได้ | 400 / 1.6 |
| Meta (วันที่, ยอดวิว) | `text-xs` / `text-sm` | เท่าเดิม | 400 / 1.5 |
| Reader body | `text-lg` (18px) | เท่าเดิม | 400 / `leading-8` (≈1.8), กว้างไม่เกิน `max-w-[68ch]` |

* การปรับขนาดตัวอักษรในหน้าอ่านยังไม่อยู่ใน PRD (ดู §8)

---

## 4. Iconography & Brand Mark

### 4.1 Logo / Brand Mark
* **ต้องมีองค์ประกอบของการอ่าน** (ตัดสินใจ 2026-12-09): หนังสือ หรือแว่นตา หรือสิ่งอื่นที่สื่อถึงการอ่าน รวมเข้ากับเกลียว / สว่าน ให้เห็นทันทีว่าเป็นเว็บอ่านนิยาย
* **โลโก้ที่เลือก (2026-12-09): แบบ concept-3** — กรอบหนังสือกางออก (cyan), วังวนในหน้าหนังสือที่หมุนขึ้นเป็นหัวสว่านสีทองพุ่งขึ้นขวาบน
  * เป็น **ภาพ raster (PNG โปร่งใส)** ไม่ใช่ SVG: สีของโลโก้ไม่เปลี่ยนตามธีม (cyan + ทองอ่านออกทั้งบน Abyss และ Dawn)
  * ต้นฉบับ 2048 px อยู่นอก git (`/logo/` ถูก ignore); ไฟล์ที่ใช้บนเว็บสร้างจากต้นฉบับ (ตัดขอบว่าง, ทำเป็นสี่เหลี่ยมจัตุรัส, ย่อด้วย Pillow) อยู่ใน `frontend/public/brand/`:

    | ไฟล์ | ใช้ที่ | ขนาด |
    |---|---|---|
    | `logo-64.webp` | header (แสดง 32 px) | 4 KB |
    | `logo-384.webp` | Hero หน้า Home (แสดง 128–160 px) | 32 KB |
    | `favicon-32.png` / `favicon-16.png` | แท็บเบราว์เซอร์ (พื้นโปร่งใส) | 3 / 1 KB |
    | `apple-touch-icon.png` | หน้าจอโฮม iOS (180 px บนพื้น `surface` เพราะ iOS ไม่รองรับพื้นโปร่งใส) | 21 KB |
  * จะทำขนาดใหม่ให้สร้างจากต้นฉบับเสมอ (ไม่ย่อจากไฟล์ที่ย่อแล้ว)
* **รูปแบบ:**
  * **Logo mark** (สัญลักษณ์อย่างเดียว) — favicon, avatar ของเว็บ, ที่แคบ
  * **Wordmark** "SpiralNovel" ด้วย `--font-display` (Prompt 700): "Spiral" สี `brand-600`, "Novel" สี `fg` (หรือทั้งคำ `brand-700` ในที่ที่มีสีเดียว)
  * **Lockup** = mark + wordmark เรียงแนวนอน ใช้ใน header (สูงประมาณ 28–32px บนมือถือ)
* **ใน header** (`Layout.jsx`): logo mark 32 px + wordmark เป็นข้อความจริง (ไม่ใช่รูป) ลิงก์ไปหน้า Home; รูปมี `alt=""` ชื่อที่อ่านได้มาจากข้อความ "SpiralNovel"
* **Hero** (`HomePage.jsx`): logo mark 128 px (มือถือ) / 160 px, `<h1>` "SpiralNovel"
* ไอคอนอื่นที่เป็น SVG (§4.2) ต้องไม่มี `style="…"` หรือ `<style>` (CSP); ใช้ attribute `fill` / `stroke` ได้

### 4.2 UI Icons
* สไตล์ **Sharp / Geometric Outline**, stroke `1.75`–`2px`, `stroke="currentColor"` เพื่อรับสีจาก token
* ทำเป็น component SVG inline ใน `src/components/icons/` (เช่น `DrillArrowIcon.jsx`) ไม่ต้องเพิ่ม dependency ถ้าจะใช้ Lucide / Phosphor ต้องขออนุมัติก่อน (`CLAUDE.md` §4 ข้อ 4)
* ไอคอนตกแต่งใส่ `aria-hidden="true"`; ปุ่มที่มีแต่ไอคอนต้องมี `aria-label`
* **Custom metaphor icon:** *Next chapter* = หัวสว่านชี้ขวา; *Liked list* = หัวสว่านปักบนหน้ากระดาษ

---

## 5. Components (จับคู่กับ component ที่มีอยู่)

### 5.1 พื้นฐานร่วม
| เรื่อง | ค่า |
|---|---|
| Radius | ปุ่ม / input `rounded-md` (6px), card / panel / ปก `rounded-lg` (8px), avatar `rounded-full` |
| Spacing | ตาม scale ของ Tailwind (4px); padding หน้า `px-4 py-6`, ความกว้างหลัก `max-w-5xl` (ตาม `Layout.jsx`), หน้าฟอร์ม / editor `max-w-2xl` |
| Focus | ปุ่มและลิงก์: `focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600` (ใส่ใน `buttonClasses()` / `linkClasses()` ที่เดียว); input: `focus:border-brand-600 focus:ring-1 focus:ring-brand-600` (ตาม `TextField.jsx`) ห้ามลบ outline โดยไม่มีอย่างอื่นแทน |
| Tap target | สูงอย่างน้อย 40px บนมือถือ (`min-h-10` ใน `buttonClasses()` ทั้งขนาด `normal` และ `compact`) |
| Breakpoints | ค่าเริ่มต้นของ Tailwind (`sm` 640, `md` 768, `lg` 1024); ทดสอบที่ 360 / 768 / 1440 (TC-030-01) |
| Layers | header `z-20` (`Layout.jsx`), `StickyActions` / reader toolbar `z-10`; dialog ใช้ `<dialog>.showModal()` ซึ่งอยู่ top layer ของเบราว์เซอร์อยู่แล้ว ไม่ต้องใช้ z-index |

### 5.2 Button (`buttonClasses.js` — class สีเดิม ไม่ต้องเปลี่ยน)
* **primary:** `bg-brand-600 text-on-brand hover:bg-brand-700` → Abyss = ปุ่มทองตัวอักษรดำ, Dawn = ปุ่มทองเข้มตัวอักษรขาว
* **secondary / danger:** ใช้ class เดิม สีเปลี่ยนตามธีมผ่าน token
* **disabled:** primary = `bg-disabled`, secondary = `text-disabled`, `cursor-not-allowed`
* **เอฟเฟกต์แสงวิ่ง** บนปุ่ม primary (ทำแล้วใน `buttonClasses.js`): `::after` gradient โปร่งใส → `sheen/35` → โปร่งใส วิ่งผ่านครั้งเดียวตอน hover / keyboard focus (`animate-shine`), ใต้ `motion-safe:`, ไม่เล่นบนปุ่มที่ disabled; เป็นแค่การตกแต่ง

### 5.3 Novel card (`NovelCard.jsx`)
* ปก `w-20 aspect-[2/3] rounded-lg border border-line` (ใช้ `placeholder-cover.webp` เมื่อไม่มีปก ตาม req_011)
* พื้น `bg-surface`, ขอบ `border-line`, เงา `shadow-card`
* **The Drill Effect (hover — ตกแต่งเท่านั้น):** `hover:border-accent-500 hover:shadow-glow motion-safe:hover:-translate-y-1 transition` ทุกอย่างในการ์ดกดได้โดยไม่ต้อง hover (req_030)
* **Badge** แสดงตลอด ไม่ใช่เฉพาะตอน hover ใช้เฉพาะข้อมูลที่ API มี (`rating`, `status`, `type`):
  * `18+` → `bg-danger-50 text-danger-700 border-danger-200`
  * `Completed` → `bg-brand-50 text-brand-700`
  * `Translated` / `Original` → `bg-surface-muted text-fg-muted`
* **Tag** (req_020) แถวแยกใต้ badge: `TagChip` ขนาด `small` (`rounded-full border-brand-100 bg-brand-50 text-brand-700 text-xs`, สูง 28px บนเมาส์ / 40px บนจอสัมผัสด้วย `pointer-coarse:min-h-10`) เป็นลิงก์ไป `/novels?tags=<slug>`

### 5.4 Home (`HomePage.jsx`, req_008)
* **Hero "The Breakthrough Showcase":** แถบเต็มความกว้าง `bg-canvas` + กราฟิก Vortex mesh จาง (ไฟล์ SVG/WebP ใน `public/` หรือ CSS gradient) มี tagline และ CTA หลัก ไม่ต้องใช้ข้อมูลใหม่จาก API
  * CTA เลื่อนไปที่ `#recommended` เมื่อมีส่วน Recommended (ส่วนนี้ซ่อนเมื่อไม่มีข้อมูล) ไม่เช่นนั้นไปที่ `#recently-updated`
* ส่วนต่างๆ ตาม PRD และโค้ดปัจจุบัน: **Recently updated**, **Recommended** (มีหัวข้อย่อย **Most liked** / **Most read**), **Updates from novels you like** (ซ่อนสำหรับ guest) — ใช้ `NovelCard` ทั้งหมด, grid 1 คอลัมน์บนมือถือ → `sm:grid-cols-2` → `lg:grid-cols-3`

### 5.5 Reader view (`ChapterPage.jsx`, req_006 / req_027)
* **Header:** ซ่อนเมื่อ scroll ลง กลับมาเมื่อ scroll ขึ้น (ทำงานอยู่แล้วผ่าน `useHideOnScroll`) ไม่มี sidebar
* **Reader toolbar** (Previous · Contents · Next) **ติดล่างจอตลอด** ตาม req_006 พื้น `bg-surface/95` ขอบบน `border-line` เงา `shadow-bar`
* ปุ่ม **Next** ใช้ไอคอนหัวสว่านชี้ขวา (`DrillArrowIcon`) ส่วนแอนิเมชันพุ่งตอนกดให้อยู่ใต้ `motion-safe:` และต้องไม่เกิน 200ms ห้ามหน่วงการเปลี่ยนหน้า
* เนื้อหา: `font-reading`, `text-fg-soft`, กว้างไม่เกิน `max-w-[68ch]` (แทน `max-w-2xl` เดิม), รูปไม่กว้างเกินจอ (req_010)
* เลือก / คัดลอกข้อความในเนื้อหาไม่ได้ (req_027) จึงไม่มีสี selection ในส่วนนี้
* สีพื้นหน้าอ่านเป็นสีของธีมปัจจุบัน (Dawn / Abyss)

### 5.6 Writer pages (`DashboardPage`, `ChapterEditorPage`, `ChapterUploadPage`)
* โทนสะอาดตา: `bg-surface` panel บน `bg-canvas`, ปุ่มบันทึก/เผยแพร่เป็น primary
* `StickyActions` (`bg-surface/95 border-line shadow-bar`), `DraftNotice` (**info** tokens), `RestoreList` และแถบ preview ของ editor / upload (**warning** tokens) ใช้ token เดิม

### 5.7 ฟอร์ม (`TextField.jsx` และ input อื่นๆ)
| สถานะ | class |
|---|---|
| ปกติ | `rounded-md border border-line-strong bg-surface text-fg` |
| placeholder | `placeholder:text-fg-subtle` |
| focus | `focus:border-brand-600 focus:outline-none focus:ring-1 focus:ring-brand-600` |
| ผิด | `aria-invalid:border-danger-500`; ข้อความใต้ช่อง `text-sm text-danger-600` |
| disabled | `disabled:bg-surface-muted disabled:text-disabled disabled:cursor-not-allowed` |
| label / hint | label `text-sm font-medium text-fg-body`, hint `text-xs text-fg-subtle` |

### 5.8 ส่วนอื่นๆ
* **Dialog** (`ChapterContentsDialog` และ dialog ใหม่ๆ): `bg-surface` + `backdrop:bg-overlay/50`, มือถือเต็มจอ, `sm:` ขึ้นไปเป็นกล่องกลางจอ `rounded-lg`
* **ยืนยันอายุ 18+** (req_025): dialog แบบเดียวกับข้างบน, ป้าย `18+` ตาม §5.3, ปุ่ม primary "I am 18 or older" และปุ่ม secondary สำหรับย้อนกลับ
* **Tag** (req_020): `TagChip` = ลิงก์รูปเม็ดยา `bg-brand-50 text-brand-700 border-brand-100`, hover ขอบ `accent-500`, สูง ≥ 40px (หน้านิยาย) · `TagPicker` = checkbox ที่ซ่อนไว้ใน `<label>` รูปเม็ดยาเดียวกัน ยังไม่เลือก `border-line-strong text-fg-soft`, เลือกแล้ว `has-checked:border-brand-600 bg-brand-50 text-brand-700` + ✓, focus ring ผ่าน `has-focus-visible:` · ใช้ทั้งฟอร์มนิยายและตัวกรองหน้า `/novels`
* **Comments** (`CommentSection.jsx`): รายการใน `Panel divided`; ชื่อ `font-medium text-fg`, วันที่ `text-fg-subtle`, เนื้อหา `text-fg-body`, comment ที่ลบแล้ว `italic text-fg-subtle`; ปุ่ม Edit / Delete แสดงตลอด ไม่ใช่เฉพาะตอน hover
* **ตาราง / รายการ admin:** อยู่ใน `overflow-x-auto`; หัวตาราง `bg-surface-muted text-fg-muted text-xs font-medium`, แถว `divide-line hover:bg-surface-muted`, ปุ่ม Ban / Delete เป็น variant `danger`
* **Loading:** ข้อความ "Loading…" `text-fg-subtle` (ผ่าน `PageState`); ถ้าทำ skeleton ใช้ `bg-surface-strong motion-safe:animate-pulse rounded-md`
* **Empty state:** ข้อความ `text-fg-subtle` กลาง `Panel` + ไอคอน `aria-hidden` (ถ้ามี) และปุ่ม/ลิงก์ไปทำต่อเมื่อมี เช่น "Create your first novel"
* **Not found / error:** `PageState`; error ใน `ErrorMessage` (`bg-danger-50 border-danger-200 text-danger-700`)
* **Profile — ตัวเลือกธีม** (req_026 + req_031, Phase 5): `fieldset` "Theme" มี radio 3 ตัว **System** (ค่าเริ่มต้น) / **Light** / **Dark** แสดงเป็นปุ่มเรียงกัน (segmented) แต่ละอันสูง ≥ 40px, ตัวที่เลือก `bg-brand-600 text-on-brand` แบบเดียวกับ `RoleSwitch`; เลือกแล้วเปลี่ยนธีมทันทีและบันทึกตาม §7.2

### 5.9 สิ่งที่เปลี่ยนจากหน้าตาปัจจุบัน (ตั้งใจ)
| เรื่อง | ตอนนี้ | ตาม DESIGN |
|---|---|---|
| สีทั้งเว็บ | slate + indigo | Abyss (ก่อน Phase 5) |
| ฟอนต์ | ฟอนต์ของเครื่อง | Prompt / IBM Plex Sans Thai / Noto Serif Thai |
| ความสูงปุ่ม | ≈36px (`py-2 text-sm`) | ≥ 40px (`min-h-10`) |
| Focus ปุ่ม / ลิงก์ | มีจุดเดียว (ลิงก์ avatar ใน `Layout.jsx`) | ทุกปุ่ม / ลิงก์ผ่าน `buttonClasses()` / `linkClasses()` |
| ปกนิยาย | `rounded`, ไม่มีขอบ | `rounded-lg border-line` |
| เงา | `shadow-sm`, ค่า rgba ใน `StickyActions` | `shadow-card`, `shadow-bar` |
| ความกว้างเนื้อหาบท | `max-w-2xl` | `max-w-[68ch]` |
| `surface-muted` (Dawn) | เท่ากับ `canvas` | `#F1F5F9` |

---

## 6. Motion & Micro-interactions
* **Easing:** `--ease-drill: cubic-bezier(0.22, 1, 0.36, 1)` ใน `@theme` → class `ease-drill`
* **Duration:** 150–250ms สำหรับ hover / state, ไม่เกิน 300ms สำหรับการเปลี่ยนหน้า; แสงวิ่งบนปุ่ม (ตกแต่ง, ไม่หน่วงการกด) 600ms
* **ทุก animation ที่มีการเคลื่อนที่ต้องอยู่ใต้ `motion-safe:`** (เคารพ `prefers-reduced-motion`) ส่วนการเปลี่ยนสีอย่างเดียวใช้ได้เสมอ
* `@keyframes` ประกาศใน `src/index.css` ผ่าน `--animate-*` ใน `@theme` (ห้ามมี `<style>` หรือ inline style)
* **Button shine:** `--animate-shine` (600ms) บนปุ่ม primary เมื่อ hover/focus (§5.2)
* **Page transition:** `--animate-page-in` (200ms): fade + เลื่อนเฉียง 4–6px ทุกครั้งที่ path เปลี่ยน (รวมจากตอนหนึ่งไปอีกตอน) ใน `Layout.jsx`, เฉพาะ `motion-safe:`
* **Next (หัวสว่าน):** `DrillArrowIcon` เลื่อนไปข้างหน้า 2px ตอน hover และ 4px ตอนกด (150ms) ผ่าน `group-hover:` / `group-active:`
* การเปลี่ยนธีมไม่มี transition (เปลี่ยนทันที)

---

## 7. Implementation Reference

### 7.1 `src/index.css` (Tailwind 4)

**ก่อน Phase 5 — Abyss ธีมเดียว:**
```css
@import "tailwindcss";

/* @font-face … (Prompt, IBM Plex Sans Thai, Noto Serif Thai) จาก /fonts/*.woff2, font-display: swap */

@theme {
  --font-display: "Prompt", "IBM Plex Sans Thai", system-ui, sans-serif;
  --font-sans: "IBM Plex Sans Thai", system-ui, "Segoe UI", sans-serif;
  --font-reading: "Noto Serif Thai", Georgia, serif;

  /* Abyss — ทุก token ตามคอลัมน์ Abyss ใน §2.2 และ §2.4 */
  --color-canvas: #080C16;
  --color-surface: #0F172A;
  /* … */
  --color-brand-600: #FF9E00;
  --color-on-brand: #080C16;
  --color-accent-500: #00E5FF;
  --shadow-card: 0 1px 2px 0 rgb(0 0 0 / 0.4);
  --shadow-bar: 0 -2px 8px rgb(0 0 0 / 0.5);

  --shadow-glow: 0 8px 24px -4px color-mix(in srgb, var(--color-accent-500) 15%, transparent);
  --ease-drill: cubic-bezier(0.22, 1, 0.36, 1);
}

:root { color-scheme: dark; }
::selection { background-color: var(--color-brand-100); color: var(--color-fg); }
```
และ `index.html`: `<meta name="theme-color" content="#080C16">`

**Phase 5 (req_026) — สองธีม:** ค่าใน `@theme` เปลี่ยนเป็น Dawn (ค่าเริ่มต้น) แล้วเพิ่ม Abyss เป็นชุดที่สอง
```css
@theme {
  /* Dawn — ทุก token ตามคอลัมน์ Dawn ใน §2.2 และ §2.4 */
  --color-canvas: #F8FAFC;
  /* … */
}
:root { color-scheme: light; }

/* Abyss: ค่าใหม่ให้ token ชุดเดิม component ไม่ต้องมี dark: */
[data-theme="dark"] {
  --color-canvas: #080C16;
  /* … ทุก token ตามคอลัมน์ Abyss … */
  color-scheme: dark;
}
```
* `data-theme` ต้องอยู่บน `<html>` เพราะ Tailwind ประกาศ token ไว้ที่ `:root` (token ที่อ้าง token อื่น เช่น `--shadow-glow` จะคำนวณใหม่ได้ก็ต่อเมื่ออยู่ element เดียวกัน)

### 7.2 Theme switching (req_026, Phase 5)
* **ค่าที่เป็นไปได้:** `SYSTEM` (ค่าเริ่มต้น) / `LIGHT` / `DARK` ตรงกับ `Me.theme` ใน `API_SPEC.md`
* **ลำดับความสำคัญ:**
  1. ผู้ใช้ที่ล็อกอิน: `Me.theme` จากบัญชี (เมื่อโหลด `/me/` เสร็จ)
  2. ค่าใน `localStorage` (`theme`)
  3. `SYSTEM`
* **เปิดหน้า:** `public/theme-init.js` โหลดแบบ `<script src>` (ไม่ใช่ module) ใน `<head>` ของ `index.html` ก่อน CSS วาด (CSP อนุญาต `script-src 'self'` แต่ห้าม inline script) อ่าน `localStorage` → ถ้า `SYSTEM` หรือไม่มีค่า ใช้ `prefers-color-scheme` → ตั้ง `data-theme` บน `<html>` และ `content` ของ `<meta name="theme-color">`
* **หลังโหลด `/me/`:** ถ้า `Me.theme` ต่างจากค่าในเครื่อง ใช้ค่าจากบัญชีและเขียนลง `localStorage` ด้วย เพื่อให้ครั้งต่อไปไม่กะพริบ
* **เปลี่ยนธีม** (หน้า Profile §5.8): ใช้ทันที + เขียน `localStorage`; ถ้าล็อกอินอยู่ส่ง `PATCH /me/ {"theme": …}` ด้วย
* **`SYSTEM`:** ฟัง `matchMedia("(prefers-color-scheme: dark)")` แล้วเปลี่ยนตามเมื่อเครื่องเปลี่ยนโหมด
* **Sign out:** คงค่าใน `localStorage` ไว้ (เป็นค่าของเบราว์เซอร์นี้)
* **ข้อยกเว้นที่ยอมรับ:** เบราว์เซอร์ใหม่ที่ไม่เคยเปิดเว็บ ธีมจากบัญชีจะใช้หลัง `/me/` โหลดเสร็จ (อาจเปลี่ยนหนึ่งครั้ง) เพราะ SPA ไม่มี server render ส่วนการโหลดครั้งต่อไปต้องไม่กะพริบ (TC-026-05) — เขียนไว้ใน PRD req_026 แล้ว

### 7.3 สิ่งที่ต้องแก้พร้อมกันเมื่อ implement (ตามกฎ "update docs in the same change")
* `CLAUDE.md` §3: เพิ่ม `--font-display`, `accent-500`, `shadow-card` / `shadow-bar` ในรายการ token และเปลี่ยนข้อความ "Fonts are set once…" ให้มีฟอนต์ self-host
* แทน `shadow-sm` และค่า rgba ใน `StickyActions.jsx` ด้วย `shadow-card` / `shadow-bar`
* `src/designTokens.test.js` ไม่ต้องแก้ (`accent-*` ไม่ใช่ชื่อ palette ของ Tailwind)
* `e2e/tests/responsive.spec.js`: ไม่มีหน้าใหม่ ไม่ต้องเพิ่ม
* Phase 5: implement TC-026-01 ถึง TC-026-05 ใน `TEST_CASES.md`

---

## 8. ข้อเสนอที่ยังไม่อยู่ใน PRD (ห้าม implement จนกว่าจะเพิ่ม req ใน `PRD.md` / `ROADMAP.md` / `TEST_CASES.md`)
| ข้อเสนอ | ต้องมีอะไรเพิ่ม |
|---|---|
| Featured Novel ประจำสัปดาห์ใน Hero | กติกาการเลือก + API |
| กรอบ "Masterpiece" และ badge "กำลังทะลวงอันดับ" | นิยามอันดับ + ส่งอันดับใน API |
| Spiral progress bar ด้านบนหน้าอ่าน (ความคืบหน้าในบท) | เพิ่มใน req_006 (ฝั่ง client อย่างเดียว) |
| Reading streak / วงแหวนความคืบหน้าทั้งเรื่อง | เก็บตำแหน่งที่อ่านถึงต่อผู้ใช้ (model + API) |
| Reader modes เพิ่ม: Sepia `#F5EFE6/#2C251D`, OLED `#000000/#CBD5E1` และปรับขนาดตัวอักษร | ขยาย req_026 หรือ req ใหม่ |
| Word Count Goal / Spiral Gauge ใน Writer Studio | req ใหม่ |
| Bookmark / Library (แยกจาก Like) | req ใหม่ + model |

## 9. เรื่องที่ต้องตัดสินใจ
1. ~~ชื่อเว็บ~~ — **ตัดสินแล้ว (2026-12-09): "SpiralNovel"**, โลโก้แบบ concept-3 (§1, §4.1) · ใช้ในเว็บแล้ว (header, Hero, `<title>`, favicon)
2. **ภาษา UI:** ตอนนี้ UI เป็นภาษาอังกฤษ ส่วนข้อความ CTA ภาษาไทย ("อ่านเลย", "เริ่มเขียนนิยาย", "ทะลวงสู่เรื่องราวบทใหม่") จะใช้ได้เมื่อเลือกให้ UI เป็นภาษาไทย — *ยังไม่ตัดสิน*
3. ~~ธีมก่อน Phase 5~~ — **ตัดสินแล้ว (2026-12-09): ใช้ Abyss เป็นธีมเดียวไปก่อน** แล้วเพิ่ม Dawn และการตาม system theme ใน Phase 5 (§1, §7.1)
