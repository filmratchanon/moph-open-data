'use client';

import React, { useEffect, useState } from 'react';

interface DistrictPop {
  code: string;
  name: string;
  male: number;
  female: number;
  totalPop: number;
  childPop: number;
  workPop: number;
  elderPop: number;
}

interface PopResponse {
  year: string;
  grandTotal: number;
  totalMale: number;
  totalFemale: number;
  totalChild: number;
  totalWork: number;
  totalElder: number;
  results: DistrictPop[];
}

const DISTRICT_COLORS = [
  '#2563eb', // 01 เมืองกำแพงเพชร
  '#10b981', // 02 ไทรงาม
  '#f59e0b', // 03 คลองลาน
  '#8b5cf6', // 04 ขาณุวรลักษบุรี
  '#06b6d4', // 05 คลองขลุง
  '#ec4899', // 06 พรานกระต่าย
  '#f97316', // 07 ลานกระบือ
  '#14b8a6', // 08 ทรายทองวัฒนา
  '#6366f1', // 09 ปางศิลาทอง
  '#84cc16', // 10 บึงสามัคคี
  '#e11d48', // 11 โกสัมพีนคร
];

export default function PopulationDashboardPage() {
  const [year, setYear] = useState('2569');
  const [data, setData] = useState<PopResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeIdx, setActiveIdx] = useState<number | null>(null);

  useEffect(() => {
    async function fetchPop() {
      setLoading(true);
      try {
        // ชี้ไปที่ API ไฟล์เดียว พร้อมส่ง type=pop
        const res = await fetch(`/api/moph?type=pop&year=${year}`);
        const json = await res.json();
        if (res.ok && json.results) {
          setData(json);
        } else {
          setData(null);
        }
      } catch (err) {
        console.error('โหลดข้อมูลประชากรไม่สำเร็จ:', err);
        setData(null);
      } finally {
        setLoading(false);
      }
    }
    fetchPop();
  }, [year]);

  const size = 340;
  const center = size / 2;
  const radius = 120;
  const strokeWidth = 50;
  const circumference = 2 * Math.PI * radius;

  const results = data?.results || [];
  const grandTotal = data?.grandTotal || 0;

  let cumulativePercent = 0;
  const slices = results.map((item, idx) => {
    const percent = grandTotal > 0 ? item.totalPop / grandTotal : 0;
    const strokeDasharray = `${percent * circumference} ${circumference}`;
    const strokeDashoffset = -cumulativePercent * circumference;
    cumulativePercent += percent;

    return {
      ...item,
      idx,
      color: DISTRICT_COLORS[idx % DISTRICT_COLORS.length],
      strokeDasharray,
      strokeDashoffset,
    };
  });

  const activeItem = activeIdx !== null ? slices[activeIdx] : null;

  return (
    <div className="p-4 sm:p-8 max-w-6xl mx-auto space-y-6">
      {/* 1. ส่วนหัว */}
      <div className="bg-white rounded-3xl border border-gray-200 p-6 sm:p-8 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-gray-900">
            ข้อมูลประชากรจังหวัดกำแพงเพชร (11 อำเภอ)
          </h1>
          <p className="text-base sm:text-lg text-gray-500 mt-1">
            จำแนกตามพื้นที่อำเภอ เพศ และกลุ่มช่วงวัย
          </p>
        </div>

        <select
          value={year}
          onChange={(e) => setYear(e.target.value)}
          className="border-2 border-gray-300 rounded-xl px-4 py-2.5 bg-white text-base font-bold text-gray-800 focus:outline-none focus:border-blue-600"
        >
          <option value="2569">ปีงบฯ 2569</option>
          <option value="2568">ปีงบฯ 2568</option>
          <option value="2567">ปีงบฯ 2567</option>
        </select>
      </div>

      {loading ? (
        <div className="bg-white rounded-3xl border border-gray-200 p-20 text-center text-lg text-gray-400">
          กำลังโหลดข้อมูลประชากร...
        </div>
      ) : !data || results.length === 0 ? (
        <div className="bg-white rounded-3xl border border-gray-200 p-20 text-center text-lg text-gray-400">
          ไม่พบข้อมูลประชากรในปีงบประมาณ {year}
        </div>
      ) : (
        <>
          {/* 2. การ์ดสรุปตัวเลขสำคัญ 4 กล่อง */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <div className="text-sm font-semibold text-gray-500">ประชากรรวมทั้งจังหวัด</div>
              <div className="text-3xl font-extrabold text-blue-600 mt-2">
                {data.grandTotal.toLocaleString()}{' '}
                <span className="text-sm font-medium text-gray-500">คน</span>
              </div>
              <div className="text-xs text-gray-500 mt-2">
                ชาย {data.totalMale.toLocaleString()} • หญิง {data.totalFemale.toLocaleString()}
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <div className="text-sm font-semibold text-gray-500">วัยเด็ก (0–14 ปี)</div>
              <div className="text-3xl font-extrabold text-emerald-600 mt-2">
                {data.totalChild.toLocaleString()}{' '}
                <span className="text-sm font-medium text-gray-500">คน</span>
              </div>
              <div className="text-xs font-semibold text-emerald-700 mt-2">
                คิดเป็น {grandTotal > 0 ? ((data.totalChild / grandTotal) * 100).toFixed(1) : 0}%
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <div className="text-sm font-semibold text-gray-500">วัยทำงาน (15–59 ปี)</div>
              <div className="text-3xl font-extrabold text-indigo-600 mt-2">
                {data.totalWork.toLocaleString()}{' '}
                <span className="text-sm font-medium text-gray-500">คน</span>
              </div>
              <div className="text-xs font-semibold text-indigo-700 mt-2">
                คิดเป็น {grandTotal > 0 ? ((data.totalWork / grandTotal) * 100).toFixed(1) : 0}%
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-gray-200 p-5 shadow-sm">
              <div className="text-sm font-semibold text-gray-500">ผู้สูงอายุ (60 ปีขึ้นไป)</div>
              <div className="text-3xl font-extrabold text-amber-600 mt-2">
                {data.totalElder.toLocaleString()}{' '}
                <span className="text-sm font-medium text-gray-500">คน</span>
              </div>
              <div className="text-xs font-semibold text-amber-700 mt-2">
                คิดเป็น {grandTotal > 0 ? ((data.totalElder / grandTotal) * 100).toFixed(1) : 0}%
              </div>
            </div>
          </div>

          {/* 3. ส่วนกราฟโดนัท + รายชื่อ 11 อำเภอ */}
          <div className="bg-white rounded-3xl border border-gray-200 p-6 sm:p-8 shadow-sm">
            <h2 className="text-xl font-bold text-gray-900 mb-6">
              สัดส่วนประชากรรายอำเภอ
            </h2>

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
              {/* ซ้าย: กราฟโดนัทใหญ่ */}
              <div className="lg:col-span-5 flex flex-col items-center justify-center relative">
                <svg
                  width={size}
                  height={size}
                  viewBox={`0 0 ${size} ${size}`}
                  className="w-full max-w-[320px] h-auto -rotate-90 select-none"
                >
                  {slices.map((slice) => {
                    const isActive = activeIdx === slice.idx;
                    return (
                      <circle
                        key={slice.code}
                        cx={center}
                        cy={center}
                        r={radius}
                        fill="transparent"
                        stroke={slice.color}
                        strokeWidth={isActive ? strokeWidth + 8 : strokeWidth}
                        strokeDasharray={slice.strokeDasharray}
                        strokeDashoffset={slice.strokeDashoffset}
                        className="cursor-pointer transition-all duration-200"
                        style={{
                          opacity: activeIdx === null || isActive ? 1 : 0.4,
                        }}
                        onMouseEnter={() => setActiveIdx(slice.idx)}
                        onMouseLeave={() => setActiveIdx(null)}
                      />
                    );
                  })}
                </svg>

                {/* ตัวเลขตรงกลางรูโดนัท */}
                <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none text-center px-10">
                  {activeItem ? (
                    <>
                      <span className="text-sm font-bold text-gray-500">
                        อ.{activeItem.name}
                      </span>
                      <span className="text-2xl sm:text-3xl font-extrabold text-gray-900 mt-1">
                        {activeItem.totalPop.toLocaleString()}
                      </span>
                      <span className="text-sm font-medium text-gray-500 mt-0.5">
                        คน
                      </span>
                    </>
                  ) : (
                    <>
                      <span className="text-sm font-semibold text-gray-400">
                        รวมทั้งจังหวัด
                      </span>
                      <span className="text-2xl sm:text-3xl font-extrabold text-gray-900 mt-1">
                        {grandTotal.toLocaleString()}
                      </span>
                      <span className="text-sm font-medium text-gray-500 mt-0.5">
                        คน
                      </span>
                    </>
                  )}
                </div>
              </div>

              {/* ขวา: รายชื่อ 11 อำเภอ */}
              <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-3">
                {slices.map((item) => {
                  const isActive = activeIdx === item.idx;
                  return (
                    <div
                      key={item.code}
                      onMouseEnter={() => setActiveIdx(item.idx)}
                      onMouseLeave={() => setActiveIdx(null)}
                      className={`flex items-center justify-between px-4 py-3.5 rounded-xl border transition-all cursor-pointer ${
                        isActive
                          ? 'border-blue-500 bg-blue-50/70'
                          : 'border-gray-100 bg-gray-50/70 hover:bg-gray-100'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span
                          className="w-3.5 h-3.5 rounded-full shrink-0"
                          style={{ backgroundColor: item.color }}
                        />
                        <span className="font-bold text-gray-900 text-base truncate">
                          {item.name}
                        </span>
                      </div>

                      <div className="text-right shrink-0 ml-2">
                        <span className="font-extrabold text-gray-900 text-lg">
                          {item.totalPop.toLocaleString()}
                        </span>
                        <span className="text-xs font-medium text-gray-500 ml-1">
                          คน
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* ส่วนท้ายอ้างอิงแหล่งข้อมูล */}
            <div className="mt-8 pt-4 border-t border-gray-100 text-xs sm:text-sm text-gray-400">
              ที่มา: ระบบคลังข้อมูลด้านการแพทย์และสุขภาพ (HDC) กระทรวงสาธารณสุข (ตาราง s_pop_sex_age)
            </div>
          </div>
        </>
      )}
    </div>
  );
}
