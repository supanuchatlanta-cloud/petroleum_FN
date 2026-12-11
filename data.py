"""เชื่อมต่อ Google Sheets และเตรียมข้อมูลบันทึกค่าน้ำมัน

โครงสร้างชีต: 1 แท็บต่อ 1 คน (หรือแท็บเดียวรวมทุกคน) 1 แถวต่อการเติมน้ำมัน 1 ครั้ง
แถวแรกเป็นหัวคอลัมน์ตาม RAW_COLS  (ค่าซ่อมบำรุงไม่นับรวม)
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import gspread
import numpy as np
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
REFRESH_SECONDS = 15  # ความถี่รีเฟรชข้อมูลอัตโนมัติ (วินาที)
DEFAULT_TAB = "บันทึกน้ำมัน"
DEMO_FILE = Path(__file__).with_name("demo_data.xlsx")

RAW_COLS = ["วันที่", "ทะเบียนรถ", "ชื่อพนักงาน", "รายละเอียด", "เลขไมล์", "ค่าน้ำมัน", "ลิตร", "ชนิดน้ำมัน"]
NUM_COLS = ["เลขไมล์", "ค่าน้ำมัน", "ลิตร"]


# ---------------------------------------------------------------- เชื่อมต่อ
def has_credentials() -> bool:
    """True เมื่อตั้งค่า secrets สำหรับ Google Sheets ครบ (ไม่ใช่โหมดทดลอง)"""
    try:
        return "gcp_service_account" in st.secrets and "spreadsheet_id" in st.secrets["sheet"]
    except Exception:
        return False


def sheet_url() -> str | None:
    if not has_credentials():
        return None
    return f"https://docs.google.com/spreadsheets/d/{st.secrets['sheet']['spreadsheet_id']}"


@st.cache_resource
def _spreadsheet():
    creds = Credentials.from_service_account_info(
        dict(st.secrets["gcp_service_account"]), scopes=SCOPES
    )
    return gspread.authorize(creds).open_by_key(st.secrets["sheet"]["spreadsheet_id"])


@st.cache_resource
def _worksheet(title: str):
    return _spreadsheet().worksheet(title)


def _demo_raw() -> dict[str, list[list]]:
    """โหมดทดลอง: อ่านจาก demo_data.xlsx ทุกชีตในไฟล์ถือเป็น 1 แท็บ"""
    if not DEMO_FILE.exists():
        return {}
    out = {}
    for name, df in pd.read_excel(DEMO_FILE, sheet_name=None, header=None).items():
        out[str(name)] = [
            ["" if pd.isna(v) else (v.strftime("%d/%m/%Y") if hasattr(v, "strftime") else v) for v in r]
            for r in df.itertuples(index=False)
        ]
    return out


def sheet_tabs() -> list[str]:
    """รายชื่อแท็บที่อ่าน: ตั้งใน secrets เป็น worksheets = ["ชื่อ1","ชื่อ2"] (1 แท็บต่อ 1 คน)
    หรือ worksheet = "ชื่อแท็บเดียว" """
    if not has_credentials():
        return list(_demo_raw().keys())
    cfg = st.secrets["sheet"]
    tabs = cfg.get("worksheets")
    return [str(t) for t in tabs] if tabs else [str(cfg.get("worksheet", DEFAULT_TAB))]


def _fetch_raw() -> dict[str, list[list]]:
    if not has_credentials():
        return _demo_raw()
    tabs = sheet_tabs()
    # ดึงทุกแท็บในคำขอเดียว ประหยัดโควตา Google API
    res = _spreadsheet().values_batch_get(
        ["'" + t.replace("'", "''") + "'!A:H" for t in tabs],
        params={"valueRenderOption": "UNFORMATTED_VALUE", "dateTimeRenderOption": "SERIAL_NUMBER"},
    )
    return {t: vr.get("values", []) for t, vr in zip(tabs, res.get("valueRanges", []))}


# ------------------------------------------------------------- เตรียมข้อมูล
DERIVED = ["พนักงาน", "เดือน", "จำนวนเงิน", "จำนวนลิตร", "ราคาต่อลิตร",
           "ไมล์ผิดปกติ", "ระยะทาง", "กม_ระหว่างเติม", "กม_ต่อลิตร"]


def _empty() -> pd.DataFrame:
    return pd.DataFrame(columns=RAW_COLS + DERIVED)


def _to_date(s: pd.Series) -> pd.Series:
    s = s.astype(str).str.strip()
    d = pd.to_datetime(s, format="%d/%m/%Y", errors="coerce")
    d = d.fillna(pd.to_datetime(s.str[:10], format="%Y-%m-%d", errors="coerce"))
    num = pd.to_numeric(s, errors="coerce")  # เผื่อได้เลขลำดับวันที่ของชีต
    serial = pd.to_datetime("1899-12-30") + pd.to_timedelta(num.where(num.between(30000, 80000)), unit="D")
    return d.fillna(serial)


def build_df(raw: dict[str, list[list]]) -> pd.DataFrame:
    frames = []
    for tab, rows in raw.items():
        if len(rows) < 2:
            continue
        header = [str(h).strip() for h in rows[0]]
        n = len(header)
        f = pd.DataFrame([(list(r) + [""] * n)[:n] for r in rows[1:]], columns=header)
        f = f.loc[:, ~f.columns.duplicated()]
        for c in RAW_COLS:
            if c not in f.columns:
                f[c] = ""
        f = f[RAW_COLS].copy()
        f["แท็บ"] = tab
        frames.append(f)
    if not frames:
        return _empty()
    df = pd.concat(frames, ignore_index=True)
    if len(raw) > 1:  # แยกชีตต่อคน: ใช้ชื่อแท็บเป็นชื่อพนักงาน
        df["ชื่อพนักงาน"] = df["แท็บ"]
    df = df.drop(columns=["แท็บ"])
    df["_ord"] = range(len(df))

    df["วันที่"] = _to_date(df["วันที่"])
    for c in ["ทะเบียนรถ", "ชื่อพนักงาน", "รายละเอียด", "ชนิดน้ำมัน"]:
        df[c] = df[c].astype(str).str.strip().replace({"nan": "", "None": ""})
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "", regex=False), errors="coerce")

    df = df[df["ทะเบียนรถ"].ne("") & df["วันที่"].notna() & df["ค่าน้ำมัน"].notna()].copy()
    if df.empty:
        return _empty()
    df = df.sort_values(["ทะเบียนรถ", "วันที่", "_ord"]).reset_index(drop=True)

    # ถ้าไม่ได้กรอกชื่อพนักงาน ใช้ "รถ <ทะเบียน>" แทน
    df["พนักงาน"] = np.where(df["ชื่อพนักงาน"].ne(""), df["ชื่อพนักงาน"], "รถ " + df["ทะเบียนรถ"])
    df["เดือน"] = df["วันที่"].dt.to_period("M").astype(str)
    df["จำนวนเงิน"] = df["ค่าน้ำมัน"]
    df["จำนวนลิตร"] = df["ลิตร"]
    df["ราคาต่อลิตร"] = (df["จำนวนเงิน"] / df["จำนวนลิตร"]).where(df["จำนวนลิตร"] > 0)

    # เลขไมล์ที่ลดลงจากครั้งก่อน = น่าจะพิมพ์ผิด → ไม่นำไปคำนวณ แต่แจ้งเตือนให้แก้
    by_plate = df["ทะเบียนรถ"]
    m = df["เลขไมล์"]
    runmax = m.groupby(by_plate).transform(lambda s: s.cummax().shift())
    df["ไมล์ผิดปกติ"] = m.notna() & runmax.notna() & (m < runmax)
    m_ok = m.where(~df["ไมล์ผิดปกติ"])

    # ระยะทางตั้งแต่การเติมครั้งก่อน (ต้องมีเลขไมล์ทั้งสองครั้งติดกัน)
    km = m_ok - m_ok.groupby(by_plate).shift()
    df["ระยะทาง"] = km.where((km > 0) & (km < 1500))
    # อัตราสิ้นเปลืองแบบเติมเต็มถัง: ระยะทางตั้งแต่เติมครั้งก่อน ÷ ลิตรที่เติมครั้งนี้
    eff = (df["ระยะทาง"] / df["จำนวนลิตร"]).where(df["จำนวนลิตร"] > 0)
    df["กม_ต่อลิตร"] = eff.where(eff.between(2, 100))
    df["กม_ระหว่างเติม"] = df["ระยะทาง"].where(df["กม_ต่อลิตร"].notna())
    return df.drop(columns=["_ord"])


@st.cache_data(ttl=10, show_spinner=False)
def load_data() -> pd.DataFrame:
    return build_df(_fetch_raw())


def summarize(d: pd.DataFrame) -> dict:
    money = d["จำนวนเงิน"].sum()
    liters = d["จำนวนลิตร"].sum()
    dist = d["ระยะทาง"].sum()
    money_d = d.loc[d["ระยะทาง"].notna(), "จำนวนเงิน"].sum()  # เฉพาะแถวที่รู้ระยะทาง
    e = d[d["กม_ต่อลิตร"].notna()]
    e_l = e["จำนวนลิตร"].sum()
    return {
        "ยอดเงิน": money,
        "ลิตร": liters,
        "ราคาเฉลี่ย": d["จำนวนเงิน"][d["จำนวนลิตร"] > 0].sum() / liters if liters > 0 else np.nan,
        "ระยะทาง": dist,
        "กม_ต่อลิตร": e["กม_ระหว่างเติม"].sum() / e_l if e_l > 0 else np.nan,
        "บาท_ต่อกม": money_d / dist if dist > 0 else np.nan,
        "ครั้งที่เติม": int(len(d)),
    }


# ------------------------------------------------------------------ บันทึก
def append_record(date: dt.date, plate: str, person: str, detail: str, mileage: int,
                  amount: float, liters: float, fuel_type: str, tab: str | None = None) -> str:
    """เพิ่ม 1 แถวต่อท้ายแท็บที่ระบุ (ไม่ระบุ = แท็บแรก) คืนชื่อแท็บที่บันทึก"""
    if not has_credentials():
        raise RuntimeError("โหมดทดลอง: ยังไม่ได้เชื่อม Google Sheet จึงบันทึกจริงไม่ได้")
    tabs = sheet_tabs()
    tab = tab or tabs[0]
    if tab not in tabs:
        raise RuntimeError(f"ไม่พบแท็บ {tab}")
    ws = _worksheet(tab)
    ws.append_row(
        [date.strftime("%d/%m/%Y"), plate, person, detail, mileage or "", amount, liters or "", fuel_type],
        value_input_option="USER_ENTERED",
        table_range="A1",
    )
    load_data.clear()
    return ws.title