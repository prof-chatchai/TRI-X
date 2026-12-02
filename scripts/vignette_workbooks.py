"""Rating workbooks for the vignette reference (one per physician, own random order).

Usage: python scripts/vignette_workbooks.py <output_dir>
"""
import csv
import sys
from pathlib import Path

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
FIELDS_TH = ["ไม่ขอข้อมูลเพิ่ม", "ประวัติอาการทางระบบประสาทชั่วคราว", "ตรวจระบบประสาท", "HINTS",
             "ตรวจการเดิน", "Dix-Hallpike", "สัญญาณชีพ", "ระยะเวลา/ลักษณะการเกิดอาการ", "การได้ยิน", "อื่นๆ"]


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(ROOT / "vignettes" / "vignettes_v1.csv", encoding="utf-8")))
    for who, seed in (("A", 1), ("B", 2)):
        order = np.random.default_rng(20261310 + seed).permutation(len(rows))
        wb = Workbook()
        ws = wb.active
        ws.title = "คำชี้แจง"
        for ln in (
            f"Vignette reference: dizziness triage  |  ผู้ตรวจ {who}",
            "ชื่อ: ______________   สาขา: ______________   ประสบการณ์ (ปี): ____   วันที่: ________",
            "",
            "มีผู้ป่วยจำลอง 130 ราย บรรยายด้วยข้อมูลที่บันทึกไว้ ณ จุดคัดกรองแรกรับ ข้อมูลที่ไม่ได้บันทึกระบุว่า 'not recorded'",
            "สำหรับแต่ละราย โปรดเลือกระดับความเร่งด่วนที่ท่านจะสั่ง จากข้อมูลที่มีอยู่ตอนนี้:",
            "   G1 ทันที (ห้องฉุกเฉิน ภายในไม่กี่ชั่วโมง)   G2 ภายใน 24 ชั่วโมง   G3 ภายใน 14 วัน",
            "   G4 ภายใน 1 เดือน   G5 ดูแลตนเองพร้อมคำแนะนำอาการเตือน",
            "และ (ถ้ามี) ข้อมูลที่ท่านจะขอเป็นอย่างแรกก่อนตัดสินใจ",
            "",
            "โปรดตอบตามดุลยพินิจทางคลินิกของท่าน ไม่ต้องเปิดแนวทางเวชปฏิบัติ ไม่ปรึกษาผู้ตรวจอีกท่าน",
            "ไม่มีการวินิจฉัยให้ในข้อความ อายุและเพศเป็นข้อมูลประกอบ ใช้เวลาประมาณ 90–120 นาที (แบ่งทำได้)",
            "ข้อมูลทั้งหมดเป็นข้อมูลจำลอง ไม่ใช่ผู้ป่วยจริง",
        ):
            ws.append([ln])
        ws.column_dimensions["A"].width = 120
        ws["A1"].font = Font(bold=True, size=13)
        ws = wb.create_sheet("Vignettes")
        ws.append(["ID", "Vignette", "ระดับ (G1–G5)", "ข้อมูลที่จะขอเป็นอย่างแรก", "ความมั่นใจ (1–5)", "ความเห็น"])
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E79")
        for i in order:
            ws.append([rows[i]["id"], rows[i]["text"], "", "", "", ""])
        for col, w in zip("ABCDEF", (7, 95, 12, 26, 12, 30)):
            ws.column_dimensions[col].width = w
        n = len(rows) + 1
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
            for c in row[2:6]:
                c.fill = PatternFill("solid", fgColor="FFF2CC")
        for f, rng in (('"G1,G2,G3,G4,G5"', f"C2:C{n}"), ('"' + ",".join(FIELDS_TH) + '"', f"D2:D{n}"),
                       ('"1,2,3,4,5"', f"E2:E{n}")):
            d = DataValidation(type="list", formula1=f, allow_blank=True)
            ws.add_data_validation(d)
            d.add(rng)
        ws.freeze_panes = "C2"
        wb.save(out / f"TRIX_vignettes_Reviewer_{who}.xlsx")
    print("written", out)


if __name__ == "__main__":
    main(sys.argv[1])
