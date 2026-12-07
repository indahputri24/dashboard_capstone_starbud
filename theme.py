"""Tema visual Starbud: Warm Coffee Editorial. Palet, CSS, ikon SVG, dan komponen UI.
Hanya tampilan; tidak ada logika bisnis di file ini."""
import streamlit as st

PALETTE = {
    "espresso": "#493326",
    "coffee": "#35271F",
    "latte": "#7A5640",
    "cream": "#F3EDE3",
    "white": "#FFFCF7",
    "beige": "#EFE6DA",
    "sand": "#D9C6AE",
    "amber": "#B98255",
    "gold": "#D2A06E",
    "teal": "#899487",
    "danger": "#B5564B",
    "muted": "#88796B",
    "ink": "#493326",
    "line": "#E4D9CC",
    "text2": "#88796B",
}
WARNA_KATEGORI = {"Kopi": "#493326", "Makanan": "#B98255", "Teh": "#899487", "Milo": "#8B6A4F", "Jeruk": "#D9B98A"}
WARNA_TIPE_HARI = {"Hari Kerja": "#7A5640", "Akhir Pekan": "#B98255"}

TONE = {
    "brown": ("#7A5640", "#F1E8DD"),
    "caramel": ("#B98255", "#F6E8DA"),
    "sage": ("#6F7C6D", "#E8ECE6"),
    "red": ("#B5564B", "#F5E1DE"),
    "amber": ("#C9975F", "#F8ECD9"),
}

_P = {
    "banknote": "M2 6h20v12H2z|M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z|M6 12h.01|M18 12h.01",
    "receipt": "M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1z|M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8|M12 17.5v-11",
    "bag": "M6 2 3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z|M3 6h18|M16 10a4 4 0 0 1-8 0",
    "trend": "M22 7l-8.5 8.5-5-5L2 17|M16 7h6v6",
    "calendar": "M8 2v4|M16 2v4|M3 10h18|M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z",
    "alert": "M21.73 18l-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3z|M12 9v4|M12 17h.01",
    "xcircle": "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z|M15 9l-6 6|M9 9l6 6",
    "shield": "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z|M9 12l2 2 4-4",
    "layers": "M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z|M22 17.65l-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65|M22 12.65l-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65",
    "trash": "M3 6h18|M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6|M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2",
    "bulb": "M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5|M9 18h6|M10 22h4",
    "trophy": "M6 9H4.5a2.5 2.5 0 0 1 0-5H6|M18 9h1.5a2.5 2.5 0 0 0 0-5H18|M4 22h16|M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22|M14 14.66V17c0 .55-.47.98.97 1.21C16.15 18.75 17 20.24 17 22|M18 2H6v7a6 6 0 0 0 12 0V2z",
    "pie": "M21.21 15.89A10 10 0 1 1 8 2.83|M22 12A10 10 0 0 0 12 2v10z",
    "clock": "M12 6v6l4 2|M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z",
    "down": "M12 5v14|M19 12l-7 7-7-7",
    "cup": "M10 2v2|M14 2v2|M6 2v2|M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1",
    "database": "M21 5c0 1.66-4.03 3-9 3S3 6.66 3 5s4.03-3 9-3 9 1.34 9 3z|M21 12c0 1.66-4.03 3-9 3s-9-1.34-9-3|M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5",
    "user": "M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2|M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
}


def icon(nama: str, size: int = 20) -> str:
    paths = "".join(f'<path d="{d}"/>' for d in _P[nama].split("|"))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>'
    )


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --font: 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
  --ivory: #f5f5f4; --espresso: #493326; --coffee: #35271F; --caramel: #B98255; --sage: #899487;
  --white: #FFFCF7; --line: #E4D9CC; --line-strong: #D6C5B0; --muted: #88796B; --field: #FFFDF9;
  --r: 16px; --r-sm: 10px;
  --shadow: 0 1px 2px rgba(53,39,31,.05), 0 10px 26px rgba(53,39,31,.14);
  --shadow-up: 0 2px 6px rgba(53,39,31,.07), 0 18px 34px rgba(53,39,31,.20);
  --ease: cubic-bezier(.22,.8,.3,1);
}

