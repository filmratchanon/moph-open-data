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
target_year = "2568"

try:
  while True:
    payload = {
        "tableName": "s_volunteer_health",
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
    print(f"⚠️ ไม่พบข้อมูลในตาราง s_volunteer_health ปี {target_year}")
    exit()

  conn = sqlite3.connect(":memory:")
  cursor = conn.cursor()

  columns = list(all_rows[0].keys())
  cols_def = ", ".join([f'"{col}" TEXT' for col in columns])
  cursor.execute(f"CREATE TABLE s_volunteer_health ({cols_def})")

  placeholders = ", ".join(["?" for _ in columns])
  values = [[str(row.get(col, "")) for col in columns] for row in all_rows]
  cursor.executemany(
      f"INSERT INTO s_volunteer_health VALUES ({placeholders})", values
  )

  sql_query = """
    SELECT 
        SUBSTR(areacode, 3, 2) AS a_code,
        SUM(CAST(COALESCE(NULLIF(result, ''), '0') AS INTEGER)) AS result,
        SUM(CAST(COALESCE(NULLIF(type1, ''), '0') AS INTEGER)) AS type1,
        SUM(CAST(COALESCE(NULLIF(type2, ''), '0') AS INTEGER)) AS type2,
        SUM(CAST(COALESCE(NULLIF(type3, ''), '0') AS INTEGER)) AS type3,
        SUM(CAST(COALESCE(NULLIF(type4, ''), '0') AS INTEGER)) AS type4,
        SUM(CAST(COALESCE(NULLIF(type5, ''), '0') AS INTEGER)) AS type5
    FROM s_volunteer_health
    WHERE LENGTH(areacode) >= 4
    GROUP BY SUBSTR(areacode, 3, 2)
    ORDER BY a_code ASC
    """

  cursor.execute(sql_query)
  results = cursor.fetchall()

  grand_total = sum(row[1] for row in results) or 1
  max_val = max((row[1] for row in results), default=1) or 1

  chart_height = 14
  col_width = 9

  heights = []
  for row in results:
    val = row[1]
    h = int(round((val / max_val) * chart_height))
    heights.append(max(1, h) if val > 0 else 0)

  print(
      f"\n📊 กราฟแท่งจำนวน อสม. (s_volunteer_health) รายอำเภอ จ.กำแพงเพชร ปีงบฯ"
      f" {target_year} (รวม {grand_total:,} คน)\n"
  )

  # วาดกราฟแท่งแนวตั้ง
  for r in range(chart_height + 1, 0, -1):
    line = "  "
    for i, row in enumerate(results):
      val = row[1]
      h = heights[i]
      color = COLORS[i % len(COLORS)]
      if r == h + 1:
        val_str = f"{val:,}"
        line += f"{val_str:^{col_width}}"
      elif r <= h:
        bar_pad = " " * ((col_width - 4) // 2)
        bar_pad_r = " " * (col_width - 4 - len(bar_pad))
        line += f"{bar_pad}{color}████{RESET}{bar_pad_r}"
      else:
        line += " " * col_width
    print(line)

  print("  " + "─" * (col_width * len(results)))
  print("  " + "".join(f"{row[0]:^{col_width}}" for row in results))

  # ตารางสรุปรายละเอียด type1 - type5 ด้านล่าง
  print("\n📋 ตารางรายละเอียดรายอำเภอ:")
  print("  " + "=" * 86)
  header = (
      f"  {'อำเภอ':<22} | {'รวม (คน)':>9} | {'Type 1':>7} | {'Type 2':>7} |"
      f" {'Type 3':>7} | {'Type 4':>7} | {'Type 5':>7}"
  )
  print(header)
  print("  " + "-" * 86)

  for i, (code, res, t1, t2, t3, t4, t5) in enumerate(results):
    color = COLORS[i % len(COLORS)]
    name = amp_kpt.get(code, f"อำเภอ {code}")
    name_col = pad_thai(f"{code} {name}", 20)
    print(
        f"  {color}■{RESET} {name_col} | {res:>9,} | {t1:>7,} | {t2:>7,} |"
        f" {t3:>7,} | {t4:>7,} | {t5:>7,}"
    )

  print("  " + "=" * 86 + "\n")

except Exception as e:
  print(f"❌ เกิดข้อผิดพลาด: {e}")
