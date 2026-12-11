import datetime as dt

import streamlit as st

from data import RAW_COLS, REFRESH_SECONDS, load_data
from ui import back_home, inject_css

inject_css()
back_home()
st.title("📋 ตารางข้อมูล")


@st.fragment(run_every=REFRESH_SECONDS)
def table():
    try:
        df = load_data()
    except Exception as e:  # noqa: BLE001
        st.error(f"เชื่อมต่อ Google Sheet ไม่ได้: {e}")
        return
    if df.empty:
        st.info("ยังไม่มีข้อมูล")
        return

    c1, c2, c3 = st.columns(3)
    month = c1.selectbox("เดือน", ["ทั้งหมด"] + sorted(df["เดือน"].unique(), reverse=True))
    plate = c2.selectbox("ทะเบียนรถ", ["ทั้งหมด"] + sorted(df["ทะเบียนรถ"].unique()))
    who = c3.selectbox("พนักงาน", ["ทั้งหมด"] + sorted(df["พนักงาน"].unique()))
    if month != "ทั้งหมด":
        df = df[df["เดือน"] == month]
    if plate != "ทั้งหมด":
        df = df[df["ทะเบียนรถ"] == plate]
    if who != "ทั้งหมด":
        df = df[df["พนักงาน"] == who]

    bad = df[df["ไมล์ผิดปกติ"]]
    if not bad.empty:
        items = ", ".join(f"{r.วันที่:%d/%m/%Y} ({r.ทะเบียนรถ}) ไมล์ {r.เลขไมล์:,.0f}" for r in bad.itertuples())
        st.warning(f"พบเลขไมล์ต่ำกว่าครั้งก่อน {len(bad)} แถว อาจพิมพ์ผิด จึงไม่นำไปคำนวณระยะทาง: {items}")

    st.caption(
        f"{len(df):,} รายการ • รวม {df['ค่าน้ำมัน'].sum():,.0f} บาท • "
        f"อัปเดตอัตโนมัติทุก {REFRESH_SECONDS} วินาที • ล่าสุด {dt.datetime.now():%H:%M:%S}"
    )
    show = df.sort_values(["วันที่", "ทะเบียนรถ"], ascending=[False, True])[RAW_COLS]
    st.dataframe(
        show,
        hide_index=True,
        column_config={
            "วันที่": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "เลขไมล์": st.column_config.NumberColumn(format="%d"),
            "ค่าน้ำมัน": st.column_config.NumberColumn(format="%.2f"),
            "ลิตร": st.column_config.NumberColumn(format="%.2f"),
        },
    )


table()
