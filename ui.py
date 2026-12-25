"""สไตล์และส่วนประกอบร่วมของทุกหน้า (หน้าตาแบบหน้าศูนย์รวมบนมือถือ)"""
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Prompt:wght@400;500;600&display=swap');

html, body, .stApp, button, input, textarea, select { font-family: 'Prompt', sans-serif !important; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1100px; }
header[data-testid="stHeader"] { background: transparent; }

/* แบนเนอร์สีเขียว */
.st-key-hero_green {
  background: linear-gradient(135deg, #2E7D32 0%, #1B5E20 100%);
  border-radius: 22px; padding: 1.6rem 1.5rem 1.4rem;
}
.st-key-hero_green h1, .st-key-hero_green p, .st-key-hero_green .eyebrow { color: #fff !important; }
.st-key-hero_green h1 { font-size: 2rem; font-weight: 600; padding: .2rem 0 .3rem; line-height: 1.25; }
.st-key-hero_green p { opacity: .92; }

/* แบนเนอร์สีน้ำเงิน */
.st-key-hero_blue {
  background: linear-gradient(135deg, #1E4FBF 0%, #0D3B94 100%);
  border-radius: 22px; padding: 1.2rem 1.5rem; margin-top: .6rem;
}
.st-key-hero_blue h3, .st-key-hero_blue p, .st-key-hero_blue .eyebrow { color: #fff !important; margin: 0; }
.st-key-hero_blue a { background: rgba(255,255,255,.18); border-radius: 12px; justify-content: center; }
.st-key-hero_blue a p, .st-key-hero_blue a span { color: #fff !important; }

.eyebrow { font-size: .72rem; letter-spacing: .14em; font-weight: 600; opacity: .85; }

/* หัวข้อกลุ่ม */
.section { display: flex; align-items: center; gap: .6rem; font-weight: 600; font-size: 1.15rem; margin: 1.6rem 0 .7rem; }
.section .bar { width: 6px; height: 1.2rem; border-radius: 4px; background: #E8761B; display: inline-block; }
.section .chip { margin-left: auto; font-size: .78rem; font-weight: 500; padding: .15rem .7rem; border-radius: 999px;
                 background: rgba(128,128,128,.14); }

/* การ์ดเมนู */
[class*="st-key-card_"] {
  background: var(--secondary-background-color);
  border: 1px solid rgba(128,128,128,.18); border-radius: 18px;
  padding: 1.1rem 1.2rem; box-shadow: 0 1px 3px rgba(0,0,0,.06);
}
[class*="st-key-card_"] .icon {
  width: 52px; height: 52px; border-radius: 14px; background: rgba(232,118,27,.14);
  display: flex; align-items: center; justify-content: center; font-size: 1.6rem; margin-bottom: .6rem;
}
[class*="st-key-card_"] .ct { font-weight: 600; font-size: 1.05rem; }
[class*="st-key-card_"] .cd { font-size: .85rem; opacity: .72; margin: .15rem 0 .5rem; }

/* มือถือ: ตัวเลขสรุปแสดง 2 ช่องต่อแถว แทนที่จะเรียงยาวลงมา */
@media (max-width: 640px) {
  /* ซ่อนแถบปุ่มของกราฟ (กล้อง/ซูม/ย้าย) ให้เหลือแต่กราฟ */
  .modebar-container { display: none !important; }
  [class*="st-key-kpi_grid"] [data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: .5rem; }
  [class*="st-key-kpi_grid"] [data-testid="stColumn"] { min-width: calc(50% - .5rem) !important; flex: 1 1 calc(50% - .5rem) !important; }
}

div[data-testid="stMetric"] { background: var(--secondary-background-color); border-radius: 14px; padding: .7rem .9rem; }
"""


def inject_css() -> None:
    st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)


def back_home() -> None:
    st.page_link("home_page.py", label="หน้าหลัก", icon="🏠")