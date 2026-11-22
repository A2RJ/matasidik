#!/usr/bin/env python3
"""Generate a proposal BNBA workbook without upload numerator/denominator fields.

The workbook is intentionally separate from the active pilot template. It is a
review artifact for the data model discussed with the business owner:

* BNBA: row-level records from which the application can derive coverage;
* Komponen: operational counts such as LAYANAN and SASARAN;
* Jumlah: a single numeric observation for COUNT/SCALAR indicators.

The active SQLite master is used only to populate dynamic references. The
application parser is not changed by this generator.
"""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation


ROOT = Path(__file__).resolve().parents[4]
DB = ROOT / "backend/data/matasidik.db"
OUT_DIR = ROOT / "assets/templates/bnba/derived"
OUT_FILE = OUT_DIR / "BNBA-Dinamis-Tanpa-Numerator-Denominator.xlsx"
STATIC_FILE = ROOT / "frontend/static/templates" / OUT_FILE.name

NAVY = "1F3864"
BLUE = "2F5597"
GREEN = "548235"
PURPLE = "7030A0"
GRAY = "666666"
PALE_BLUE = "EEF3FA"
LIGHT_BLUE = "D9E2F3"
LIGHT_GREEN = "E2EFDA"
LIGHT_PURPLE = "E4DFEC"
YELLOW = "FFF2CC"
LIGHT_RED = "F8CBAD"
WHITE = "FFFFFF"
MID_GRAY = "BFBFBF"

THIN = Side(style="thin", color=MID_GRAY)
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
BODY = Font(name="Calibri", size=10)
BOLD = Font(name="Calibri", size=10, bold=True)
HEADER = Font(name="Calibri", size=10, bold=True, color=WHITE)
TITLE = Font(name="Calibri", size=18, bold=True, color=WHITE)
SUBTITLE = Font(name="Calibri", size=10, color="404040")


def solid(color: str) -> PatternFill:
    return PatternFill("solid", fgColor=color)


def style_cell(cell, *, align="left", fill_color=None, wrap=False, font=None):
    cell.font = font or BODY
    cell.border = BORDER
    cell.alignment = Alignment(horizontal=align, vertical="top", wrap_text=wrap)
    if fill_color:
        cell.fill = solid(fill_color)


def write_header(ws, row: int, headers: list[str], color: str, height=38):
    for col, value in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col, value=value)
        style_cell(cell, align="center", fill_color=color, wrap=True, font=HEADER)
    ws.row_dimensions[row].height = height


def title_block(ws, cell_range: str, value: str, color: str, height=36):
    ws.merge_cells(cell_range)
    cell = ws[cell_range.split(":")[0]]
    cell.value = value
    cell.font = TITLE
    cell.fill = solid(color)
    cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[cell.row].height = height


def note_block(ws, cell_range: str, value: str, color=YELLOW, height=48):
    ws.merge_cells(cell_range)
    cell = ws[cell_range.split(":")[0]]
    cell.value = value
    cell.font = BODY
    cell.fill = solid(color)
    cell.border = BORDER
    cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.row_dimensions[cell.row].height = height


def section(ws, row: int, title: str, color=BLUE):
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=3)
    cell = ws.cell(row=row, column=2, value=title)
    cell.font = Font(name="Calibri", size=11, bold=True, color=WHITE)
    cell.fill = solid(color)
    cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 24


def kv(ws, row: int, label: str, value: str, height=34):
    left = ws.cell(row=row, column=2, value=label)
    right = ws.cell(row=row, column=3, value=value)
    style_cell(left, fill_color=PALE_BLUE, wrap=True, font=BOLD)
    style_cell(right, wrap=True)
    ws.row_dimensions[row].height = height


def list_validation(ws, cell_range: str, formula: str, title: str, prompt: str):
    validation = DataValidation(type="list", formula1=formula, allow_blank=True)
    validation.errorTitle = "Nilai tidak valid"
    validation.error = "Pilih nilai dari sheet Referensi."
    validation.promptTitle = title
    validation.prompt = prompt
    ws.add_data_validation(validation)
    validation.add(cell_range)


def number_validation(ws, cell_range: str, title: str, prompt: str):
    validation = DataValidation(
        type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True
    )
    validation.errorTitle = "Angka tidak valid"
    validation.error = "Isi angka nol atau lebih."
    validation.promptTitle = title
    validation.prompt = prompt
    ws.add_data_validation(validation)
    validation.add(cell_range)


