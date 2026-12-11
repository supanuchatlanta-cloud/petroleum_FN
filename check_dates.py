"""วินิจฉัย: ดูค่าวันที่ดิบที่แอปได้รับจาก Google Sheet (รัน: python check_dates.py)"""
import tomllib, gspread
from google.oauth2.service_account import Credentials
s = tomllib.load(open(".streamlit/secrets.toml", "rb"))
c = Credentials.from_service_account_info(s["gcp_service_account"], scopes=["https://www.googleapis.com/auth/spreadsheets"])
sh = gspread.authorize(c).open_by_key(s["sheet"]["spreadsheet_id"])
for t in s["sheet"].get("worksheets", [s["sheet"].get("worksheet")]):
    r = sh.values_batch_get(["'%s'!A1:A8" % t], params={"valueRenderOption": "UNFORMATTED_VALUE", "dateTimeRenderOption": "SERIAL_NUMBER"})
    f = sh.values_batch_get(["'%s'!A1:A8" % t], params={"valueRenderOption": "FORMATTED_VALUE"})
    print("==", t)
    print(" ดิบ  :", [v[0] if v else None for v in r["valueRanges"][0].get("values", [])])
    print(" แสดงผล:", [v[0] if v else None for v in f["valueRanges"][0].get("values", [])])