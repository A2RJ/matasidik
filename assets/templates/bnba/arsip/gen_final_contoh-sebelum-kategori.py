#!/usr/bin/env python3
"""Build the final BNBA template from template-upload-contoh.xlsx.

Requires: python3 -m pip install openpyxl
Run from any directory: python3 assets/templates/bnba/gen_final_contoh.py

Adds one column, TIPE_NILAI, with three value patterns:
RASIO, JUMLAH, NILAI. Keeps the original 21 columns and reference sheets.
"""

from __future__ import annotations

import shutil
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "template-upload-contoh.xlsx"
OUT = ROOT / "assets/templates/bnba/template-bnba-dinamis.xlsx"
STATIC = ROOT / "frontend/static/templates/template-bnba-dinamis.xlsx"

TEAL = "0F766E"
TEAL_LIGHT = "E6F4F1"
YELLOW = "FFF8E7"
ORANGE = "FCE4D6"
RED = "F8CBAD"
GRAY = "F3F7F7"
WHITE = "FFFFFF"
BORDER_COLOR = "B7D7D1"
THIN = Side(style="thin", color=BORDER_COLOR)
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FONT = "Arial"


def fill(color: str) -> PatternFill:
    if len(color) == 6:
        color = "FF" + color
    return PatternFill("solid", fgColor=color)


def set_width(ws, letter: str, width: float):
    ws.column_dimensions[letter].width = width


def style_header(cell):
    cell.font = Font(name=FONT, size=10, bold=True, color=WHITE)
    cell.fill = fill(TEAL)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def style_body(cell, align="left", color=YELLOW, wrap=True):
    cell.font = Font(name=FONT, size=9)
    cell.fill = fill(color)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal=align, vertical="top", wrap_text=wrap)


def guide_kv(ws, row: int, label: str, value: str, height: int = 24):
    a = ws.cell(row=row, column=1, value=label)
    b = ws.cell(row=row, column=2, value=value)
    a.font = Font(name=FONT, size=10, bold=True)
    a.fill = fill(TEAL_LIGHT)
    a.border = BORDER
    a.alignment = Alignment(vertical="top", wrap_text=True)
    b.font = Font(name=FONT, size=10)
    b.border = BORDER
    b.alignment = Alignment(vertical="top", wrap_text=True)
    ws.row_dimensions[row].height = height


def guide_section(ws, row: int, title: str):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
    c = ws.cell(row=row, column=1, value=title)
    c.font = Font(name=FONT, size=11, bold=True, color=WHITE)
    c.fill = fill(TEAL)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 22


def tipe_for_satuan(satuan: str) -> str:
    s = (satuan or "").strip().lower()
    if s in ("%", "persentase", "(%)"):
        return "RASIO"
    if s in ("kasus", "dokumen", "laporan", "berita acara", "orang"):
        return "JUMLAH"
    if s in ("(tahun)", "poin", "rasio"):
        return "NILAI" if s != "rasio" else "RASIO"
    return ""


