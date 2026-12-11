import re

import pandas as pd
import plotly.express as px
import streamlit as st

from data import REFRESH_SECONDS, load_data, summarize
from ui import back_home, inject_css

PALETTE = ["#2E7D32", "#1565C0", "#E8761B", "#8E24AA", "#00838F", "#C62828"]
PERIODS = ["ทั้งหมด", "เดือนนี้", "เดือนที่แล้ว", "3 เดือนล่าสุด", "6 เดือนล่าสุด"]

inject_css()
back_home()
st.title("📊 แดชบอร์ดค่าน้ำมัน")


def fmt(v, nd=0) -> str:
    return "-" if v is None or pd.isna(v) else f"{v:,.{nd}f}"


def style(fig, title: str):
    fig.update_layout(title=title, height=340, margin=dict(l=8, r=8, t=52, b=8), legend_title_text="")
    # แกน x ที่เป็นเดือน (เช่น 2026-12) ต้องเป็นหมวดหมู่ ไม่งั้น Plotly ตีความเป็นวันที่แล้วแกนเพี้ยน
    xs = [x for tr in fig.data if getattr(tr, "x", None) is not None for x in tr.x]
    if xs and all(isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}", x) for x in xs):
        fig.update_xaxes(type="category", title_text="เดือน")
    return fig


def apply_period(df: pd.DataFrame, label: str) -> pd.DataFrame:
    today = pd.Timestamp.now(tz="Asia/Bangkok").tz_localize(None).normalize()
    first = today.replace(day=1)
    if label == "เดือนนี้":
        return df[df["วันที่"] >= first]
    if label == "เดือนที่แล้ว":
        return df[(df["วันที่"] >= first - pd.DateOffset(months=1)) & (df["วันที่"] < first)]
    if label in ("3 เดือนล่าสุด", "6 เดือนล่าสุด"):
        n = int(label.split()[0])
        return df[df["วันที่"] >= first - pd.DateOffset(months=n - 1)]
    return df


def kpi_rows(s: dict) -> None:
    with st.container(key="kpi_grid_person"):
        a, b, c = st.columns(3)
        a.metric("ค่าน้ำมันรวม (บาท)", fmt(s["ยอดเงิน"]))
        b.metric("ปริมาณรวม (ลิตร)", fmt(s["ลิตร"], 1))
        c.metric("ราคาเฉลี่ย (บาท/ลิตร)", fmt(s["ราคาเฉลี่ย"], 2))
        d, e, f = st.columns(3)
        d.metric("ระยะทางรวม (กม.)", fmt(s["ระยะทาง"]))
        e.metric("อัตราสิ้นเปลือง (กม./ลิตร)", fmt(s["กม_ต่อลิตร"], 2))
        f.metric("ต้นทุน (บาท/กม.)", fmt(s["บาท_ต่อกม"], 2))