def protect_reference(ws):
    ws.protection.sheet = True
    ws.protection.formatCells = False
    ws.protection.formatColumns = False
    ws.protection.formatRows = False


def load_master():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    execute = con.execute
    indicators = [dict(row) for row in execute(
        """
        SELECT i.kode, i.nama, i.satuan, i.tipe_nilai, i.frekuensi,
               i.numerator_label, i.denominator_label,
               l.kode AS iku_kode, l.nama AS iku_nama,
               c.kode AS kategori_kode
        FROM indikator i
        JOIN indikator_label il ON il.indikator_id = i.id AND il.is_primary = 1
        JOIN label l ON l.id = il.label_id
        LEFT JOIN dashboard_category c ON c.id = l.category_id
        WHERE i.aktif = 1 AND l.aktif = 1
        ORDER BY i.kode
        """
    )]
    ikus = [dict(row) for row in execute(
        """
        SELECT DISTINCT l.kode, l.nama, l.tipe, l.parent_id,
               CASE WHEN l.allow_direct_input = 1 AND l.is_rollup_only = 0
                    THEN 'YA' ELSE 'TIDAK' END AS boleh_input
        FROM label l
        JOIN indikator_label il ON il.label_id = l.id
        JOIN indikator i ON i.id = il.indikator_id AND i.aktif = 1
        WHERE l.aktif = 1
        ORDER BY l.kode
        """
    )]
    faskes = [dict(row) for row in execute(
        "SELECT kode, nama FROM faskes WHERE aktif = 1 ORDER BY kode"
    )]
    wilayah = [dict(row) for row in execute(
        "SELECT kode, nama, level, parent_id FROM wilayah ORDER BY kode"
    )]
    periods = [dict(row) for row in execute(
        "SELECT kode, tahun, bulan, status FROM periode ORDER BY tahun, bulan"
    )]
    categories = [dict(row) for row in execute(
        "SELECT kode, nama, jenis FROM dashboard_category WHERE aktif = 1 ORDER BY urutan, kode"
    )]
    con.close()
    return indicators, ikus, faskes, wilayah, periods, categories