def update_data(ws):
    """Add TIPE_NILAI and formula/preview columns to the current 16-column DATA."""
    headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
    if "TIPE_NILAI" not in headers:
        ws.insert_cols(10)
    header = ws.cell(row=1, column=10, value="TIPE_NILAI")
    header._style = copy(ws.cell(row=1, column=11)._style)
    header.value = "TIPE_NILAI"
    header.font = Font(name=FONT, size=10, bold=True, color=WHITE)
    header.fill = fill(TEAL)
    header.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    header.border = BORDER
    header.comment = Comment(
        "Pilih pola nilai: RASIO (numerator/denominator), JUMLAH (count), atau NILAI (scalar).",
        "MATA SIDIK",
    )
    set_width(ws, "J", 14)

    for r in range(2, 502):
        c = ws.cell(row=r, column=10)
        c._style = copy(ws.cell(row=r, column=11)._style)
        c.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        c.protection = Protection(locked=False)

    # Fill TIPE_NILAI only when the source row is still blank.
    for r in range(2, 502):
        if ws.cell(row=r, column=10).value:
            continue
        satuan = ws.cell(row=r, column=14).value
        if satuan:
            tipe = tipe_for_satuan(str(satuan))
            if tipe:
                ws.cell(row=r, column=10, value=tipe)

    # Auto-fill reference/preview columns.
    for r in range(2, 502):
        ws.cell(row=r, column=7, value=f'=IFERROR(VLOOKUP($F{r},_REF_WILAYAH!$A:$H,5,FALSE),"")')
        ws.cell(row=r, column=8, value=f'=IFERROR(VLOOKUP($F{r},_REF_WILAYAH!$A:$H,6,FALSE),"")')
        ws.cell(row=r, column=9, value=f'=IFERROR(VLOOKUP($F{r},_REF_WILAYAH!$A:$H,7,FALSE),"")')
        ws.cell(row=r, column=14, value=f'=IFERROR(VLOOKUP($C{r},_REF_IKU!$A:$O,4,FALSE),"")')
        ws.cell(row=r, column=15, value=f'=IFERROR(VLOOKUP($C{r},_REF_IKU!$A:$O,10,FALSE),"")')

    comments = {
        "B": "Pilih indikator. KODE_INDIKATOR akan mengikuti kode pada nama indikator.",
        "C": "Kode indikator. Jangan diubah manual; mengikuti kolom INDIKATOR.",
        "D": "Tahun data, 4 digit, mis. 2026.",
        "E": "Kode periode dari _REF_PERIODE: 01–12, TW1–TW4, S1–S2, atau TAHUNAN.",
        "F": "Kode wilayah/faskes dari _REF_WILAYAH.",
        "J": "Pilih RASIO untuk num/den, JUMLAH untuk count, NILAI untuk scalar.",
        "K": "RASIO: pembilang. JUMLAH/NILAI: kosongkan; isi NILAI.",
        "L": "RASIO: penyebut wajib > 0. JUMLAH/NILAI: kosongkan.",
        "M": "JUMLAH/NILAI: angka nilai. RASIO: pratinjau/opsional.",
        "N": "Satuan mengikuti indikator; jangan diubah.",
        "O": "Target tahunan dari master; pratinjau.",
        "P": "Sumber data/berkas; opsional.",
        "Q": "Catatan baris; opsional.",
    }
    for col, text in comments.items():
        ws[f"{col}1"].comment = Comment(text, "MATA SIDIK")

    has_tipe_dv = any("RASIO,JUMLAH,NILAI" in str(dv.formula1)
                       for dv in ws.data_validations.dataValidation)
    if not has_tipe_dv:
        dv = DataValidation(
            type="list", formula1='"RASIO,JUMLAH,NILAI"', allow_blank=True, showDropDown=False,
            showErrorMessage=True, errorTitle="Tipe nilai tidak valid",
            error="Pilih RASIO, JUMLAH, atau NILAI.", promptTitle="Tipe nilai",
            prompt="RASIO = numerator/denominator; JUMLAH = count; NILAI = scalar.",
        )
        ws.add_data_validation(dv)
        dv.add("J2:J501")

    year_dv = DataValidation(
        type="whole", operator="between", formula1="2000", formula2="2100",
        allow_blank=True, showErrorMessage=True, errorTitle="Tahun tidak valid",
        error="Isi tahun 2000–2100.", promptTitle="Tahun", prompt="Contoh: 2026.",
    )
    ws.add_data_validation(year_dv)
    year_dv.add("D2:D501")

    num_dv = DataValidation(
        type="decimal", operator="greaterThanOrEqual", formula1="0",
        allow_blank=True, showErrorMessage=True, errorTitle="Angka tidak valid",
        error="Isi angka >= 0.", promptTitle="Nilai",
        prompt="Numerator, denominator, dan nilai tidak boleh negatif.",
    )
    ws.add_data_validation(num_dv)
    num_dv.add("K2:M501")

    ws.conditional_formatting.add(
        "J2:J501",
        FormulaRule(formula=['AND($J2="RASIO",OR($K2="",$L2=""))'], fill=fill(ORANGE)),
    )
    ws.conditional_formatting.add(
        "J2:J501",
        FormulaRule(formula=['AND(OR($J2="JUMLAH",$J2="NILAI"),$M2="")'], fill=fill(ORANGE)),
    )
    ws.conditional_formatting.add(
        "L2:L501",
        FormulaRule(formula=['AND($J2="RASIO",$L2<=0)'], fill=fill(RED)),
    )

    for row in ws.iter_rows(min_row=2, max_row=501, min_col=1, max_col=17):
        for cell in row:
            cell.protection = Protection(locked=False)
    for col in (3, 7, 8, 9, 14, 15):
        for r in range(2, 502):
            ws.cell(row=r, column=col).protection = Protection(locked=True)
    ws.protection.sheet = True
    ws.protection.autoFilter = True
    ws.protection.sort = True
    ws.protection.formatCells = False
    ws.protection.formatColumns = False
    ws.protection.formatRows = False
    ws.protection.insertColumns = False
    ws.protection.insertRows = False
    ws.protection.deleteColumns = False
    ws.protection.deleteRows = False

    if ws.max_column > 17:
        ws.delete_cols(18, ws.max_column - 17)
    ws.auto_filter.ref = "A1:Q1"
    ws.freeze_panes = "A2"


