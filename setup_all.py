#!/usr/bin/env python3
"""ติดตั้งและตั้งค่าครั้งเดียวจบ (ใช้ได้ทั้ง Windows / Mac / Linux / Codespaces)

วิธีใช้ (ในโฟลเดอร์เดียวกับ app.py):
    python setup_all.py

สิ่งที่ทำ:
  1. ตรวจเวอร์ชัน Python (ต้อง 3.10 ขึ้นไป)
  2. สร้าง .venv และติดตั้งแพ็กเกจทั้งหมดจาก requirements.txt
  3. ถ้ามีไฟล์ key.json (ไฟล์ key ของ Service Account) จะสร้าง .streamlit/secrets.toml ให้
     (ถามแค่ ID ของชีตกับชื่อแท็บ) แล้วลบ key.json ทิ้ง
  4. ทดสอบเชื่อม Google Sheet และแสดงรายชื่อแท็บ
  5. บอกคำสั่งรันแอป

ตัวเลือก: --sheet-id ID  --tabs "ชื่อ1,ชื่อ2"  --skip-install  --keep-key
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
SECRETS = ROOT / ".streamlit" / "secrets.toml"
KEY = ROOT / "key.json"


def say(msg: str) -> None:
    print(f"\n==> {msg}", flush=True)


def venv_python() -> Path:
    sub = "Scripts/python.exe" if sys.platform.startswith("win") else "bin/python"
    return VENV / sub


def install() -> None:
    say("สร้างสภาพแวดล้อม .venv และติดตั้งแพ็กเกจ (ครั้งแรกใช้เวลาสักครู่)")
    if not venv_python().exists():
        venv.EnvBuilder(with_pip=True).create(VENV)
    py = str(venv_python())
    subprocess.check_call([py, "-m", "pip", "install", "--upgrade", "pip", "-q"])
    subprocess.check_call([py, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])


def has_service_account() -> bool:
    return SECRETS.exists() and "[gcp_service_account]" in SECRETS.read_text(encoding="utf-8")


def write_secrets(sheet_id: str, tabs: list[str]) -> None:
    key = json.loads(KEY.read_text(encoding="utf-8"))
    lines = ["[sheet]", f"spreadsheet_id = {json.dumps(sheet_id)}"]
    lines.append("worksheets = " + json.dumps(tabs, ensure_ascii=False))
    lines += ["", "[gcp_service_account]"]
    lines += [f"{k} = {json.dumps(v)}" for k, v in key.items()]
    SECRETS.parent.mkdir(exist_ok=True)
    SECRETS.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        SECRETS.chmod(0o600)
    except OSError:
        pass
    print(f"สร้าง {SECRETS.relative_to(ROOT)} แล้ว (อีเมล Service Account: {key.get('client_email')})")


def extract_id(text: str) -> str:
    """รับได้ทั้ง ID เปล่าๆ หรือ URL ของชีตทั้งลิงก์"""
    text = text.strip()
    if "/d/" in text:
        text = text.split("/d/")[1].split("/")[0]
    return text


def make_secrets(args) -> None:
    if has_service_account():
        say("พบ .streamlit/secrets.toml ที่ตั้งค่าไว้แล้ว ข้ามขั้นสร้างไฟล์")
        return
    if not KEY.exists():
        say("ยังไม่มี key.json จึงยังไม่สร้าง secrets.toml (แอปจะรันในโหมดทดลอง)")
        print("ถ้าจะเชื่อม Google Sheet ให้วางไฟล์ key ของ Service Account ชื่อ key.json ไว้ข้าง app.py แล้วรันสคริปต์นี้อีกครั้ง")
        return
    say("สร้าง .streamlit/secrets.toml จาก key.json")
    sheet_id = extract_id(args.sheet_id or input("วาง ID หรือลิงก์ของ Google Sheet: "))
    tabs_raw = args.tabs or input('ชื่อแท็บ คั่นด้วยจุลภาค เช่น รัฐพร ชูเลิศ,นัทธ์ดนัย ภู่วนิช : ')
    tabs = [t.strip() for t in tabs_raw.split(",") if t.strip()]
    if not sheet_id or not tabs:
        sys.exit("ต้องระบุทั้ง ID ชีตและชื่อแท็บอย่างน้อย 1 ชื่อ")
    write_secrets(sheet_id, tabs)
    if not args.keep_key:
        KEY.unlink()
        print("ลบ key.json แล้ว (ข้อมูลอยู่ใน secrets.toml ซึ่งถูกกันไม่ให้ขึ้น git)")


def check_connection() -> None:
    if not has_service_account():
        return
    say("ทดสอบเชื่อมต่อ Google Sheet")
    code = (
        "import tomllib, gspread\n"
        "from google.oauth2.service_account import Credentials as C\n"
        f"s = tomllib.load(open(r'{SECRETS}', 'rb'))\n"
        "c = C.from_service_account_info(s['gcp_service_account'], scopes=['https://www.googleapis.com/auth/spreadsheets'])\n"
        "ss = gspread.authorize(c).open_by_key(s['sheet']['spreadsheet_id'])\n"
        "have = [w.title for w in ss.worksheets()]\n"
        "want = s['sheet'].get('worksheets') or [s['sheet'].get('worksheet', '')]\n"
        "print('แท็บในชีต:', have)\n"
        "miss = [t for t in want if t not in have]\n"
        "print('ครบทุกแท็บที่ตั้งไว้' if not miss else 'ไม่พบแท็บ: %s (ชื่อต้องตรงทุกตัวอักษร)' % miss)\n"
    )
    r = subprocess.run([str(venv_python()), "-c", code], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        err = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "ไม่ทราบสาเหตุ"
        print("เชื่อมต่อไม่สำเร็จ:", err)
        print("ตรวจ: 1) เปิดใช้ Google Sheets API แล้ว  2) แชร์ชีตให้อีเมล Service Account เป็น Editor  3) ID ชีตถูกต้อง")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet-id")
    ap.add_argument("--tabs")
    ap.add_argument("--skip-install", action="store_true")
    ap.add_argument("--keep-key", action="store_true")
    args = ap.parse_args()

    if sys.version_info < (3, 10):
        sys.exit(f"ต้องใช้ Python 3.10 ขึ้นไป (เครื่องนี้คือ {sys.version.split()[0]})")
    if not (ROOT / "app.py").exists():
        sys.exit("ไม่พบ app.py: วางสคริปต์นี้ไว้ในโฟลเดอร์เดียวกับ app.py")

    if not args.skip_install:
        install()
    make_secrets(args)
    if not args.skip_install:
        check_connection()

    activate = r".venv\Scripts\activate" if sys.platform.startswith("win") else "source .venv/bin/activate"
    say("เสร็จแล้ว รันแอปด้วย:")
    print(f"    {activate}\n    streamlit run app.py")


if __name__ == "__main__":
    main()