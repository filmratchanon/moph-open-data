import sqlite3
import unicodedata
import requests

url = "https://opendata.moph.go.th/api/report_data"

amp_kpt = {
    "01": "เมืองกำแพงเพชร",
    "02": "ไทรงาม",
    "03": "คลองลาน",
    "04": "ขาณุวรลักษบุรี",
    "05": "คลองขลุง",
    "06": "พรานกระต่าย",
    "07": "ลานกระบือ",
    "08": "ทรายทองวัฒนา",
    "09": "ปางศิลาทอง",
    "10": "บึงสามัคคี",
    "11": "โกสัมพีนคร",
}

COLORS = [
    "\033[91m",
    "\033[92m",
    "\033[93m",
    "\033[94m",
    "\033[95m",
    "\033[96m",
    "\033[31m",
    "\033[32m",
    "\033[33m",
    "\033[35m",
    "\033[36m",
]
RESET = "\033[0m"


def pad_thai(text, width):
  visible_len = sum(
      1 for c in text if unicodedata.category(c) not in ("Mn", "Mc", "Me")
  )
  return text + " " * max(0, width - visible_len)


all_rows = []
offset = 0
limit = 1000
target_year = "2570"
table_name = "s_bmi2year"  # เปลี่ยนชื่อตารางเป็น s_bmi2year

try:
  while True:
    payload = {
        "tableName": table_name,
        "year": target_year,
        "province": "62",
        "type": "json",
        "limit": limit,
        "offset": offset,
    }
    response = requests.post(url, json=payload)
    response.raise_for_status()
    data = response.json()

    rows = (
        data
        if isinstance(data, list)
        else data.get("data", []) if isinstance(data, dict) else []
    )
    if not rows:
      break
    all_rows.extend(rows)
    if len(rows) < limit:
      break
    offset += limit

  if not all_rows:
    print(f"⚠️ ยังไม่พบข้อมูลตาราง {table_name} ในปีงบประมาณ {target_year}")
    exit()

  # สร้าง SQLite ใน Memory
  conn = sqlite3.connect(":memory:")
  cursor = conn.cursor()

  columns = list(all_rows[0].keys())
  cols_def = ", ".join([f'"{col}" TEXT' for col in columns])
  cursor.execute(f"CREATE TABLE {table_name} ({cols_def})")

  placeholders = ", ".join(["?" for _ in columns])
  values = [[str(row.get(col, "")) for col in columns] for row in all_rows]
  cursor.executemany(f"INSERT INTO {table_name} VALUES ({placeholders})", values)

  # ตรวจสอบชื่อคอลัมน์ผลลัพธ์อัตโนมัติ (ตารางกลุ่ม BMI มักใช้ result หรือ result10)
  val_col = (
      "result10"
      if "result10" in columns
      else ("result" if "result" in columns else None)
  )
  if not val_col:
    print(f"⚠️ ไม่พบคอลัมน์ผลลัพธ์มาตรฐาน คอลัมน์ที่มีในตารางคือ: {columns}")
    exit()

  target_col = "target" if "target" in columns else "'0'"

  sql_query = f"""
    SELECT 
        SUBSTR(areacode, 3, 2) AS amp_code,
        SUM(CAST(COALESCE(NULLIF({target_col}, ''), '0') AS INTEGER)) AS total_target,
        SUM(CAST(COALESCE(NULLIF({val_col}, ''), '0') AS INTEGER)) AS total_result
    FROM {table_name}
    WHERE LENGTH(areacode) >= 4
    GROUP BY SUBSTR(areacode, 3, 2)
    ORDER BY amp_code ASC
    """

  cursor.execute(sql_query)
  results = cursor.fetchall()

  raw_total = sum(row[2] for row in results)
  if raw_total == 0:
    print(
        f"⚠️ ยังไม่พบยอดข้อมูล ({val_col} = 0) ในตาราง {table_name} ปีงบฯ"
        f" {target_year}"
    )
    exit()

  grand_total = raw_total
  max_val = max((row[2] for row in results), default=1) or 1

  chart_height = 15
  col_width = 9

  heights = []
  for code, target, val in results:
    h = int(round((val / max_val) * chart_height))
    heights.append(max(1, h) if val > 0 else 0)

  print(
      f"\n📊 กราฟแท่งข้อมูล {table_name} ({val_col}) จ.กำแพงเพชร ปีงบฯ"
      f" {target_year} (รวม {grand_total:,} ราย)\n"
  )

  for row in range(chart_height + 1, 0, -1):
    line = "  "
    for i, (code, target, val) in enumerate(results):
      h = heights[i]
      color = COLORS[i % len(COLORS)]
      if row == h + 1:
        val_str = f"{val:,}"
        line += f"{val_str:^{col_width}}"
      elif row <= h:
        bar_pad = " " * ((col_width - 4) // 2)
        bar_pad_r = " " * (col_width - 4 - len(bar_pad))
        line += f"{bar_pad}{color}████{RESET}{bar_pad_r}"
      else:
        line += " " * col_width
    print(line)

  print("  " + "─" * (col_width * len(results)))
  print("  " + "".join(f"{code:^{col_width}}" for code, _, _ in results))

  print("\n📌 รหัสอำเภอ (สัดส่วนรายอำเภอ):")
  legend_items = [
      f"{COLORS[i % len(COLORS)]}■{RESET} "
      + pad_thai(
          f"{code} = {amp_kpt.get(code, '')} ({val/grand_total*100:.1f}%)",
          28,
      )
      for i, (code, _, val) in enumerate(results)
  ]
  for i in range(0, len(legend_items), 3):
    row_items = legend_items[i : i + 3]
    print("  " + "  |  ".join(row_items))
  print()

except Exception as e:
  print(f"❌ เกิดข้อผิดพลาด: {e}")