def rewrite_guide(ws):
    ws.delete_rows(1, ws.max_row)
    ws.merge_cells("A1:B1")
    title = ws["A1"]
    title.value = "TEMPLATE BNBA FINAL — 3 POLA NILAI"
    title.font = Font(name=FONT, size=16, bold=True, color=WHITE)
    title.fill = fill(TEAL)
    title.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 32
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 112

    r = 3
    guide_kv(ws, r, "Versi template", "2026-11-22-final-3satuan"); r += 1
    guide_kv(ws, r, "Basis", "template-upload-contoh.xlsx + kolom TIPE_NILAI"); r += 1
    r += 1

    guide_section(ws, r, "1. Tiga pola nilai (kolom TIPE_NILAI)"); r += 1
    for label, text in [
        ("RASIO", "Isi NUMERATOR dan DENOMINATOR. DENOMINATOR wajib > 0. NILAI boleh kosong/pratinjau."),
        ("JUMLAH", "Isi NILAI dengan jumlah. NUMERATOR boleh kosong; DENOMINATOR kosong."),
        ("NILAI", "Isi NILAI dengan scalar (mis. UHH, Poin, indeks). NUMERATOR/DENOMINATOR kosong."),
    ]:
        guide_kv(ws, r, label, text, 38); r += 1
    r += 1

    guide_section(ws, r, "1b. Satuan dan tipe nilai"); r += 1
    for label, text in [
        ("(tahun)", "NILAI / SCALAR. Alias: Tahun. Contoh: UHH."),
        ("Kasus", "JUMLAH / COUNT. Contoh: kematian ibu/balita."),
        ("%", "RASIO. Isi NUMERATOR dan DENOMINATOR. Alias: Persentase, (%)."),
        ("Poin", "NILAI / SCALAR. Contoh: AKIP/indeks."),
        ("Rasio", "RASIO non-persen. Isi NUMERATOR dan DENOMINATOR; hasil num/den."),
        ("Dokumen / Laporan / Berita Acara", "JUMLAH / COUNT. Isi NILAI."),
        ("orang", "JUMLAH atau RASIO, tergantung indikator master. Alias: Orang."),
    ]:
        guide_kv(ws, r, label, text, 34); r += 1
    r += 1

    guide_section(ws, r, "2. Cara isi sheet DATA"); r += 1
    for label, text in [
        ("Langkah 1", "Pilih INDIKATOR dari dropdown. KODE_INDIKATOR otomatis mengikuti."),
        ("Langkah 2", "Isi TAHUN dan PERIODE sesuai data."),
        ("Langkah 3", "Pilih KODE_WILAYAH. PUSKESMAS/KECAMATAN/DESA mengikuti referensi."),
        ("Langkah 4", "Pilih TIPE_NILAI, lalu isi NUMERATOR/DENOMINATOR atau NILAI sesuai pola."),
        ("Langkah 5", "Isi CATATAN bila perlu. Jangan mengubah header atau menambah total/subtotal."),
    ]:
        guide_kv(ws, r, label, text, 34); r += 1
    r += 1

    guide_section(ws, r, "3. Periode"); r += 1
    for label, text in [
        ("Bulanan", "PERIODE 01–12. Contoh: TAHUN 2026 + PERIODE 05 = Mei 2026."),
        ("Triwulan", "PERIODE TW1–TW4. Target periode memakai bobot 1/4."),
        ("Semester", "PERIODE S1–S2. Target periode memakai bobot 1/2."),
        ("Tahunan", "PERIODE TAHUNAN; bobot target 1; input 1× per tahun."),
    ]:
        guide_kv(ws, r, label, text, 32); r += 1
    r += 1

    guide_section(ws, r, "4. Kolom otomatis/preview"); r += 1
    for label, text in [
        ("KODE_INDIKATOR", "Mengikuti INDIKATOR; jangan diketik manual."),
        ("PUSKESMAS/KECAMATAN/DESA", "Mengikuti KODE_WILAYAH; jangan diketik manual."),
        ("SATUAN", "Mengikuti master indikator."),
        ("TARGET_TAHUNAN", "Pratinjau target dari master; jangan diubah manual."),
    ]:
        guide_kv(ws, r, label, text, 32); r += 1
    r += 1

    guide_section(ws, r, "5. Aturan wajib"); r += 1
    for label, text in [
        ("Satu baris", "Satu baris = satu indikator + satu wilayah + satu periode + satu pola nilai."),
        ("Blank ≠ 0", "Sel kosong berarti belum ada data; angka 0 berarti nol yang dilaporkan."),
        ("Tanpa total", "Jangan menambahkan baris total/subtotal atau merged cell di DATA."),
        ("Tanpa PII", "Jangan masukkan nama, NIK, atau identitas individu."),
        ("Sumber/catatan", "SUMBER_DATA dan CATATAN boleh diisi; jangan menambah kolom."),
    ]:
        guide_kv(ws, r, label, text, 34); r += 1
    r += 1

    guide_section(ws, r, "6. Catatan"); r += 1
    for label, text in [
        ("Sheet referensi", "_REF_IKU, _REF_SATUAN, _REF_PERIODE, _REF_WILAYAH, dan _META disembunyikan dan diproteksi."),
        ("Contoh", "Baris di DATA adalah contoh; ganti dengan data nyata sebelum dipakai."),
        ("Indikator", "_REF_IKU memuat 12 master + 10 contoh semua satuan; tambahkan indikator nyata sesuai _REF_SATUAN."),
        ("Versi", "Template ini adalah format final; penyesuaian parser/aplikasi dilakukan terpisah."),
    ]:
        guide_kv(ws, r, label, text, 30); r += 1


