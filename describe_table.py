import unicodedata
import requests

host = "opendata" + ".moph.go.th"
endpoint = "/api/report_schema"
TABLE_NAME = "s_opd_all"

full_url = f"https://{host}{endpoint}/{TABLE_NAME}"
headers = {"accept": "*/*"}


def pad_thai(text, width):
  text = str(text).replace("\n", " ").strip()
  visible_len = sum(
      1 for c in text if unicodedata.category(c) not in ("Mn", "Mc", "Me")
  )
  return text + " " * max(0, width - visible_len)


print(f"⏳ กำลังดึง Schema จาก: {full_url} ...")

try:
  response = requests.get(full_url, headers=headers, timeout=15)
  response.raise_for_status()
  data = response.json()

  schema_list = (
      data
      if isinstance(data, list)
      else data.get("data", []) if isinstance(data, dict) else []
  )

  if not schema_list:
    print(f"⚠️ ไม่พบข้อมูล Schema: {data}")
    exit()

  print(
      f"\n✅ พบโครงสร้างตาราง '{TABLE_NAME}' ทั้งหมด {len(schema_list)} คอลัมน์:\n"
  )

  # กำหนดความกว้างช่องให้พอดีหน้าจอ Terminal (รวมกว้างประมาณ 98 ตัวอักษร)
  border = (
      "+"
      + "-" * 6
      + "+"
      + "-" * 18
      + "+"
      + "-" * 10
      + "+"
      + "-" * 15
      + "+"
      + "-" * 45
      + "+"
  )
  print(border)
  print(
      f"| {'ลำดับ':^4} | {pad_thai('COLUMN_NAME', 16)} |"
      f" {pad_thai('NULL', 8)} | {pad_thai('TYPE', 13)} |"
      f" {pad_thai('COLUMN_COMMENT', 43)} |"
  )
  print(border)

  for idx, item in enumerate(schema_list, start=1):
    col_name = str(item.get("COLUMN_NAME", "-")).strip()
    is_null = str(item.get("IS_NULLABLE", "-")).strip()
    col_type = str(item.get("COLUMN_TYPE", "-")).strip()
    comment = str(item.get("COLUMN_COMMENT", "-")).replace("\n", " ").strip()

    if len(col_name) > 15:
      col_name = col_name[:14] + "…"
    if len(comment) > 41:
      comment = comment[:40] + "…"

    print(
        f"| {idx:^4} | {pad_thai(col_name, 16)} | {is_null:^8} |"
        f" {pad_thai(col_type, 13)} | {pad_thai(comment, 43)} |"
    )

  print(border + "\n")

except Exception as e:
  print(f"❌ เกิดข้อผิดพลาด: {e}")
