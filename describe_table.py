
import requests
import unicodedata

# ==========================================
# CONFIG
# ==========================================

HOST = "opendata.moph.go.th"
ENDPOINT = "/api/report_schema"

TABLE_NAME = "s_cmi_summary_drg"

FULL_URL = f"https://{HOST}{ENDPOINT}/{TABLE_NAME}"


# ==========================================
# DISPLAY FUNCTION
# ==========================================

def pad_thai(text, width):
    text = str(text).replace("\n", " ").strip()

    visible_len = sum(
        1 for c in text
        if unicodedata.category(c) not in ("Mn", "Mc", "Me")
    )

    return text + " " * max(0, width - visible_len)


# ==========================================
# FETCH API
# ==========================================

def fetch_schema():

    print(f"\nกำลังดึง Schema จาก: {FULL_URL}")

    response = requests.get(
        FULL_URL,
        headers={"accept": "*/*"},
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    if isinstance(data, list):
        schema_list = data

    elif isinstance(data, dict):
        schema_list = data.get("data", [])

    else:
        schema_list = []

    if not schema_list:
        print("\nไม่พบข้อมูล Schema")
        return []

    return schema_list


# ==========================================
# PRINT TERMINAL
# ==========================================

def print_schema(schema_list):

    print(
        f"\nพบโครงสร้างตาราง '{TABLE_NAME}' "
        f"ทั้งหมด {len(schema_list)} คอลัมน์:\n"
    )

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
        f"| {'ลำดับ':^4} |"
        f" {pad_thai('COLUMN_NAME', 16)} |"
        f" {pad_thai('NULL', 8)} |"
        f" {pad_thai('TYPE', 13)} |"
        f" {pad_thai('COLUMN_COMMENT', 43)} |"
    )

    print(border)

    missing_comments = []

    for idx, item in enumerate(schema_list, start=1):

        col_name = str(item.get("COLUMN_NAME") or "-").strip()
        is_null = str(item.get("IS_NULLABLE") or "-").strip()
        col_type = str(item.get("COLUMN_TYPE") or "-").strip()
        comment = str(item.get("COLUMN_COMMENT") or "").strip()

        if not comment:
            missing_comments.append(col_name)
            comment = "-"

        if len(col_name) > 15:
            col_name = col_name[:14] + "…"

        if len(col_type) > 13:
            col_type = col_type[:12] + "…"

        if len(comment) > 41:
            comment = comment[:40] + "…"

        print(
            f"| {idx:^4} |"
            f" {pad_thai(col_name, 16)} |"
            f" {is_null:^8} |"
            f" {pad_thai(col_type, 13)} |"
            f" {pad_thai(comment, 43)} |"
        )

    print(border)

    # ======================================
    # SUMMARY
    # ======================================

    print("\n=== สรุป Schema ===")
    print(f"ชื่อตาราง              : {TABLE_NAME}")
    print(f"จำนวน Column ทั้งหมด   : {len(schema_list)}")
    print(f"Column ไม่มีคำอธิบาย   : {len(missing_comments)}")

    if missing_comments:
        print("\n=== รายชื่อ Column ที่ไม่มีคำอธิบาย ===")

        for name in missing_comments:
            print(f"- {name}")

    print("\nเสร็จสิ้นการแสดงผลบน Terminal")


# ==========================================
# MAIN
# ==========================================

def main():

    try:

        schema_list = fetch_schema()

        if schema_list:
            print_schema(schema_list)

    except requests.RequestException as e:
        print(f"\nAPI ERROR: {e}")

    except Exception as e:
        print(f"\nERROR: {e}")


if __name__ == "__main__":
    main()