def update_refs(wb):
    ws = wb["_REF_IKU"]
    # Map original prototype type names to the final three patterns.
    for r in range(2, ws.max_row + 1):
        val = ws.cell(row=r, column=5).value
        if isinstance(val, str):
            low = val.strip().lower()
            if low in ("percentage", "percent", "%"):
                ws.cell(row=r, column=5, value="RASIO")
            elif low in ("count", "jumlah"):
                ws.cell(row=r, column=5, value="JUMLAH")
            elif low in ("scalar", "nilai"):
                ws.cell(row=r, column=5, value="NILAI")
    ws.cell(row=1, column=5, value="TIPE_NILAI")

    meta = wb["_META"]
    for r in range(2, meta.max_row + 1):
        key = meta.cell(row=r, column=1).value
        if key == "TEMPLATE_VERSION":
            meta.cell(row=r, column=2, value="2026-11-22-final-3satuan")
        elif key == "GENERATED_AT":
            meta.cell(row=r, column=2, value="2026-11-22T00:00:00Z")
        elif key == "CATATAN":
            meta.cell(row=r, column=2, value="Template final dengan tiga pola nilai: RASIO, JUMLAH, NILAI.")
    # Metadata pola nilai (idempoten).
    existing = {meta.cell(row=r, column=1).value for r in range(2, meta.max_row + 1)}
    if "POLA_NILAI" not in existing:
        row = meta.max_row + 1
        meta.cell(row=row, column=1, value="POLA_NILAI")
        meta.cell(row=row, column=2, value="RASIO, JUMLAH, NILAI")
    if "SATUAN_COUNT" not in existing:
        row = meta.max_row + 1
        meta.cell(row=row, column=1, value="SATUAN_COUNT")
        meta.cell(row=row, column=2, value=9)


def add_annual_period(wb):
    ws = wb["_REF_PERIODE"]
    for r in range(2, ws.max_row + 1):
        if ws.cell(row=r, column=2).value == "TAHUNAN":
            dn = wb.defined_names.get("PERIODE_LIST")
            if dn is not None:
                dn.attr_text = f"_REF_PERIODE!$B$2:$B${ws.max_row}"
            return
    row = ws.max_row + 1
    ws.cell(row=row, column=1, value="yearly")
    ws.cell(row=row, column=2, value="TAHUNAN")
    ws.cell(row=row, column=3, value="Tahunan")
    ws.cell(row=row, column=4, value=1)
    ws.cell(row=row, column=5, value=1)
    for col in range(1, 6):
        ws.cell(row=row, column=col).font = Font(name=FONT, size=9)
        ws.cell(row=row, column=col).border = BORDER
    dn = wb.defined_names.get("PERIODE_LIST")
    if dn is not None:
        dn.attr_text = f"_REF_PERIODE!$B$2:$B${row}"