html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"],
.stApp p, .stApp label, .stApp li, .stApp div,
.stApp span:not([translate="no"]):not([data-testid="stIconMaterial"]):not([class*="material"]),
.stApp button, .stApp input, .stApp textarea, .stApp select,
.stApp [data-baseweb="tab"], .stApp [data-testid="stMarkdownContainer"],
[data-testid="stDataFrame"], [data-testid="stTable"], [data-testid="stMetric"],
div[role="dialog"], div[role="dialog"] p, div[role="dialog"] label, div[role="dialog"] button,
div[role="dialog"] h1, div[role="dialog"] h2, div[role="dialog"] h3, div[role="dialog"] h4, div[role="dialog"] h5,
[data-baseweb="popover"], [data-baseweb="menu"], [data-baseweb="tag"],
.sb-head, .kpi, .icard, .callout, .sec, .stp, .sb-chip, .hasil {
  font-family: var(--font) !important;
}

.stApp, .stApp p, .stApp li, .sb-desc, .sec-sub, .kpi-sub, .icard-d, .callout, .hasil-d,
[data-testid="stMarkdownContainer"] p, [data-testid="stCaptionContainer"] {
  font-weight: 400;
  line-height: 1.6;
}
.stApp { background: var(--ivory); color: var(--espresso); font-size: 15px; }

.stApp label, [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
.stApp button, .stApp input, .stApp textarea, .stApp select,
.stApp [data-baseweb="tab"], [data-baseweb="popover"] li, [data-baseweb="menu"] li, [data-baseweb="tag"],
.sb-chip, .stp, [data-testid="stDataFrame"] th, [data-testid="stDataFrame"] td, [data-testid="stTable"] th, [data-testid="stTable"] td {
  font-weight: 500;
  line-height: 1.5;
}
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label {
  font-size: .84rem !important;
  color: #6E5F52 !important;
}

[data-testid="stHorizontalBlock"] {
  align-items: stretch !important;
}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  display: flex !important;
  flex-direction: column !important;
}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > div > [data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] [data-testid="stElementContainer"],
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] [data-testid="stMarkdownContainer"] {
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
}