def reference_ranges(ws, master):
    indicators, ikus, faskes, wilayah, periods, categories = master
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = GREEN
    for col, width in {
        "A": 22, "B": 42, "C": 24, "D": 20, "E": 22,
        "F": 20, "G": 24, "H": 24, "I": 24, "J": 24,
    }.items():
        ws.column_dimensions[col].width = width

    title_block(ws, "A1:J1", "REFERENSI MASTER — TEMPLATE DINAMIS", GREEN)
    note_block(
        ws,
        "A2:J2",
        "Sumber daftar indikator, IKU, faskes, wilayah, dan periode: master pilot aplikasi. "
        "Workbook ini adalah format usulan; parser pilot saat ini belum membaca sheet BNBA, Komponen, dan Jumlah.",
        LIGHT_GREEN,
        42,
    )

    ranges = {}
    row = 4

    def table(title, headers, rows, color=BLUE):
        nonlocal row
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=len(headers))
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = Font(name="Calibri", size=11, bold=True, color=WHITE)
        cell.fill = solid(color)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.row_dimensions[row].height = 24
        header_row = row + 1
        write_header(ws, header_row, headers, color, 30)
        first = row + 2
        for current, values in enumerate(rows, first):
            for col, value in enumerate(values, 1):
                style_cell(ws.cell(row=current, column=col, value=value), wrap=True)
            ws.row_dimensions[current].height = 28
        last = first + max(len(rows) - 1, 0)
        row = last + 3
        return first, last

    input_modes = [
        ["BNBA", "Data per record/subjek", "RATIO", "UNION_DISTINCT", "record_ref + status pelayanan"],
        ["KOMPONEN", "Jumlah operasional berlabel", "RATIO", "SUM_DELTA", "kode_komponen + jumlah"],
        ["JUMLAH", "Jumlah/nilai tunggal", "COUNT/SCALAR", "SUM_DELTA atau SNAPSHOT", "jumlah"],
    ]
    ranges["modes"] = table(
        "1. Mode input usulan",
        ["mode_input", "makna", "tipe_nilai", "upload_ulang", "field utama"],
        input_modes,
    )

    indicator_rows = []
    component_rows = []
    for item in indicators:
        tipe = (item.get("tipe_nilai") or "RATIO").upper()
        if tipe == "RATIO":
            mode = "BNBA atau KOMPONEN"
            repeat = "UNION_DISTINCT / SUM_DELTA"
            component_rows.extend([
                [item["kode"], "LAYANAN", item.get("numerator_label") or "Jumlah layanan sesuai standar", "HASIL_LAYANAN"],
                [item["kode"], "SASARAN", item.get("denominator_label") or "Jumlah sasaran", "POPULASI_SASARAN"],
            ])
        elif tipe == "COUNT":
            mode = "JUMLAH"
            repeat = "SUM_DELTA"
        else:
            mode = "JUMLAH"
            repeat = "SNAPSHOT"
        indicator_rows.append([
            item["kode"], item["nama"], item.get("satuan") or "", tipe,
            item.get("frekuensi") or "", mode, repeat, item.get("iku_kode") or "",
            item.get("numerator_label") or "", item.get("denominator_label") or "",
        ])
    ranges["indicators"] = table(
        "2. Indikator aktif dan aturan input usulan",
        [
            "kode_indikator", "nama", "satuan", "tipe_nilai", "frekuensi",
            "mode_input", "upload_ulang", "kode_iku_utama", "label_layanan", "label_sasaran",
        ],
        indicator_rows,
    )
    ranges["components"] = table(
        "3. Komponen jumlah untuk indikator rasio",
        ["kode_indikator", "kode_komponen", "label_jumlah", "peran_data"],
        component_rows,
    )
    ranges["faskes"] = table(
        "4. Faskes",
        ["kode_faskes", "nama"],
        [[row["kode"], row["nama"]] for row in faskes],
    )
    scope_rows = []
    for item in wilayah:
        scope_rows.append([
            item["kode"], item["nama"], item["level"].upper(), item.get("parent_id") or "",
        ])
    ranges["scope"] = table(
        "5. Wilayah",
        ["scope_code", "nama", "scope_type", "parent_id"],
        scope_rows,
    )
    period_rows = [[row["kode"], row["tahun"], row["bulan"], row["status"]] for row in periods]
    ranges["periods"] = table(
        "6. Periode terdaftar",
        ["periode", "tahun", "bulan", "status"],
        period_rows,
    )
    iku_rows = [[row["kode"], row["nama"], row["tipe"], row["boleh_input"]] for row in ikus]
    ranges["ikus"] = table(
        "7. IKU yang terhubung ke indikator",
        ["kode_iku", "nama", "tipe", "boleh_input_langsung"],
        iku_rows,
    )
    ranges["categories"] = table(
        "8. Kategori dashboard",
        ["kode", "nama", "jenis"],
        [[row["kode"], row["nama"], row["jenis"]] for row in categories],
    )
    note_block(
        ws,
        f"A{row}:J{row}",
        "Aturan penting: sheet BNBA menghitung data unik; sheet Komponen menghitung tambahan; sheet Jumlah "
        "dipakai untuk COUNT/SCALAR. Periode tahunan ditulis YYYY, periode bulanan YYYY-MM. Tampilan 01/2026 "
        "di aplikasi dapat dipetakan ke kode 2026-01.",
        YELLOW,
        52,
    )
    protect_reference(ws)
    return ranges