@st.fragment(run_every=REFRESH_SECONDS)
def dashboard():
    try:
        df = load_data()
    except Exception as e:  # noqa: BLE001
        st.error(f"เชื่อมต่อ Google Sheet ไม่ได้: {e}")
        return
    if df.empty:
        st.info("ยังไม่มีข้อมูล")
        return

    period = st.selectbox("ช่วงเวลา", PERIODS)
    df = apply_period(df, period)
    if df.empty:
        st.warning("ไม่มีข้อมูลในช่วงที่เลือก")
        return

    persons = sorted(df["พนักงาน"].unique())
    cmap = {p: PALETTE[i % len(PALETTE)] for i, p in enumerate(persons)}
    tab_one, tab_cmp = st.tabs(["👤 รายบุคคล", "⚖️ เปรียบเทียบ"])

    # ================= รายบุคคล =================
    with tab_one:
        who = st.radio("เลือกพนักงาน", persons, horizontal=True)
        d = df[df["พนักงาน"] == who]
        kpi_rows(summarize(d))

        a, b = st.columns(2)
        m = d.groupby("เดือน", as_index=False)["จำนวนเงิน"].sum()
        a.plotly_chart(style(px.bar(m, x="เดือน", y="จำนวนเงิน", text_auto=",.0f",
                                    color_discrete_sequence=[cmap[who]]), "ค่าน้ำมันรายเดือน (บาท)"))
        m2 = d.groupby("เดือน", as_index=False)["ระยะทาง"].sum()
        b.plotly_chart(style(px.bar(m2, x="เดือน", y="ระยะทาง", text_auto=",.0f",
                                    color_discrete_sequence=[cmap[who]]), "ระยะทางรายเดือน (กม.)"))

        c, e = st.columns(2)
        f = d.dropna(subset=["กม_ต่อลิตร"]).sort_values("วันที่")
        if f.empty:
            c.caption("ยังไม่มีข้อมูลเพียงพอคำนวณอัตราสิ้นเปลือง (ต้องมีการเติมน้ำมันอย่างน้อย 2 ครั้ง)")
        else:
            c.plotly_chart(style(px.line(f, x="วันที่", y="กม_ต่อลิตร", color="ทะเบียนรถ", markers=True),
                                 "อัตราสิ้นเปลืองแต่ละครั้งที่เติม (กม./ลิตร)"))
        p = d[d["ราคาต่อลิตร"].notna()].sort_values("วันที่")
        if not p.empty:
            e.plotly_chart(style(px.line(p, x="วันที่", y="ราคาต่อลิตร", markers=True,
                                         color_discrete_sequence=[cmap[who]]), "ราคาต่อลิตรตามวันที่เติม (บาท)"))
        if d["ทะเบียนรถ"].nunique() > 1:
            pie = d.groupby("ทะเบียนรถ", as_index=False)["จำนวนเงิน"].sum()
            st.plotly_chart(style(px.pie(pie, names="ทะเบียนรถ", values="จำนวนเงิน", hole=0.45),
                                  "สัดส่วนค่าน้ำมันแยกตามรถ"))

    # ================= เปรียบเทียบ =================
    with tab_cmp:
        dim = st.radio("เปรียบเทียบตาม", ["พนักงาน", "ทะเบียนรถ"], horizontal=True,
                       index=0 if len(persons) >= 2 else 1)
        items = sorted(df[dim].unique())
        if len(items) < 2:
            st.info(f"ต้องมี{dim}อย่างน้อย 2 รายการในช่วงเวลาที่เลือกจึงจะเปรียบเทียบได้")
            return
        cmap2 = {p: PALETTE[i % len(PALETTE)] for i, p in enumerate(items)}
        sel = st.multiselect("เลือกที่จะเปรียบเทียบ", items, default=items[:2])
        if len(sel) < 2:
            st.info("เลือกอย่างน้อย 2 รายการ")
            return
        d = df[df[dim].isin(sel)]
        sums = {n: summarize(d[d[dim] == n]) for n in sel}

        for col, n in zip(st.columns(len(sel)), sel):
            with col:
                st.subheader(n)
                st.metric("ค่าน้ำมันรวม (บาท)", fmt(sums[n]["ยอดเงิน"]))
                st.metric("ระยะทางรวม (กม.)", fmt(sums[n]["ระยะทาง"]))
                st.metric("อัตราสิ้นเปลือง (กม./ลิตร)", fmt(sums[n]["กม_ต่อลิตร"], 2))
                st.metric("ต้นทุน (บาท/กม.)", fmt(sums[n]["บาท_ต่อกม"], 2))

        table = pd.DataFrame({
            n: {
                "ค่าน้ำมันรวม (บาท)": fmt(s["ยอดเงิน"]),
                "ปริมาณรวม (ลิตร)": fmt(s["ลิตร"], 1),
                "ราคาเฉลี่ย (บาท/ลิตร)": fmt(s["ราคาเฉลี่ย"], 2),
                "ระยะทางรวม (กม.)": fmt(s["ระยะทาง"]),
                "อัตราสิ้นเปลือง (กม./ลิตร)": fmt(s["กม_ต่อลิตร"], 2),
                "ต้นทุน (บาท/กม.)": fmt(s["บาท_ต่อกม"], 2),
                "จำนวนครั้งที่เติม": f"{s['ครั้งที่เติม']:,}",
            }
            for n, s in sums.items()
        })
        st.dataframe(table)

        a, b = st.columns(2)
        m = d.groupby(["เดือน", dim], as_index=False)["จำนวนเงิน"].sum()
        a.plotly_chart(style(px.bar(m, x="เดือน", y="จำนวนเงิน", color=dim, barmode="group",
                                    color_discrete_map=cmap2), "ค่าน้ำมันรายเดือน (บาท)"))
        m2 = d.groupby(["เดือน", dim], as_index=False)["ระยะทาง"].sum()
        m2 = m2[m2["ระยะทาง"] > 0]
        if not m2.empty:
            b.plotly_chart(style(px.bar(m2, x="เดือน", y="ระยะทาง", color=dim, barmode="group",
                                        color_discrete_map=cmap2), "ระยะทางรายเดือน (กม.)"))

        c, e = st.columns(2)
        eff = pd.DataFrame({dim: sel, "กม./ลิตร": [sums[n]["กม_ต่อลิตร"] for n in sel]}).dropna()
        if not eff.empty:
            c.plotly_chart(style(px.bar(eff, x=dim, y="กม./ลิตร", color=dim, text_auto=".2f",
                                        color_discrete_map=cmap2), "อัตราสิ้นเปลืองเฉลี่ย (กม./ลิตร)"))
        cum = d[d["จำนวนเงิน"].notna()].sort_values("วันที่").copy()
        cum["ยอดสะสม"] = cum.groupby(dim)["จำนวนเงิน"].cumsum()
        e.plotly_chart(style(px.line(cum, x="วันที่", y="ยอดสะสม", color=dim,
                                     color_discrete_map=cmap2), "ค่าน้ำมันสะสม (บาท)"))


dashboard()