.sec { margin: 26px 0 12px; }
.sec.big { margin: 18px 0 16px; }
.sec-sub { font-size: .9rem; color: #6E5F52; margin-top: 4px; line-height: 1.55; }
.sec.big .sec-sub { font-size: .95rem; margin-top: 6px; }
.sec-eye {
  display: flex; align-items: center; gap: 10px;
  font-size: .75rem; font-weight: 600; letter-spacing: .12em;
  text-transform: uppercase; color: var(--latte); margin-bottom: 6px; line-height: 1.3;
}
.sec-eye::before { content: ""; width: 20px; height: 1.5px; background: var(--caramel); flex: none; }
.sec-title {
  display: flex; align-items: center;
  font-size: 1.15rem; font-weight: 700; color: var(--coffee);
  letter-spacing: .005em; line-height: 1.35;
}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stSidebarCollapseButton"],
[data-testid="collapsedControl"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
[data-testid="stMainBlockContainer"], .block-container { max-width: 1280px; padding: 2.3rem 2rem 4rem; overflow-x: clip; }
::selection { background: #E9D3BC; color: var(--coffee); }

.st-key-header { position: relative; overflow: hidden; border-radius: 18px; padding: 24px 30px; margin-bottom: 16px;
  background: #2B1E17; border: 1px solid #4A3528; box-shadow: var(--shadow); }
.st-key-header::before { content: ""; position: absolute; inset: 0;
  background: radial-gradient(circle at 85% 20%, rgba(185,130,85,.22), transparent 55%),
              linear-gradient(180deg, rgba(255,252,247,.03) 0%, rgba(20,13,9,.28) 100%); pointer-events: none; }
.st-key-header [data-testid="stHorizontalBlock"] { position: relative; z-index: 1; align-items: center; }
.sb-brand { display: flex; align-items: center; gap: 9px; font-size: .78rem; font-weight: 600; letter-spacing: .13em;
  text-transform: uppercase; color: #D8B48E; line-height: 1.3; }
.sb-brand .mk { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 7px;
  background: rgba(185,130,85,.2); border: 1px solid rgba(216,180,142,.28); color: #E8BF96; }
.sb-brand .dot { width: 3px; height: 3px; border-radius: 50%; background: #9C7E62; }

.sb-title { font-size: 2.15rem; font-weight: 800; line-height: 1.16; letter-spacing: .002em; margin: 10px 0 8px; color: #FFFCF7; }
.sb-desc { color: #D7C7B5; font-size: .95rem; max-width: 650px; line-height: 1.6; font-weight: 400; margin: 0; }
.sb-meta { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.sb-chip { display: inline-flex; align-items: center; gap: 6px; border-radius: 999px; padding: 5px 12px;
  font-size: .82rem; font-weight: 500; line-height: 1.35;
  background: rgba(255,252,247,.08); color: #EADFCF; border: 1px solid rgba(255,252,247,.14); }
.sb-chip svg { color: #D6A67A; }
.sb-side { display: flex; flex-direction: column; align-items: flex-end; gap: 10px; }
.st-key-btn_unggah button { background: var(--caramel) !important; border: 0 !important; border-radius: 10px !important;
  padding: .72rem 1.2rem !important; box-shadow: 0 8px 20px rgba(0,0,0,.35); transition: transform .2s var(--ease), box-shadow .2s, background .2s; }
.st-key-btn_unggah button, .st-key-btn_unggah button p, .st-key-btn_unggah button span { color: #241812 !important; font-weight: 600 !important; font-size: .9rem !important; }
.st-key-btn_unggah button:hover { background: #C99467 !important; transform: translateY(-2px); box-shadow: 0 14px 26px rgba(0,0,0,.45); }
.st-key-btn_unggah button:active { transform: translateY(0) scale(.98); }

.st-key-navbar { position: sticky; top: .6rem; z-index: 60; margin: 4px 0 14px; }
.st-key-navbar [data-testid="stHorizontalBlock"] { display: inline-flex !important; width: auto !important; flex-wrap: nowrap !important; gap: 4px !important;
  padding: 5px; border-radius: 999px; background: rgba(255,252,247,.94); border: 1px solid var(--line);
  box-shadow: var(--shadow); backdrop-filter: blur(8px); }
.st-key-navbar [data-testid="stColumn"] { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }
.st-key-navbar button { border: 0 !important; background: transparent !important; color: var(--muted) !important; border-radius: 999px !important;
  padding: .52rem 1.15rem !important; font-weight: 500 !important; font-size: .9rem !important; white-space: nowrap;
  transition: background .25s var(--ease), color .25s, box-shadow .25s, transform .15s; }
.st-key-navbar button p { color: inherit !important; font-weight: 500 !important; font-size: .9rem !important; }
.st-key-navbar button:hover { background: #EFE5D6 !important; color: var(--espresso) !important; }
.st-key-navbar button:active { transform: scale(.97); }
[class*="st-key-navon_"] button { background: var(--espresso) !important; color: #FFFCF7 !important; font-weight: 600 !important;
  box-shadow: 0 6px 14px rgba(73,51,38,.45) !important; }
[class*="st-key-navon_"] button p { font-weight: 600 !important; }
[class*="st-key-navon_"] button:hover { background: var(--coffee) !important; color: #FFFCF7 !important; }

@keyframes sbInRA { from { opacity: 0; transform: translateX(48px); } to { opacity: 1; transform: none; } }
@keyframes sbInRB { from { opacity: 0; transform: translateX(48px); } to { opacity: 1; transform: none; } }
@keyframes sbInLA { from { opacity: 0; transform: translateX(-48px); } to { opacity: 1; transform: none; } }
@keyframes sbInLB { from { opacity: 0; transform: translateX(-48px); } to { opacity: 1; transform: none; } }
@keyframes sbInFA { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes sbInFB { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
.st-key-pg_r_a { animation: sbInRA .38s var(--ease) backwards; }
.st-key-pg_r_b { animation: sbInRB .38s var(--ease) backwards; }
.st-key-pg_l_a { animation: sbInLA .38s var(--ease) backwards; }
.st-key-pg_l_b { animation: sbInLB .38s var(--ease) backwards; }
.st-key-pg_f_a { animation: sbInFA .45s var(--ease) backwards; }
.st-key-pg_f_b { animation: sbInFB .45s var(--ease) backwards; }
@media (prefers-reduced-motion: reduce) { [class*="st-key-pg_"] { animation: none !important; } }

[class*="st-key-card_"] {
  background: var(--white); border: 1px solid var(--line); border-radius: var(--r);
  padding: 18px 20px !important; box-shadow: var(--shadow); margin-bottom: 10px;
  transition: box-shadow .25s var(--ease), border-color .25s;
}
[class*="st-key-card_"] [data-testid="stVerticalBlock"] { gap: 0.75rem !important; }
[class*="st-key-card_"] [data-testid="stPlotlyChart"] { margin: 0 !important; }
[class*="st-key-card_"]:hover { box-shadow: var(--shadow-up); border-color: var(--line-strong); }

.kpi {
  position: relative; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between;
  background: var(--white); border: 1px solid var(--line); border-radius: var(--r);
  padding: 20px 22px; width: 100%; height: 100%; min-height: 154px; box-shadow: var(--shadow);
  transition: transform .25s var(--ease), box-shadow .25s;
}
.kpi::before { content: ""; position: absolute; left: 0; top: 20px; bottom: 20px; width: 3px; border-radius: 0 2px 2px 0; background: var(--c); }
.kpi:hover { transform: translateY(-2px); box-shadow: var(--shadow-up); }
.kpi-top { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.kpi-lbl { font-size: .78rem; font-weight: 600; letter-spacing: .09em; text-transform: uppercase; color: #6E5F52; line-height: 1.35; }
.kpi-ico { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; flex: none; color: var(--c); background: var(--bg); }

.kpi-val { font-weight: 800; font-size: 2rem; color: var(--coffee); letter-spacing: .002em; line-height: 1.18; margin-top: 14px;
  overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
.kpi.txt .kpi-val { font-size: 1.32rem; font-weight: 700; line-height: 1.3; letter-spacing: .002em; }
.kpi-sub { font-size: .86rem; font-weight: 400; color: #6E5F52; margin-top: 8px; line-height: 1.45; }
.kpi.featured { background: #2B1E17; border-color: #4A3528; }
.kpi.featured::before { background: var(--caramel); }
.kpi.featured .kpi-lbl { color: #D8B48E; } .kpi.featured .kpi-sub { color: #D4C3B0; }
.kpi.featured .kpi-val { color: #FFFCF7; font-size: 2.3rem; font-weight: 800; }
.kpi.featured.txt .kpi-val { font-size: 1.65rem; font-weight: 700; }
.kpi.featured .kpi-ico { background: rgba(185,130,85,.22); color: #E8BF96; }

.icard {
  display: flex; gap: 14px; align-items: flex-start; background: var(--white); border: 1px solid var(--line); border-radius: var(--r);
  padding: 18px 20px; width: 100%; height: 100%; min-height: 112px; box-shadow: var(--shadow);
  transition: transform .25s var(--ease), box-shadow .25s;
}
.icard:hover { transform: translateY(-2px); box-shadow: var(--shadow-up); }
.icard-ico { width: 40px; height: 40px; border-radius: 10px; display: grid; place-items: center; flex: none; color: var(--c); background: var(--bg); }
.icard-t { font-size: .75rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #6E5F52; line-height: 1.35; }
.icard-b { font-size: 1.12rem; font-weight: 700; color: var(--coffee); line-height: 1.3; margin-top: 4px; }
.icard-d { font-size: .85rem; font-weight: 400; color: #6E5F52; margin-top: 4px; line-height: 1.45; }

.callout {
  display: flex; gap: 10px; align-items: center; background: #F8F0E2; border: 1px solid #EBDDC6; border-left: 3px solid var(--caramel);
  border-radius: 10px; padding: 12px 16px; font-size: .9rem; font-weight: 400; color: var(--espresso); line-height: 1.5; margin: 10px 0 20px;
}
.callout svg { color: var(--caramel); flex: none; }
.callout b { color: var(--coffee); font-weight: 600; }

/* ---- Input & Filter lebih terang ---- */
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="base-input"],
[data-testid="stDateInput"] [data-baseweb="input"] {
  background: #FFFDF9 !important;
  border: 1px solid #DFD2C2 !important;
  border-radius: var(--r-sm) !important;
  color: var(--coffee) !important;
  font-size: .9rem !important;
  font-weight: 500 !important;
  transition: border-color .2s, box-shadow .2s, background .2s;
}
[data-baseweb="select"] > div:hover,
[data-baseweb="input"] > div:hover {
  background: #FFFFFF !important;
  border-color: #C9B296 !important;
}
[data-baseweb="select"] > div:focus-within,
[data-baseweb="input"] > div:focus-within {
  background: #FFFFFF !important;
  border-color: var(--caramel) !important;
  box-shadow: 0 0 0 3px rgba(185,130,85,.18) !important;
}
[data-baseweb="select"] input,
[data-baseweb="input"] input {
  color: var(--coffee) !important;
  background: transparent !important;
}
[data-baseweb="select"] input::placeholder,
[data-baseweb="input"] input::placeholder {
  color: #9A8A7B !important;
  opacity: 1 !important;
}
[data-baseweb="select"] svg {
  color: #7A5640 !important;
}

/* Tag pilihan multiselect lebih terang & bersih */
[data-baseweb="tag"], [data-tag] {
  background: #F5ECE0 !important;
  border: 1px solid #E2D1BC !important;
  border-radius: 7px !important;
}
[data-baseweb="tag"]:hover, [data-tag]:hover {
  background: #EFE1CF !important;
}
[data-baseweb="tag"], [data-baseweb="tag"] span, [data-tag], [data-tag] span, [data-tag] button {
  color: var(--coffee) !important;
  font-weight: 500 !important;
  font-size: .84rem !important;
}

/* Popover / Dropdown menu saat memilih filter & kalender */
[data-baseweb="popover"],
[data-baseweb="popover"] > div,
[data-baseweb="menu"],
[role="listbox"] {
  background: #FFFDF9 !important;
  color: var(--coffee) !important;
  border: 1px solid #DFD2C2 !important;
  border-radius: 12px !important;
  box-shadow: 0 14px 34px rgba(53,39,31,.16) !important;
}
[data-baseweb="menu"] li,
[role="option"] {
  background: #FFFDF9 !important;
  color: var(--coffee) !important;
  font-size: .9rem !important;
  transition: background .15s ease;
}
[data-baseweb="menu"] li:hover,
[role="option"]:hover,
[role="option"][aria-selected="true"] {
  background: #F4E9DA !important;
  color: var(--coffee) !important;
}
[data-baseweb="calendar"],
[data-baseweb="calendar"] * {
  background-color: #FFFDF9 !important;
  color: var(--coffee) !important;
}
[data-baseweb="calendar"] [aria-selected="true"] {
  background-color: var(--caramel) !important;
  color: #FFFCF7 !important;
}

.stButton > button, .stDownloadButton > button { border-radius: var(--r-sm); font-weight: 500; font-size: .9rem;
  border: 1px solid var(--line); background: var(--white); color: var(--espresso);
  transition: transform .2s var(--ease), box-shadow .2s, border-color .2s, background .2s; }
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--caramel); background: #FBF4E9; transform: translateY(-1px);
  box-shadow: 0 8px 18px rgba(73,51,38,.32); color: var(--espresso); }
.stButton > button:active, .stDownloadButton > button:active { transform: translateY(0) scale(.98); box-shadow: none; }
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] { background: var(--espresso); color: #FFFCF7; border-color: var(--espresso); font-weight: 600; }
.stButton > button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover { background: var(--coffee); color: #FFFCF7; border-color: var(--coffee); }
.stButton > button[kind="primary"] p { color: #FFFCF7; font-weight: 600; }
button:disabled { opacity: .45 !important; transform: none !important; box-shadow: none !important; }
[data-testid="stExpander"] { background: var(--white); border: 1px solid var(--line) !important; border-radius: var(--r) !important; box-shadow: var(--shadow); overflow: hidden; }
[data-testid="stExpander"] summary { font-weight: 600; font-size: .95rem; padding: .75rem 1rem; background: #FFFDF9; }
[data-testid="stExpander"] summary:hover { background: #FBF4E9; }
.stTabs [data-baseweb="tab-list"] { gap: 8px; border-bottom: 1px solid var(--line-strong); }
.stTabs [data-baseweb="tab"] { font-weight: 500; font-size: .92rem; color: #6E5F52; padding: .6rem 1rem; }
.stTabs [aria-selected="true"] { color: var(--coffee); font-weight: 600; }
.stTabs [data-baseweb="tab-highlight"] { background-color: var(--caramel) !important; height: 2px; border-radius: 2px; }
[data-testid="stMetric"] { background: #F8F2E8; border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; }
[data-testid="stMetricLabel"] p { font-size: .78rem !important; font-weight: 600 !important; letter-spacing: .06em; text-transform: uppercase; line-height: 1.35; }
[data-testid="stMetricValue"] { font-weight: 700 !important; font-size: 1.45rem !important; color: var(--coffee); line-height: 1.25; }
[data-testid="stAlert"] { border-radius: 12px; border: 1px solid var(--line); font-weight: 400; line-height: 1.55; }

[data-testid="stDataFrame"] th, [data-testid="stTable"] th {
  font-size: .86rem !important; font-weight: 600 !important; color: var(--coffee) !important; line-height: 1.45 !important;
}
[data-testid="stDataFrame"] td, [data-testid="stTable"] td {
  font-size: .88rem !important; font-weight: 500 !important; color: var(--espresso) !important;
  line-height: 1.5 !important; font-variant-numeric: tabular-nums;
}

div[role="dialog"] { background: var(--white) !important; border-radius: 20px !important; border: 1px solid var(--line-strong);
  box-shadow: 0 36px 90px rgba(36,24,18,.48) !important; animation: sbPop .28s var(--ease); }
div[role="dialog"] h2 { font-size: 1.55rem; font-weight: 700; color: var(--coffee); line-height: 1.25; }
div[role="dialog"] h5 { font-size: 1.02rem; font-weight: 600; color: var(--coffee); line-height: 1.35; }
@keyframes sbPop { from { opacity: 0; transform: translateY(14px) scale(.985); } to { opacity: 1; transform: none; } }
[data-testid="stFileUploaderDropzone"] { background: #F8F2E8; border: 1.5px dashed #CDB79C; border-radius: 14px; padding: 22px; transition: background .2s, border-color .2s; }
[data-testid="stFileUploaderDropzone"]:hover { background: #F4E9D8; border-color: var(--caramel); }
.stp-row { display: flex; gap: 8px; flex-wrap: wrap; margin: 2px 0 14px; }
.stp { display: inline-flex; align-items: center; gap: 8px; font-size: .84rem; font-weight: 500; color: #6E5F52; padding: 5px 12px 5px 6px;
  border-radius: 999px; background: #F3EDE3; border: 1px solid var(--line); }
.stp i { font-style: normal; display: grid; place-items: center; width: 20px; height: 20px; border-radius: 50%; font-size: .75rem; font-weight: 600;
  background: #E4D9CC; color: var(--espresso); }
.stp.on { background: var(--espresso); border-color: var(--espresso); color: #FFFCF7; font-weight: 600; }
.stp.on i { background: var(--caramel); color: #241812; }
.stp.done { color: var(--espresso); } .stp.done i { background: #899487; color: #fff; }
.hasil { border-radius: 14px; padding: 18px 20px; margin: 6px 0 12px; border: 1px solid var(--line); background: #F8F2E8; }
.hasil.ok { border-left: 4px solid #899487; } .hasil.gagal { border-left: 4px solid #B5564B; }
.hasil-t { font-size: 1.25rem; font-weight: 700; color: var(--coffee); line-height: 1.3; }
.hasil-d { font-size: .9rem; font-weight: 400; color: #6E5F52; margin-top: 5px; line-height: 1.5; }

@media (max-width: 1100px) {
  [data-testid="stMainBlockContainer"], .block-container { padding: 2.2rem 1.2rem 3rem; }
  .sb-title { font-size: 1.85rem; }
}
@media (max-width: 900px) {
  [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; row-gap: .9rem; }
  [data-testid="stColumn"] { min-width: calc(50% - 1rem) !important; flex: 1 1 calc(50% - 1rem) !important; }
  .st-key-navbar [data-testid="stHorizontalBlock"] { max-width: 100%; overflow-x: auto; }
  .st-key-navbar [data-testid="stColumn"] { min-width: 0 !important; flex: 0 0 auto !important; }
  .sb-side { align-items: flex-start; }
  .st-key-header { padding: 18px 20px; }
}
@media (max-width: 640px) {
  [data-testid="stColumn"] { min-width: 100% !important; }
  .st-key-navbar [data-testid="stColumn"] { min-width: 0 !important; }
  .st-key-navbar button { padding: .48rem .85rem !important; font-size: .86rem !important; }
  .sb-title { font-size: 1.6rem; } .kpi { min-height: 0; } .kpi-val, .kpi.featured .kpi-val { font-size: 1.65rem; }
    .sec-title {
    display: flex; align-items: center;
    font-size: 1.15rem; font-weight: 700; color: var(--coffee);
    letter-spacing: .005em; line-height: 1.35;
    }
}
}
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def header_html(judul: str, deskripsi: str, meta: list[str] | None = None, logo_uri: str | None = None) -> str:
    mk = f'<img src="{logo_uri}" alt="Starbud" style="width:18px;height:18px"/>' if logo_uri else icon("cup", 15)
    chips = "".join(meta or [])
    meta_html = f'<div class="sb-meta">{chips}</div>' if chips else ""
    desc_html = f'<p class="sb-desc">{deskripsi}</p>' if deskripsi else ""
    return (
        f'<div class="sb-head">'
        f'<div class="sb-brand"><span class="mk">{mk}</span>Starbud<span class="dot"></span>Tradisi Kopi dan Seduh Hangat</div>'
        f'<div class="sb-title" role="heading" aria-level="1">{judul}</div>'
        f'{desc_html}{meta_html}</div>'
    )


def chip(teks: str, ikon: str | None = None) -> str:
    return f'<span class="sb-chip">{icon(ikon, 13) if ikon else ""}{teks}</span>'


def section(judul: str, sub: str = "", besar: bool = False, eyebrow: str | None = None):
    eye = f'<div class="sec-eye">{eyebrow}</div>' if eyebrow else ""
    s = f'<div class="sec-sub">{sub}</div>' if sub else ""
    st.markdown(f'<div class="sec{" big" if besar else ""}">{eye}<div class="sec-title">{judul}</div>{s}</div>', unsafe_allow_html=True)


def kpi_card(label: str, value: str, sub: str = "", ikon: str = "banknote", tone: str = "brown", featured: bool = False,
             teks: bool = False):
    c, bg = TONE[tone]
    st.markdown(
        f'<div class="kpi{" featured" if featured else ""}{" txt" if teks else ""}" style="--c:{c};--bg:{bg}"><div class="kpi-top">'
        f'<span class="kpi-lbl">{label}</span><span class="kpi-ico">{icon(ikon, 18)}</span></div>'
        f'<div class="kpi-val">{value}</div><div class="kpi-sub">{sub}</div></div>', unsafe_allow_html=True)


def insight_card(judul: str, isi: str, detail: str = "", ikon: str = "bulb", tone: str = "caramel"):
    c, bg = TONE[tone]
    d = f'<div class="icard-d">{detail}</div>' if detail else ""
    st.markdown(
        f'<div class="icard" style="--c:{c};--bg:{bg}"><span class="icard-ico">{icon(ikon, 19)}</span><div>'
        f'<div class="icard-t">{judul}</div><div class="icard-b">{isi}</div>{d}</div></div>', unsafe_allow_html=True)


def insight(teks: str):
    st.markdown(f'<div class="callout">{icon("bulb", 17)}<div>{teks}</div></div>', unsafe_allow_html=True)


def langkah(aktif: int, daftar: list[str]) -> str:
    out = []
    for i, n in enumerate(daftar, 1):
        kelas = "on" if i == aktif else ("done" if i < aktif else "")
        out.append(f'<span class="stp {kelas}"><i>{"&#10003;" if i < aktif else i}</i>{n}</span>')
    return f'<div class="stp-row">{"".join(out)}</div>'


def style_fig(fig, height=380, legend=True):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", color=PALETTE["ink"], size=12.5),
        margin=dict(l=8, r=8, t=92 if legend else 54, b=8),
        title=dict(font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=16.5, color=PALETTE["espresso"]),
                   x=0.0, xanchor="left", y=0.98, yanchor="top"),
        separators=",.",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text="",
                    font=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=11.5)),
        hoverlabel=dict(bgcolor=PALETTE["coffee"], font=dict(color="#FFFFFF", size=12.5, family="Plus Jakarta Sans, Segoe UI, sans-serif"),
                        bordercolor=PALETTE["coffee"]),
    )
    fig.update_xaxes(gridcolor="#EFE6DA", zeroline=False, linecolor="#E4D9CC",
                    tickfont=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=11.5, color=PALETTE["text2"]))
    fig.update_yaxes(gridcolor="#EFE6DA", zeroline=False,
                    tickfont=dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", size=11.5, color=PALETTE["text2"]))
    return fig