def setup_data_sheet(ws, headers, color, widths, comments):
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = color
    write_header(ws, 1, headers, color)
    for col, header in enumerate(headers, 1):
        letter = get_column_letter(col)
        ws.column_dimensions[letter].width = widths.get(header, 18)
        if header in comments:
            ws.cell(row=1, column=col).comment = Comment(comments[header], "MATA SIDIK")
    for row in range(2, 502):
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=row, column=col)
            style_cell(cell, align="right" if header in {"jumlah", "record_ref"} else "left")
            cell.protection = Protection(locked=False)
            if header == "jumlah":
                cell.number_format = "0.###"
        ws.row_dimensions[row].height = 19
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}501"
    ws.print_title_rows = "1:1"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def apply_common_validations(ws, ranges, headers):
    positions = {name: index + 1 for index, name in enumerate(headers)}

    def range_ref(key, col=1):
        first, last = ranges[key]
        return f"=Referensi!${get_column_letter(col)}${first}:${get_column_letter(col)}${last}"

    if "kode_faskes" in positions:
        col = get_column_letter(positions["kode_faskes"])
        list_validation(ws, f"{col}2:{col}501", range_ref("faskes"), "Faskes", "Pilih kode faskes.")
    if "kode_indikator" in positions:
        col = get_column_letter(positions["kode_indikator"])
        list_validation(ws, f"{col}2:{col}501", range_ref("indicators"), "Indikator", "Pilih kode indikator aktif.")
    if "kode_iku" in positions:
        col = get_column_letter(positions["kode_iku"])
        list_validation(ws, f"{col}2:{col}501", range_ref("ikus"), "IKU", "Pilih IKU yang terhubung.")
    if "scope_type" in positions:
        col = get_column_letter(positions["scope_type"])
        list_validation(ws, f"{col}2:{col}501", '"DESA,KECAMATAN,KABUPATEN"', "Level wilayah", "Pilih level wilayah.")
    if "scope_code" in positions:
        col = get_column_letter(positions["scope_code"])
        list_validation(ws, f"{col}2:{col}501", range_ref("scope"), "Wilayah", "Pilih kode wilayah.")
    if "status_sasaran" in positions:
        col = get_column_letter(positions["status_sasaran"])
        list_validation(ws, f"{col}2:{col}501", '"YA,TIDAK"', "Status sasaran", "YA dihitung sebagai populasi sasaran.")
    if "status_pelayanan" in positions:
        col = get_column_letter(positions["status_pelayanan"])
        list_validation(
            ws,
            f"{col}2:{col}501",
            '"SESUAI_STANDAR,BELUM_DILAYANI,TIDAK_SESUAI_STANDAR"',
            "Status pelayanan",
            "Dipakai aplikasi untuk menghitung hasil layanan.",
        )
    if "kode_komponen" in positions:
        col = get_column_letter(positions["kode_komponen"])
        list_validation(ws, f"{col}2:{col}501", range_ref("components", 2), "Komponen", "Pilih komponen sesuai indikator.")
    if "jumlah" in positions:
        col = get_column_letter(positions["jumlah"])
        number_validation(ws, f"{col}2:{col}501", "Jumlah", "Isi angka nol atau lebih.")


def write_petunjuk(ws):
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = BLUE
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 112
    title_block(ws, "B1:C1", "BNBA DINAMIS — TANPA UPLOAD NUMERATOR/DENOMINATOR", NAVY)
    note_block(
        ws,
        "B2:C3",
        "FORMAT USULAN UNTUK REVIEW. Template ini memisahkan data individu, komponen jumlah, dan nilai tunggal. "
        "Parser pilot aplikasi saat ini belum membaca format baru ini.",
        YELLOW,
        42,
    )
    row = 5
    section(ws, row, "1. Pilih sheet sesuai tipe data")
    row += 1
    for label, value in [
        ("BNBA", "Satu baris = satu record/subjek. Aplikasi menghitung record sasaran dan record yang dilayani.") ,
        ("Komponen", "Satu baris = satu jenis jumlah seperti LAYANAN atau SASARAN. Tidak ada kolom numerator/denominator."),
        ("Jumlah", "Satu baris = satu angka jumlah/nilai untuk indikator COUNT atau SCALAR, termasuk input tahunan."),
    ]:
        kv(ws, row, label, value)
        row += 1
    row += 1
    section(ws, row, "2. Aturan data BNBA")
    row += 1
    for label, value in [
        ("record_ref", "Gunakan ID pseudonim yang stabil. Jangan gunakan nama atau NIK."),
        ("status_sasaran", "YA dihitung sebagai denominator internal; TIDAK tidak dihitung."),
        ("status_pelayanan", "SESUAI_STANDAR dihitung sebagai numerator internal."),
        ("upload ulang", "Record_ref yang sama digabung satu kali; record baru menambah hasil periode."),
    ]:
        kv(ws, row, label, value)
        row += 1
    row += 1
    section(ws, row, "3. Periode dan indikator")
    row += 1
    for label, value in [
        ("Bulanan", "Gunakan YYYY-MM, misalnya 2026-01 dan 2026-05."),
        ("Tahunan", "Gunakan YYYY, misalnya 2026. Untuk COUNT/SCALAR, nilai dapat diinput langsung di aplikasi."),
        ("Master", "Kode indikator, IKU, satuan, dan frekuensi mengikuti sheet Referensi dari master aplikasi."),
        ("IKU", "Gunakan IKU yang terhubung ke indikator. IKU rollup tidak diinput langsung."),
    ]:
        kv(ws, row, label, value)
        row += 1
    row += 1
    section(ws, row, "4. Catatan implementasi")
    row += 1
    for label, value in [
        ("Belum aktif", "Format ini belum menjadi kontrak upload aplikasi; perlu perubahan parser, penyimpanan, dan kalkulasi."),
        ("Tidak ada formula", "Jangan menambahkan formula atau subtotal pada sheet data."),
        ("Referensi", "Sheet Referensi adalah salinan master saat generator dijalankan; bukan tempat mengubah master."),
    ]:
        kv(ws, row, label, value)
        row += 1
    protect_reference(ws)


