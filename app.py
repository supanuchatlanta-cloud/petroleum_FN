import hmac

import streamlit as st

st.set_page_config(page_title="ค่าน้ำมันบริษัท", page_icon="⛽", layout="wide")


def password_gate() -> None:
    """ถ้าตั้ง [app] password ใน secrets จะต้องกรอกรหัสผ่านก่อนเข้าใช้งาน"""
    try:
        pwd = str(st.secrets["app"]["password"])
    except Exception:
        return
    if st.session_state.get("authed"):
        return
    st.title("🔒 เข้าสู่ระบบ")
    typed = st.text_input("รหัสผ่าน", type="password")
    if typed and hmac.compare_digest(typed, pwd):
        st.session_state["authed"] = True
        st.rerun()
    elif typed:
        st.error("รหัสผ่านไม่ถูกต้อง")
    st.stop()


password_gate()

pg = st.navigation(
    [
        st.Page("home_page.py", title="หน้าหลัก", icon="🏠", default=True),
        st.Page("table_page.py", title="ตารางข้อมูล", icon="📋", url_path="table"),
        st.Page("add_page.py", title="เพิ่มรายการ", icon="➕", url_path="add"),
        st.Page("dashboard_page.py", title="แดชบอร์ด", icon="📊", url_path="dashboard"),
    ],
    position="hidden",
)
pg.run()
