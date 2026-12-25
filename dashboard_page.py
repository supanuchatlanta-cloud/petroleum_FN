import re

import pandas as pd
import plotly.express as px
import streamlit as st

from data import REFRESH_SECONDS, load_data, summarize
from ui import back_home, inject_css

PALETTE = ["#C62828", "#1565C0", "#E8761B", "#8E24AA", "#00838F", "#2E7D32"]  # แดง, น้ำเงิน, ส้ม, ม่วง, เขียวน้ำเงิน, เขียว
PERIODS = ["ทั้งหมด", "เดือนนี้", "เดือนที่แล้ว", "3 เดือนล่าสุด", "6 เดือนล่าสุด"]

inject_css()
back_home()
st.title("📊 แดชบอร์ดค่าน้ำมัน")


def fmt(v, nd=0) -> str:
    return "-" if v is None or pd.isna(v) else f"{v:,.{nd}f}"


def style(fig, title: str):
    fig.update_layout(title=dict(text=title, font=dict(size=15)), height=340, margin=dict(l=8, r=8, t=52, b=8),
                      legend_title_text="", dragmode=False)
    # ล็อกไม่ให้ซูม/ลากโดยบังเอิญเวลาเลื่อนหน้าบนมือถือ
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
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
        a.metric("ค่าน้ำมันรวม (บาท)", fmt(s["ยอดเงิน"]), help="เงินที่จ่ายค่าน้ำมันทั้งหมดในช่วงที่เลือก")
        b.metric("ปริมาณรวม (ลิตร)", fmt(s["ลิตร"], 1), help="น้ำมันที่เติมทั้งหมดกี่ลิตร")
        c.metric("ราคาเฉลี่ย (บาท/ลิตร)", fmt(s["ราคาเฉลี่ย"], 2), help="เฉลี่ยแล้วจ่ายลิตรละกี่บาท")
        d, e, f = st.columns(3)
        d.metric("ระยะทางรวม (กม.)", fmt(s["ระยะทาง"]), help="ขับไปแล้วกี่กิโลเมตร (คำนวณจากเลขไมล์)")
        e.metric("วิ่งได้ (กม. ต่อ 1 ลิตร)", fmt(s["กม_ต่อลิตร"], 2), help="เติม 1 ลิตรวิ่งได้กี่กิโลเมตร ยิ่งมากยิ่งประหยัด")
        f.metric("ค่าน้ำมันต่อ 1 กม. (บาท)", fmt(s["บาท_ต่อกม"], 2), help="ขับ 1 กิโลเมตรเสียค่าน้ำมันกี่บาท ยิ่งน้อยยิ่งดี")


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
    df_all = df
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
        mm = df_all[df_all["พนักงาน"] == who].groupby("เดือน")["จำนวนเงิน"].sum().sort_index()
        if len(mm) >= 2 and mm.iloc[-2] > 0:
            chg = (mm.iloc[-1] / mm.iloc[-2] - 1) * 100
            st.caption(f"เดือนล่าสุด ({mm.index[-1]}): {mm.iloc[-1]:,.0f} บาท  "
                       f"{'▲' if chg > 0 else '▼'} {abs(chg):.0f}% จากเดือนก่อน ({mm.index[-2]}: {mm.iloc[-2]:,.0f} บาท)")
        elif len(mm) == 1:
            st.caption(f"เดือนล่าสุด ({mm.index[-1]}): {mm.iloc[-1]:,.0f} บาท")

        a, b = st.columns(2)
        m = d.groupby("เดือน", as_index=False)["จำนวนเงิน"].sum()
        fig_m = style(px.bar(m, x="เดือน", y="จำนวนเงิน", text_auto=",.0f",
                             color_discrete_sequence=[cmap[who]]), "แต่ละเดือนจ่ายค่าน้ำมันเท่าไหร่ (บาท)")
        if len(m) > 1:
            fig_m.add_hline(y=m["จำนวนเงิน"].mean(), line_dash="dash", line_color="#888",
                            annotation_text=f"เฉลี่ย {m['จำนวนเงิน'].mean():,.0f}", annotation_position="top left")
        a.plotly_chart(fig_m)
        a.caption("📖 แท่งสูง = เดือนนั้นจ่ายมาก เส้นประ = ค่าเฉลี่ยของทุกเดือน")
        m2 = d.groupby("เดือน", as_index=False)["ระยะทาง"].sum()
        b.plotly_chart(style(px.bar(m2, x="เดือน", y="ระยะทาง", text_auto=",.0f",
                                    color_discrete_sequence=[cmap[who]]), "แต่ละเดือนขับไปกี่กิโลเมตร"))
        b.caption("📖 แท่งสูง = เดือนนั้นขับไกล (ถ้าเลขไมล์ในชีตไม่ครบ แท่งจะต่ำกว่าความจริง)")

        c, e = st.columns(2)
        f = d.dropna(subset=["กม_ต่อลิตร"]).sort_values("วันที่")
        if f.empty:
            c.caption("ยังคำนวณไม่ได้ว่าเติม 1 ลิตรวิ่งได้กี่ กม. (ต้องเติมอย่างน้อย 2 ครั้งและมีเลขไมล์)")
        else:
            c.plotly_chart(style(px.line(f, x="วันที่", y="กม_ต่อลิตร", color="ทะเบียนรถ", markers=True,
                                         color_discrete_sequence=[cmap[who]] + [c for c in PALETTE if c != cmap[who]],
                                         labels={"กม_ต่อลิตร": "กม. ต่อลิตร"}),
                                 "เติม 1 ลิตรวิ่งได้กี่ กม. (ยิ่งสูงยิ่งประหยัด)"))
            c.caption("📖 จุดสูง = เติมรอบนั้นประหยัด จุดต่ำลงเรื่อยๆ อาจแปลว่ารถควรเข้าเช็ก")
        p = d[d["ราคาต่อลิตร"].notna()].sort_values("วันที่")
        if not p.empty:
            e.plotly_chart(style(px.line(p, x="วันที่", y="ราคาต่อลิตร", markers=True,
                                         color_discrete_sequence=[cmap[who]]), "ราคาน้ำมันที่เติม ลิตรละกี่บาท"))
            e.caption("📖 เส้นขึ้น = น้ำมันแพงขึ้นช่วงนั้น")
        ft = d[d["ชนิดน้ำมัน"].ne("")].groupby("ชนิดน้ำมัน", as_index=False)["จำนวนเงิน"].sum()
        if not ft.empty:
            st.plotly_chart(style(px.bar(ft, x="ชนิดน้ำมัน", y="จำนวนเงิน", text_auto=",.0f",
                                         color_discrete_sequence=[cmap[who]]), "จ่ายค่าน้ำมันแต่ละชนิดไปเท่าไหร่ (บาท)"))
            st.caption("📖 ชนิดไหนแท่งสูง = จ่ายให้ชนิดนั้นมากที่สุด")
        if d["ทะเบียนรถ"].nunique() > 1:
            pie = d.groupby("ทะเบียนรถ", as_index=False)["จำนวนเงิน"].sum()
            st.plotly_chart(style(px.pie(pie, names="ทะเบียนรถ", values="จำนวนเงิน", hole=0.45),
                                  "ค่าน้ำมันแยกตามรถแต่ละคัน"))
            st.caption("📖 ส่วนที่ใหญ่ = รถคันนั้นกินค่าน้ำมันมากกว่า")
        st.markdown("**รายการเติมล่าสุด 10 รายการ**")
        last = d.sort_values("วันที่", ascending=False, kind="stable").head(10)
        st.dataframe(last[["วันที่", "ทะเบียนรถ", "เลขไมล์", "จำนวนเงิน", "จำนวนลิตร", "ชนิดน้ำมัน", "ไมล์ผิดปกติ"]]
                     .assign(วันที่=lambda x: x["วันที่"].dt.strftime("%d/%m/%Y")), hide_index=True)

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
                st.metric("วิ่งได้ (กม. ต่อ 1 ลิตร)", fmt(sums[n]["กม_ต่อลิตร"], 2))
                st.metric("ค่าน้ำมันต่อ 1 กม. (บาท)", fmt(sums[n]["บาท_ต่อกม"], 2))

        table = pd.DataFrame({
            n: {
                "ค่าน้ำมันรวม (บาท)": fmt(s["ยอดเงิน"]),
                "ปริมาณรวม (ลิตร)": fmt(s["ลิตร"], 1),
                "ราคาเฉลี่ย (บาท/ลิตร)": fmt(s["ราคาเฉลี่ย"], 2),
                "ระยะทางรวม (กม.)": fmt(s["ระยะทาง"]),
                "วิ่งได้ (กม. ต่อ 1 ลิตร)": fmt(s["กม_ต่อลิตร"], 2),
                "ค่าน้ำมันต่อ 1 กม. (บาท)": fmt(s["บาท_ต่อกม"], 2),
                "จำนวนครั้งที่เติม": f"{s['ครั้งที่เติม']:,}",
            }
            for n, s in sums.items()
        })
        st.dataframe(table)
        lo = {k: min((n for n in sel if pd.notna(sums[n][k])), key=lambda n: sums[n][k], default=None)
              for k in ("ยอดเงิน", "บาท_ต่อกม")}
        hi = max((n for n in sel if pd.notna(sums[n]["กม_ต่อลิตร"])), key=lambda n: sums[n]["กม_ต่อลิตร"], default=None)
        notes = []
        if lo["ยอดเงิน"]: notes.append(f"ใช้เงินน้อยสุด: **{lo['ยอดเงิน']}**")
        if hi: notes.append(f"ประหยัดน้ำมันสุด (วิ่งได้ไกลสุดต่อลิตร): **{hi}**")
        if lo["บาท_ต่อกม"]: notes.append(f"ค่าน้ำมันต่อ กม. ถูกสุด: **{lo['บาท_ต่อกม']}**")
        if notes:
            st.success("  |  ".join(notes))

        a, b = st.columns(2)
        m = d.groupby(["เดือน", dim], as_index=False)["จำนวนเงิน"].sum()
        a.plotly_chart(style(px.bar(m, x="เดือน", y="จำนวนเงิน", color=dim, barmode="group",
                                    color_discrete_map=cmap2), "แต่ละเดือนจ่ายค่าน้ำมันเท่าไหร่ (บาท)"))
        a.caption("📖 แท่งคู่ในเดือนเดียวกัน: แท่งไหนสูงกว่า = คนนั้นจ่ายค่าน้ำมันมากกว่า")
        m2 = d.groupby(["เดือน", dim], as_index=False)["ระยะทาง"].sum()
        m2 = m2[m2["ระยะทาง"] > 0]
        if not m2.empty:
            b.plotly_chart(style(px.bar(m2, x="เดือน", y="ระยะทาง", color=dim, barmode="group",
                                        color_discrete_map=cmap2), "แต่ละเดือนขับไปกี่กิโลเมตร"))

        c, e = st.columns(2)
        eff = pd.DataFrame({dim: sel, "กม./ลิตร": [sums[n]["กม_ต่อลิตร"] for n in sel]}).dropna()
        if not eff.empty:
            c.plotly_chart(style(px.bar(eff, x=dim, y="กม./ลิตร", color=dim, text_auto=".2f",
                                        color_discrete_map=cmap2), "ใครประหยัดกว่า: เติม 1 ลิตรวิ่งได้กี่ กม."))
            c.caption("📖 แท่งสูงกว่า = ประหยัดกว่า (เติมน้ำมันเท่ากันวิ่งได้ไกลกว่า)")
        cum = d[d["จำนวนเงิน"].notna()].sort_values("วันที่").copy()
        cum["ยอดสะสม"] = cum.groupby(dim)["จำนวนเงิน"].cumsum()
        e.plotly_chart(style(px.line(cum, x="วันที่", y="ยอดสะสม", color=dim,
                                     color_discrete_map=cmap2), "ยอดค่าน้ำมันที่จ่ายรวมสะสมตามเวลา (บาท)"))
        e.caption("📖 เส้นที่ชันและอยู่สูงกว่า = ใช้เงินค่าน้ำมันเร็วและมากกว่า")
        per = d[d["จำนวนเงิน"].notna()].groupby(dim, as_index=False)["จำนวนเงิน"].mean()
        st.plotly_chart(style(px.bar(per, x=dim, y="จำนวนเงิน", color=dim, text_auto=",.0f",
                                     color_discrete_map=cmap2), "เติมน้ำมันครั้งละเฉลี่ยกี่บาท"))
        st.caption("📖 ยอดเงินเฉลี่ยต่อการเติม 1 ครั้ง ยิ่งแท่งสูง แปลว่าเติมครั้งละมากกว่า")


dashboard()