def write_examples(ws):
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = GREEN
    title_block(ws, "A1:K1", "CONTOH — ANGKA FIKTIF", GREEN)
    note_block(ws, "A2:K2", "Jangan unggah sheet Contoh. Semua kode dan nilai di sini hanya ilustrasi.", LIGHT_GREEN, 30)

    sections = [
        (
            4,
            "Contoh BNBA — rasio otomatis",
            ["periode", "kode_faskes", "kode_iku", "kode_indikator", "scope_type", "scope_code", "record_ref", "status_sasaran", "status_pelayanan", "tanggal_pelayanan", "catatan"],
            [
                ["2026-05", "PKM-TALIWANG", "CONTOH-IKU-IBU", "CONTOH-IBU-HAMIL", "DESA", "5201.01.01", "SUBJ-0001", "YA", "SESUAI_STANDAR", "2026-05-04", "Fiktif"],
                ["2026-05", "PKM-TALIWANG", "CONTOH-IKU-IBU", "CONTOH-IBU-HAMIL", "DESA", "5201.01.01", "SUBJ-0002", "YA", "BELUM_DILAYANI", "", "Fiktif"],
            ],
            BLUE,
        ),
        (
            9,
            "Contoh Komponen — jumlah operasional",
            ["periode", "kode_faskes", "kode_iku", "kode_indikator", "scope_type", "scope_code", "kode_komponen", "jumlah", "catatan"],
            [
                ["2026-05", "PKM-TALIWANG", "CONTOH-IKU-IBU", "CONTOH-IBU-HAMIL", "DESA", "5201.01.01", "LAYANAN", 92, "Fiktif"],
                ["2026-05", "PKM-TALIWANG", "CONTOH-IKU-IBU", "CONTOH-IBU-HAMIL", "DESA", "5201.01.01", "SASARAN", 120, "Fiktif"],
            ],
            PURPLE,
        ),
        (
            14,
            "Contoh Jumlah — COUNT tahunan",
            ["periode", "kode_faskes", "kode_iku", "kode_indikator", "scope_type", "scope_code", "jumlah", "catatan"],
            [["2026", "PKM-TALIWANG", "CONTOH-IKU-KASUS", "CONTOH-KEMATIAN-IBU", "KABUPATEN", "5201", 3, "Fiktif"]],
            GRAY,
        ),
    ]
    for start, title, headers, rows, color in sections:
        ws.merge_cells(start_row=start, start_column=1, end_row=start, end_column=len(headers))
        cell = ws.cell(row=start, column=1, value=title)
        cell.font = Font(name="Calibri", size=11, bold=True, color=WHITE)
        cell.fill = solid(color)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        write_header(ws, start + 1, headers, color, 36)
        for row_offset, values in enumerate(rows, start + 2):
            for col, value in enumerate(values, 1):
                style_cell(ws.cell(row=row_offset, column=col, value=value), fill_color=LIGHT_GREEN, wrap=True)
        ws.row_dimensions[start].height = 24
    note_block(
        ws,
        "A18:K18",
        "Contoh BNBA: denominator internal = 2 record sasaran; numerator internal = 1 record sesuai standar. "
        "Contoh Komponen: aplikasi menggunakan jumlah LAYANAN dan SASARAN. Contoh Jumlah: aplikasi menyimpan angka 3.",
        YELLOW,
        44,
    )
    protect_reference(ws)