def add_satuan_ref(wb):
    ws = wb.create_sheet("_REF_SATUAN", 3)
    ws.sheet_state = "hidden"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 34
    ws.column_dimensions["F"].width = 20
    ws.column_dimensions["G"].width = 42
    headers = ["SATUAN", "ALIAS", "TIPE_NILAI", "PADANAN", "FIELD_WAJIB", "AGREGASI", "CONTOH"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i, value=h)
        style_header(c)
    rows = [
        ("(tahun)", "Tahun", "NILAI", "SCALAR", "NILAI", "LAST_VALUE", "UHH; input 1x/tahun"),
        ("Kasus", "", "JUMLAH", "COUNT", "NILAI", "SUM", "Kematian ibu/balita"),
        ("%", "Persentase; (%)", "RASIO", "RATIO", "NUMERATOR + DENOMINATOR", "RATIO_OF_SUMS", "Prevalensi/cakupan"),
        ("Poin", "", "NILAI", "SCALAR", "NILAI", "LAST_VALUE", "AKIP/indeks"),
        ("Rasio", "", "RASIO", "RATIO", "NUMERATOR + DENOMINATOR", "RATIO_OF_SUMS", "Rasio non-persen"),
        ("Dokumen", "", "JUMLAH", "COUNT", "NILAI", "SUM", "Jumlah dokumen"),
        ("Laporan", "", "JUMLAH", "COUNT", "NILAI", "SUM", "Jumlah laporan"),
        ("Berita Acara", "", "JUMLAH", "COUNT", "NILAI", "SUM", "Jumlah berita acara"),
        ("orang", "Orang", "JUMLAH/RASIO", "COUNT/RATIO", "NILAI atau NUMERATOR + DENOMINATOR", "SUM/RATIO_OF_SUMS", "Count atau numerator rasio"),
    ]
    for r, vals in enumerate(rows, 2):
        for c, val in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=val)
            style_body(cell, align="center" if c in (3, 4) else "left")
        ws.row_dimensions[r].height = 24
    ws.freeze_panes = "A2"
    return ws


def add_example_sheet(wb):
    ws = wb.create_sheet("CONTOH", 2)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = TEAL
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 56
    headers = ["TIPE_NILAI", "NUMERATOR", "DENOMINATOR", "NILAI", "KETERANGAN"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i, value=h)
        style_header(c)
    rows = [
        ("RASIO", 55, 400, None, "Persentase/cakupan; DENOMINATOR wajib > 0."),
        ("JUMLAH", None, None, 7, "Count kasus/dokumen/laporan; isi NILAI; DENOMINATOR kosong."),
        ("NILAI", None, None, 73.5, "Scalar/UHH/Poin; NUMERATOR dan DENOMINATOR kosong."),
    ]
    for r, vals in enumerate(rows, 2):
        for c, val in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=val)
            style_body(cell, align="center" if c in (1, 2, 3, 4) else "left")
        ws.row_dimensions[r].height = 26
    ws.merge_cells("A6:E6")
    note = ws["A6"]
    note.value = "CONTOH POLA. Jangan mengunggah sheet ini; isi data nyata di sheet DATA."
    note.font = Font(name=FONT, size=10, bold=True)
    note.fill = fill(YELLOW)
    note.border = BORDER
    note.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[6].height = 30
    ws.freeze_panes = "A2"


def protect_ref(ws):
    for row in ws.iter_rows():
        for cell in row:
            cell.protection = Protection(locked=True)
    ws.protection.sheet = True
    ws.protection.autoFilter = False


def main():
    wb = load_workbook(SRC)
    data = wb["DATA"]
    update_data(data)
    rewrite_guide(wb["PETUNJUK"])
    update_refs(wb)
    add_annual_period(wb)
    add_example_sheet(wb)
    add_satuan_ref(wb)
    for name in ("_REF_IKU", "_REF_SATUAN", "_REF_PERIODE", "_REF_WILAYAH", "_META"):
        protect_ref(wb[name])
    wb.active = 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    STATIC.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    shutil.copy2(OUT, STATIC)
    print("wrote", OUT)
    print("copied", STATIC)


if __name__ == "__main__":
    main()
