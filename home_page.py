import pandas as pd
import streamlit as st

from data import REFRESH_SECONDS, has_credentials, load_data, sheet_url, summarize
from ui import inject_css

inject_css()

# ---------- แบนเนอร์เขียว + ค้นหา ----------
with st.container(key="hero_green"):
    st.markdown("<div class='eyebrow'>FUEL LOG</div>", unsafe_allow_html=True)
    st.markdown("# ศูนย์รวมบันทึกค่าน้ำมัน")
    st.markdown("ดูข้อมูล เพิ่มรายการ และเปรียบเทียบการใช้รถ ได้ในที่เดียว เปิดจากมือถือได้ทันที")

# ---------- แบนเนอร์น้ำเงิน: แดชบอร์ด ----------
with st.container(key="hero_blue"):
    c1, c2 = st.columns([4, 1.2], vertical_alignment="center")
    with c1:
        st.markdown("<div class='eyebrow'>DASHBOARD</div>", unsafe_allow_html=True)
        st.markdown("### ภาพรวมค่าน้ำมัน")
        st.markdown("วิเคราะห์รายบุคคลและเปรียบเทียบ อัปเดตแบบเรียลไทม์")
    with c2:
        st.page_link("dashboard_page.py", label="เปิดแดชบอร์ด", icon="📊")

if not has_credentials():
    st.info("โหมดทดลอง: กำลังแสดงข้อมูลจำลองจาก demo_data.xlsx (ยังไม่ได้เชื่อม Google Sheet)")


# ---------- สรุปเดือนนี้ ----------
@st.fragment(run_every=REFRESH_SECONDS)
def month_summary():
    st.markdown("<div class='section'><span class='bar'></span>สรุปเดือนนี้</div>", unsafe_allow_html=True)
    try:
        df = load_data()
    except Exception as e:  # noqa: BLE001
        st.warning(f"เชื่อมต่อ Google Sheet ไม่ได้: {e}")
        return
    this_month = pd.Timestamp.now(tz="Asia/Bangkok").strftime("%Y-%m")
    d = df[df["เดือน"] == this_month]
    if d.empty:
        st.caption("ยังไม่มีข้อมูลของเดือนนี้")
        return
    s = summarize(d)
    with st.container(key="kpi_grid_home"):
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("ค่าน้ำมัน (บาท)", f"{s['ยอดเงิน']:,.0f}")
        k2.metric("ปริมาณ (ลิตร)", f"{s['ลิตร']:,.1f}")
        k3.metric("ระยะทาง (กม.)", f"{s['ระยะทาง']:,.0f}")
        k4.metric("เติมน้ำมัน (ครั้ง)", f"{s['ครั้งที่เติม']:,}")


month_summary()

# ---------- การ์ดเมนู ----------
cards = [
    dict(key="table", icon="📋", title="ตารางข้อมูล", desc="ดูข้อมูลดิบทุกเดือน อัปเดตแบบเรียลไทม์", page="table_page.py"),
    dict(key="add", icon="➕", title="เพิ่มรายการ", desc="บันทึกการใช้รถและการเติมน้ำมันลง Google Sheet", page="add_page.py"),
]
url = sheet_url()
if url:
    cards.append(dict(key="sheet", icon="📄", title="Google Sheet", desc="เปิดชีตต้นฉบับเพื่อแก้ไขข้อมูลโดยตรง", url=url))

shown = cards
st.markdown(
    f"<div class='section'><span class='bar'></span>เมนูหลัก<span class='chip'>{len(shown)} รายการ</span></div>",
    unsafe_allow_html=True,
)
cols = st.columns(3)
for i, c in enumerate(shown):
    with cols[i % 3]:
        with st.container(key=f"card_{c['key']}"):
            st.markdown(
                f"<div class='icon'>{c['icon']}</div><div class='ct'>{c['title']}</div><div class='cd'>{c['desc']}</div>",
                unsafe_allow_html=True,
            )
            if "page" in c:
                st.page_link(c["page"], label="เปิด", icon="➡️")
            else:
                st.link_button("เปิดชีต", c["url"])