def main():
    master = load_master()
    indicators, ikus, faskes, wilayah, periods, categories = master
    workbook = Workbook()
    petunjuk = workbook.active
    petunjuk.title = "Petunjuk"
    bnba = workbook.create_sheet("BNBA")
    komponen = workbook.create_sheet("Komponen")
    jumlah = workbook.create_sheet("Jumlah")
    referensi = workbook.create_sheet("Referensi")
    contoh = workbook.create_sheet("Contoh")

    ranges = reference_ranges(referensi, master)
    write_petunjuk(petunjuk)

    common_comments = {
        "periode": "Bulanan YYYY-MM atau tahunan YYYY. Gunakan periode yang terdaftar di aplikasi.",
        "kode_faskes": "Faskes pengunggah/pemilik data.",
        "kode_iku": "IKU yang terhubung ke indikator; IKU rollup tidak menerima input langsung.",
        "kode_indikator": "Kode indikator aktif dari master.",
        "scope_type": "Level wilayah: DESA, KECAMATAN, atau KABUPATEN.",
        "scope_code": "Kode wilayah resmi sesuai scope_type.",
        "catatan": "Catatan tambahan, boleh kosong.",
    }
    bnba_headers = [
        "periode", "kode_faskes", "kode_iku", "kode_indikator", "scope_type", "scope_code",
        "record_ref", "status_sasaran", "status_pelayanan", "tanggal_pelayanan", "catatan",
    ]
    setup_data_sheet(
        bnba,
        bnba_headers,
        BLUE,
        {"periode": 14, "kode_faskes": 18, "kode_iku": 22, "kode_indikator": 24, "scope_type": 14, "scope_code": 18, "record_ref": 24, "status_sasaran": 18, "status_pelayanan": 26, "tanggal_pelayanan": 20, "catatan": 32},
        {**common_comments, "record_ref": "ID pseudonim stabil untuk deduplikasi; jangan gunakan nama/NIK.", "status_sasaran": "YA dihitung sebagai sasaran.", "status_pelayanan": "SESUAI_STANDAR dihitung sebagai layanan.", "tanggal_pelayanan": "Opsional; format YYYY-MM-DD."},
    )
    apply_common_validations(bnba, ranges, bnba_headers)

    komponen_headers = [
        "periode", "kode_faskes", "kode_iku", "kode_indikator", "scope_type", "scope_code", "kode_komponen", "jumlah", "catatan",
    ]
    setup_data_sheet(
        komponen,
        komponen_headers,
        PURPLE,
        {"periode": 14, "kode_faskes": 18, "kode_iku": 22, "kode_indikator": 24, "scope_type": 14, "scope_code": 18, "kode_komponen": 20, "jumlah": 14, "catatan": 34},
        {**common_comments, "kode_komponen": "Gunakan LAYANAN atau SASARAN yang terdaftar untuk indikator.", "jumlah": "Jumlah operasional; aplikasi memetakan berdasarkan kode_komponen."},
    )
    apply_common_validations(komponen, ranges, komponen_headers)

    jumlah_headers = [
        "periode", "kode_faskes", "kode_iku", "kode_indikator", "scope_type", "scope_code", "jumlah", "catatan",
    ]
    setup_data_sheet(
        jumlah,
        jumlah_headers,
        GRAY,
        {"periode": 14, "kode_faskes": 18, "kode_iku": 22, "kode_indikator": 24, "scope_type": 14, "scope_code": 18, "jumlah": 16, "catatan": 34},
        {**common_comments, "jumlah": "Nilai tunggal untuk COUNT/SCALAR; untuk tahunan dapat diinput melalui aplikasi."},
    )
    apply_common_validations(jumlah, ranges, jumlah_headers)

    write_examples(contoh)
    workbook.active = 0
    workbook.properties.title = "BNBA Dinamis — Tanpa Upload Numerator/Denominator"
    workbook.properties.subject = "Format usulan data BNBA, komponen, dan jumlah"
    workbook.properties.creator = "MATA SIDIK"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    STATIC_FILE.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(OUT_FILE)
    shutil.copy2(OUT_FILE, STATIC_FILE)
    print(f"Wrote {OUT_FILE}")
    print(f"Copied {STATIC_FILE}")
    print(f"Indicators: {len(indicators)}; IKU refs: {len(ikus)}; faskes: {len(faskes)}; periods: {len(periods)}")


if __name__ == "__main__":
    main()
