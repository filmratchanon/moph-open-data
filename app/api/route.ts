import { NextRequest, NextResponse } from 'next/server';

export const maxDuration = 10;

const AMP_KPT: Record<string, string> = {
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
};

const ICD10_THAI: Record<string, string> = {
  "R54": "ชราภาพ",
  "I509": "ภาวะหัวใจล้มเหลว (ไม่ระบุชนิด)",
  "I50": "ภาวะหัวใจล้มเหลว",
  "R98": "การตายโดยไม่มีผู้พบเห็น",
  "R99": "ไม่ระบุสาเหตุการตาย",
  "I99": "โรคของระบบไหลเวียนโลหิต (ไม่ระบุรายละเอียด)",
  "I10": "โรคความดันโลหิตสูง",
  "J189": "ปอดอักเสบ (ไม่ระบุเชื้อ)",
  "A419": "ติดเชื้อในกระแสเลือด",
  "N185": "โรคไตวายเรื้อรังระยะสุดท้าย",
  "N189": "โรคไตวายเรื้อรัง",
  "I219": "กล้ามเนื้อหัวใจตายเฉียบพลัน",
  "T71": "ภาวะขาดอากาศหายใจ",
  "I516": "โรคหัวใจและหลอดเลือด (ไม่ระบุรายละเอียด)",
  "I64": "โรคหลอดเลือดสมอง (อัมพฤกษ์/อัมพาต)",
  "I619": "เลือดออกในสมอง",
  "I694": "ผลที่ตามมาจากโรคหลอดเลือดสมอง",
  "C220": "มะเร็งตับ",
  "C229": "มะเร็งตับ (ไม่ระบุตำแหน่ง)",
  "C349": "มะเร็งปอด",
  "C189": "มะเร็งลำไส้ใหญ่",
  "J449": "โรคปอดอุดกั้นเรื้อรัง",
  "E119": "โรคเบาหวานชนิดที่ 2",
  "E149": "โรคเบาหวาน (ไม่ระบุชนิด)",
  "V892": "อุบัติเหตุทางจราจร",
  "K746": "โรคตับแข็ง",
  "H819": "ความผิดปกติของการทำงานของระบบการทรงตัว",
  "G319": "โรคความเสื่อมของระบบประสาทที่ไม่ได้ระบุรายละเอียด",
};

