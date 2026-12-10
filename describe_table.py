import json
import unicodedata
import requests

url = "https://opendata.moph.go.th/api/report_data"

payload = {
    "tableName": "s_death_diag_sex_age",
    "year": "2568",
    "province": "62",
    "type": "json",
}


def pad_thai(text, width):
  text = str(text)
  visible_len = sum(
      1 for c in text if unicodedata.category(c) not in ("Mn", "Mc", "Me")
  )
  return text + " " * max(0, width - visible_len)


try:
  response = requests.post(url, json=payload)
  response.raise_for_status()
  data = response.json()

  rows = []
  if isinstance(data, list) and len(data) > 0:
    rows = data
  elif isinstance(data, dict) and "data" in data and len(data["data"]) > 0:
    rows = data["data"]

  if rows:
    sample_row = rows[0]
    columns = list(sample_row.keys())

    print(
        f"\n✅ พบทั้งหมด {len(columns)} Columns (ดึงมา {len(rows):,} แถว)"
        " โครงสร้างตารางดังนี้:\n"
    )

    # วาดหัวตาราง
    border = "+" + "-" * 6 + "+" + "-" * 26 + "+" + "-" * 38 + "+"
    print(border)
    print(
        f"| {'ลำดับ':^4} | {pad_thai('ชื่อคอลัมน์ (Column)', 24)} |"
        f" {pad_thai('ตัวอย่างข้อมูล (แถวที่ 1)', 36)} |"
    )
    print(border)

    # วาดข้อมูลทีละแถว
    for idx, col in enumerate(columns, start=1):
      val = str(sample_row.get(col, ""))
      # ตัดข้อความถ้ายาวเกินช่องตาราง
      if len(val) > 33:
        val = val[:33] + "..."

      col_str = pad_thai(col, 24)
      val_str = pad_thai(val, 36)
      print(f"| {idx:^4} | {col_str} | {val_str} |")

    print(border + "\n")

  else:
    print("⚠️ ไม่พบข้อมูล API ตอบกลับมาดังนี้:")
    print(json.dumps(data, indent=2, ensure_ascii=False))

except Exception as e:
  print(f"❌ เกิดข้อผิดพลาด: {e}")
