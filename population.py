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
  text = str(text)
  visible_len = sum(
      1 for c in text if unicodedata.category(c) not in ("Mn", "Mc", "Me")
  )
  return text + " " * max(0, width - visible_len)


all_rows = []
offset = 0
limit = 1000
target_year = "2570"  # ปรับเปลี่ยนปีงบประมาณได้ตามต้องการ เช่น "2568", "2569", "2570"

try:
  while True:
    payload = {
        "tableName": "s_pop_sex_age",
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
    print(f"⚠️ ยังไม่พบข้อมูลในตาราง s_pop_sex_age ปีงบประมาณ {target_year}")
    exit()

  conn = sqlite3.connect(":memory:")
  cursor = conn.cursor()

  columns = list(all_rows[0].keys())
  cols_def = ", ".join([f'"{col}" TEXT' for col in columns])
  cursor.execute(f"CREATE TABLE s_pop_sex_age ({cols_def})")

  placeholders = ", ".join(["?" for _ in columns])
  values = [[str(row.get(col, "")) for col in columns] for row in all_rows]
  cursor.executemany(f"INSERT INTO s_pop_sex_age VALUES ({placeholders})", values)

  # สร้างสูตรรวมยอด male_g1..g22 และ female_g1..g22 อัตโนมัติ
  male_sum_expr = " + ".join([
      f"CAST(COALESCE(NULLIF(male_g{i}, ''), '0') AS INTEGER)"
      for i in range(1, 23)
  ])
  female_sum_expr = " + ".join([
      f"CAST(COALESCE(NULLIF(female_g{i}, ''), '0') AS INTEGER)"
      for i in range(1, 23)
  ])

  # แยกกลุ่มวัย: เด็ก (g1-g4: 0-14 ปี), วัยทำงาน (g5-g13: 15-59 ปี), ผู้สูงอายุ (g14-g22: 60+ ปี)
  child_expr = " + ".join([
      f"CAST(COALESCE(NULLIF(male_g{i}, ''), '0') AS INTEGER) +"
      f" CAST(COALESCE(NULLIF(female_g{i}, ''), '0') AS INTEGER)"
      for i in range(1, 5)
  ])
  work_expr = " + ".join([
      f"CAST(COALESCE(NULLIF(male_g{i}, ''), '0') AS INTEGER) +"
      f" CAST(COALESCE(NULLIF(female_g{i}, ''), '0') AS INTEGER)"
      for i in range(5, 14)
  ])
  elder_expr = " + ".join([
      f"CAST(COALESCE(NULLIF(male_g{i}, ''), '0') AS INTEGER) +"
      f" CAST(COALESCE(NULLIF(female_g{i}, ''), '0') AS INTEGER)"
      for i in range(14, 23)
  ])

  sql_query = f"""
    SELECT 
        SUBSTR(areacode, 3, 2) AS amp_code,
        SUM({male_sum_expr}) AS male,
        SUM({female_sum_expr}) AS female,
        SUM({male_sum_expr} + {female_sum_expr}) AS total_pop,
        SUM({child_expr}) AS child_pop,
        SUM({work_expr}) AS work_pop,
        SUM({elder_expr}) AS elder_pop
    FROM s_pop_sex_age
    WHERE LENGTH(areacode) >= 4
    GROUP BY SUBSTR(areacode, 3, 2)
    ORDER BY amp_code ASC
    """

  cursor.execute(sql_query)
  results = cursor.fetchall()

  grand_total = sum(row[3] for row in results) or 1
  max_pop = max((row[3] for row in results), default=1) or 1

  chart_height = 14
  col_width = 9

  heights = []
  for row in results:
    pop = row[3]
    h = int(round((pop / max_pop) * chart_height))
    heights.append(max(1, h) if pop > 0 else 0)

  print(
      f"\n📊 กราฟแท่งจำนวนประชากร (s_pop_sex_age) รายอำเภอ จ.กำแพงเพชร ปีงบฯ"
      f" {target_year} (รวม {grand_total:,} คน)\n"
  )

  # วาดกราฟแท่งแนวตั้ง
  for r in range(chart_height + 1, 0, -1):
    line = "  "
    for i, row in enumerate(results):
      pop = row[3]
      h = heights[i]
      color = COLORS[i % len(COLORS)]
      if r == h + 1:
        val_str = f"{pop:,}"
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

  # ตารางสรุปรายละเอียดด้านล่าง (รวมแยกกลุ่มวัย)
  print("\n📋 ตารางสรุปประชากรรายอำเภอ (จำแนกเพศและกลุ่มวัย):")
  border = (
      "  +"
      + "-" * 24
      + "+"
      + "-" * 10
      + "+"
      + "-" * 10
      + "+"
      + "-" * 11
      + "+"
      + "-" * 10
      + "+"
      + "-" * 10
      + "+"
      + "-" * 10
      + "+"
      + "-" * 8
      + "+"
  )
  print(border)
  print(
      f"  | {pad_thai('อำเภอ', 22)} | {'ชาย':>8} | {'หญิง':>8} | {'รวม':>9} |"
      f" {'0-14ปี':>8} | {'15-59ปี':>8} | {'60+ปี':>8} | {'ร้อยละ':>6} |"
  )
  print(border)

  for i, (code, male, female, pop, child, work, elder) in enumerate(results):
    color = COLORS[i % len(COLORS)]
    name = amp_kpt.get(code, f"อำเภอ {code}")
    name_col = pad_thai(f"{code} {name}", 20)
    pct = (pop / grand_total) * 100
    print(
        f"  | {color}■{RESET} {name_col} | {male:>8,} | {female:>8,} |"
        f" {pop:>9,} | {child:>8,} | {work:>8,} | {elder:>8,} | {pct:>5.1f}% |"
    )

  print(border + "\n")

except Exception as e:
  print(f"❌ เกิดข้อผิดพลาด: {e}")