// ฟังก์ชันกลางสำหรับดึงข้อมูลจาก MOPH Open Data แบบ Pagination + Cache 24 ชม.
async function fetchMophTable(tableName: string, year: string, maxPages = 15) {
  const url = 'https://opendata.moph.go.th/api/report_data';
  let allRows: any[] = [];
  let offset = 0;
  const limit = 1000;
  let lastFirstRow = '';

  for (let page = 0; page < maxPages; page++) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 7500);

    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
        },
        body: JSON.stringify({
          tableName,
          year,
          province: '62',
          type: 'json',
          limit,
          offset,
        }),
        next: { revalidate: 86400 },
        signal: controller.signal,
      });

      if (!res.ok) throw new Error(`MOPH API Error: ${res.status}`);

      const data = await res.json();
      const rows = Array.isArray(data) ? data : data?.data || [];
      if (rows.length === 0) break;

      const firstRow = JSON.stringify(rows[0]);
      if (firstRow === lastFirstRow) break;
      lastFirstRow = firstRow;

      allRows = allRows.concat(rows);
      if (rows.length < limit) break;
      offset += limit;
    } finally {
      clearTimeout(timer);
    }
  }

  return allRows;
}

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const type = searchParams.get('type') || 'pop';
  const year = searchParams.get('year') || '2569';

  try {
    // ====================================================
    // 1. ข้อมูลประชากร (?type=pop)
    // ====================================================
    if (type === 'pop') {
      const allRows = await fetchMophTable('s_pop_sex_age', year, 15);
      if (allRows.length === 0) {
        return NextResponse.json({ year, results: [], grandTotal: 0 });
      }

      const grouped: Record<string, any> = {};
      for (const [code, name] of Object.entries(AMP_KPT)) {
        grouped[code] = {
          code,
          name,
          male: 0,
          female: 0,
          totalPop: 0,
          childPop: 0,
          workPop: 0,
          elderPop: 0,
        };
      }

      for (const row of allRows) {
        const areacode = String(row.areacode || '').trim();
        if (!areacode.startsWith('62') || areacode.length < 4) continue;
        const ampCode = areacode.substring(2, 4);
        if (ampCode === '00' || !grouped[ampCode]) continue;

        let rowMale = 0, rowFemale = 0, rowChild = 0, rowWork = 0, rowElder = 0;
        for (let i = 1; i <= 22; i++) {
          const m = Number(row[`male_g${i}`]) || 0;
          const f = Number(row[`female_g${i}`]) || 0;
          const sum = m + f;
          rowMale += m;
          rowFemale += f;
          if (i <= 4) rowChild += sum;
          else if (i <= 13) rowWork += sum;
          else rowElder += sum;
        }

        grouped[ampCode].male += rowMale;
        grouped[ampCode].female += rowFemale;
        grouped[ampCode].totalPop += rowMale + rowFemale;
        grouped[ampCode].childPop += rowChild;
        grouped[ampCode].workPop += rowWork;
        grouped[ampCode].elderPop += rowElder;
      }

      const results = Object.values(grouped).sort((a, b) => a.code.localeCompare(b.code));
      const summary = results.reduce(
        (acc, item) => ({
          grandTotal: acc.grandTotal + item.totalPop,
          totalMale: acc.totalMale + item.male,
          totalFemale: acc.totalFemale + item.female,
          totalChild: acc.totalChild + item.childPop,
          totalWork: acc.totalWork + item.workPop,
          totalElder: acc.totalElder + item.elderPop,
        }),
        { grandTotal: 0, totalMale: 0, totalFemale: 0, totalChild: 0, totalWork: 0, totalElder: 0 }
      );

      return NextResponse.json({ year, ...summary, results });
    }

    // ====================================================
    // 2. ข้อมูลผู้ป่วยนอก OPD (?type=opd)
    // ====================================================
    if (type === 'opd') {
      const allRows = await fetchMophTable('s_opd_all', year, 15);
      if (allRows.length === 0) {
        return NextResponse.json({ year, results: [], grandTotalVisit: 0 });
      }

      const grouped: Record<string, any> = {};
      for (const [code, name] of Object.entries(AMP_KPT)) {
        grouped[code] = { code, name, totalTarget: 0, decVisit: 0 };
      }

      for (const row of allRows) {
        const areacode = String(row.areacode || '').trim();
        if (!areacode.startsWith('62') || areacode.length < 4) continue;
        const ampCode = areacode.substring(2, 4);
        if (ampCode === '00' || !grouped[ampCode]) continue;

        grouped[ampCode].totalTarget += Number(row.target) || 0;
        grouped[ampCode].decVisit += Number(row.result12) || 0;
      }

      const results = Object.values(grouped).sort((a, b) => a.code.localeCompare(b.code));
      const grandTotalVisit = results.reduce((sum, item) => sum + item.decVisit, 0);

      return NextResponse.json({ year, results, grandTotalVisit });
    }

    // ====================================================
    // 3. ข้อมูลสาเหตุการเสียชีวิต (?type=death)
    // ====================================================
    if (type === 'death') {
      const allRows = await fetchMophTable('s_death_diag_sex_age', year, 5);
      if (allRows.length === 0) {
        return NextResponse.json({ year, results: [], grandTotal: 0 });
      }

      let grandTotal = 0;
      const grouped: Record<string, any> = {};

      for (const row of allRows) {
        const code = String(row.diagcode || '').replace(/\s+/g, '').toUpperCase();
        if (!code || code.startsWith('Z')) continue;

        const resultVal = parseInt(row.result || '0', 10) || 0;
        const sex = String(row.sex || '');
        grandTotal += resultVal;

        if (!grouped[code]) {
          grouped[code] = {
            code,
            cause: ICD10_THAI[code] || `รหัสโรค ${code}`,
            male: 0,
            female: 0,
            total: 0,
          };
        }

        if (sex === '1') grouped[code].male += resultVal;
        else if (sex === '2') grouped[code].female += resultVal;
        grouped[code].total += resultVal;
      }

      const results = Object.values(grouped)
        .sort((a, b) => b.total - a.total)
        .slice(0, 15);

      return NextResponse.json({ year, results, grandTotal });
    }

    // ====================================================
    // 4. เช็กคอลัมน์ตาราง อสม. (?type=debug-vhv)
    // ====================================================
    if (type === 'debug-vhv') {
      const targetYear = searchParams.get('year') || '2568';
      const sample = await fetchMophTable('s_volunteer_health', targetYear, 1);
      return NextResponse.json({
        year: targetYear,
        count: sample.length,
        columns: sample[0] ? Object.keys(sample[0]) : [],
        firstRow: sample[0] || null,
      });
    }

    // ====================================================
    // 5. ข้อมูล อสม. (?type=vhv)
    // ====================================================
    if (type === 'vhv') {
      const targetYear = searchParams.get('year') || '2568';
      const allRows = await fetchMophTable('s_volunteer_health', targetYear, 15);
      if (allRows.length === 0) {
        return NextResponse.json({ year: targetYear, results: [], grandTotal: 0 });
      }

      const grouped: Record<string, { code: string; name: string; total: number; male: number; female: number }> = {};
      for (const [code, name] of Object.entries(AMP_KPT)) {
        grouped[code] = { code, name, total: 0, male: 0, female: 0 };
      }

      for (const row of allRows) {
        const areacode = String(row.areacode || '').trim();
        if (!areacode.startsWith('62') || areacode.length < 4) continue;
        const ampCode = areacode.substring(2, 4);
        if (ampCode === '00' || !grouped[ampCode]) continue;

        const m = Number(row.male || row.m_total || 0);
        const f = Number(row.female || row.f_total || 0);
        const val = Number(row.result || row.total || row.vhv_total || (m + f) || 0);

        grouped[ampCode].male += m;
        grouped[ampCode].female += f;
        grouped[ampCode].total += val;
      }

      const results = Object.values(grouped).sort((a, b) => a.code.localeCompare(b.code));
      const grandTotal = results.reduce((sum, item) => sum + item.total, 0);

      return NextResponse.json({ year: targetYear, results, grandTotal });
    }

    return NextResponse.json({ error: 'ระบุ type ไม่ถูกต้อง' }, { status: 400 });
  } catch (error: any) {
    return NextResponse.json(
      { error: error.message || 'เกิดข้อผิดพลาดในการดึงข้อมูล' },
      { status: 500 }
    );
  }
}
