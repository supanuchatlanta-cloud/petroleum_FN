import datetime as dt

import streamlit as st

from data import append_record, has_credentials, load_data, sheet_tabs
from ui import back_home, inject_css

inject_css()
back_home()
st.title("➕ เพิ่มรายการเติมน้ำมัน")

if not has_credentials():
    st.warning("โหมดทดลอง: ยังไม่ได้เชื่อม Google Sheet จึงกดบันทึกจริงไม่ได้")

try:
    df = load_data()
except Exception as e:  # noqa: BLE001
    st.error(f"เชื่อมต่อ Google Sheet ไม่ได้: {e}")
    st.stop()

NEW = "+ เพิ่มใหม่"
tabs = sheet_tabs()
multi = len(tabs) > 1


def pick(label: str, options: list[str], key: str, index: int = 0) -> str:
    choice = st.selectbox(label, options + [NEW], key=key, index=min(index, len(options)))
    if choice == NEW:
        return st.text_input(f"{label} (พิมพ์ใหม่)", key=key + "_new").strip()
    return choice


# แยกชีตต่อคน: เลือกว่าจะบันทึกลงชีตของใคร (ชื่อแท็บ = ชื่อคน)
tab = None
if multi:
    tab = st.selectbox("บันทึกลงชีตของ", tabs)
    mine = df[df["ชื่อพนักงาน"] == tab] if not df.empty else df
else:
    mine = df

plates = sorted(mine["ทะเบียนรถ"].unique()) if not mine.empty else []
names = sorted(n for n in mine["ชื่อพนักงาน"].unique() if n) if not mine.empty else []
fuels = sorted(f for f in mine["ชนิดน้ำมัน"].unique() if f) if not mine.empty else []
last_row = mine.sort_values("วันที่").iloc[-1] if not mine.empty else None

c1, c2 = st.columns(2)
with c1:
    date = st.date_input("วันที่", dt.date.today(), format="DD/MM/YYYY")
    plate = pick("ทะเบียนรถ", plates, f"plate_{tab}",
                 plates.index(last_row["ทะเบียนรถ"]) if last_row is not None else 0)
with c2:
    if multi:
        person = tab
    else:
        person = pick("ชื่อพนักงาน", names, "person",
                      names.index(last_row["ชื่อพนักงาน"]) if last_row is not None and last_row["ชื่อพนักงาน"] in names else 0)
    fuel_type = pick("ชนิดน้ำมัน", fuels, f"fuel_{tab}",
                     fuels.index(last_row["ชนิดน้ำมัน"]) if last_row is not None and last_row["ชนิดน้ำมัน"] in fuels else 0)

last = None
if plate in plates:
    x = mine[(mine["ทะเบียนรถ"] == plate) & mine["เลขไมล์"].notna()].sort_values("วันที่")
    if len(x):
        last = int(x.iloc[-1]["เลขไมล์"])
        st.caption(f"เลขไมล์ล่าสุดของ {plate}: {last:,}")

m1, m2, m3 = st.columns(3)
mileage = m1.number_input("เลขไมล์", min_value=0, step=1, value=last or 0, key=f"mile_{tab}_{plate}")
amount = m2.number_input("ค่าน้ำมัน (บาท)", min_value=0.0, step=1.0, format="%.2f")
liters = m3.number_input("ลิตร", min_value=0.0, step=0.01, format="%.2f")
if amount > 0 and liters > 0:
    st.caption(f"ราคาเฉลี่ย {amount / liters:,.2f} บาท/ลิตร")
detail = "เติมน้ำมัน"

if st.button("บันทึกลง Google Sheet", type="primary"):
    errors = []
    if not plate:
        errors.append("กรุณาระบุทะเบียนรถ")
    if not person:
        errors.append("กรุณาระบุชื่อพนักงาน")
    if amount <= 0:
        errors.append("กรุณากรอกค่าน้ำมัน")
    if mileage and last and mileage < last:
        errors.append(f"เลขไมล์ ({mileage:,}) ต่ำกว่าครั้งล่าสุด ({last:,}) กรุณาตรวจสอบ")
    if errors:
        for e in errors:
            st.error(e)
    else:
        try:
            tab = append_record(date, plate, person, detail, int(mileage),
                                float(amount), float(liters), fuel_type, tab)
            st.success(f"บันทึกลงแท็บ {tab} เรียบร้อย")
            st.toast("บันทึกแล้ว", icon="✅")
        except Exception as e:  # noqa: BLE001
            st.error(str(e))
