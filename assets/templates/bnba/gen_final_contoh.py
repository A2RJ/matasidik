#!/usr/bin/env python3
"""Build the source and final BNBA templates from the business workbook.

Requires: python3 -m pip install openpyxl
Run from any directory: python3 assets/templates/bnba/gen_final_contoh.py

What this script does:
1. Rebuilds ``template-upload-contoh.xlsx``:
   - 18-column DATA sheet (adds KATEGORI).
   - _REF_IKU from sheet 2 of ``Proses Bisnis Mata Sidik.xlsx``.
   - _REF_KATEGORI with the eight dashboard categories.
   - Ten example rows covering all units present in sheet 2.
2. Builds ``assets/templates/bnba/template-bnba-dinamis.xlsx``:
   - Adds CONTOH and _REF_SATUAN.
   - Adds formulas, validation, conditional formatting, and protection.
   - Copies the result to ``frontend/static/templates/``.

The source workbook is rewritten in place. A backup is stored in
``assets/templates/bnba/arsip/template-upload-contoh-sebelum-kategori.xlsx``
before the first run of this version.
"""

from __future__ import annotations

import re
import shutil
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.formatting.formatting import ConditionalFormattingList
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "template-upload-contoh.xlsx"
BIZ = ROOT / "Proses Bisnis Mata Sidik.xlsx"
OUT = ROOT / "assets/templates/bnba/template-bnba-dinamis.xlsx"
STATIC = ROOT / "frontend/static/templates/template-bnba-dinamis.xlsx"

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

HEADERS = [
    "NO",
    "INDIKATOR",
    "KATEGORI",
    "KODE_INDIKATOR",
    "TAHUN",
    "PERIODE",
    "KODE_WILAYAH",
    "PUSKESMAS",
    "KECAMATAN",
    "DESA",
    "TIPE_NILAI",
    "NUMERATOR",
    "DENOMINATOR",
    "NILAI",
    "SATUAN",
    "TARGET_TAHUNAN",
]
COL = {name: idx for idx, name in enumerate(HEADERS, 1)}
LAST_COL = len(HEADERS)  # 16

REF_IKU_HEADERS = [
    "KODE_INDIKATOR",
    "LABEL_DROPDOWN",
    "NAMA_INDIKATOR",
    "SATUAN",
    "TIPE_NILAI",
    "FREKUENSI",
    "LABEL_SUMBER",
    "DIMENSI_WAJIB",
    "POLARITAS",
    "TARGET_TAHUNAN",
    "SATUAN_TARGET",
    "BASIS_TARGET",
    "METODE_INPUT",
    "PJ_BIDANG",
    "PJ_TIMKER",
    "KATEGORI",
    "SUMBER_BARIS",
    "CATATAN",
]
REF_IKU_COL = {name: idx for idx, name in enumerate(REF_IKU_HEADERS, 1)}

# Eight dashboard categories. Codes match dashboard_category seed
# (backend/internal/repository/sqlite/migrations/006_dashboard_category.sql).
CATEGORIES = [
    (
        "IKU",
        "IKU (Tujuan dan Sasaran)",
        "Capaian Kinerja Indikator Kinerja Utama (IKU) (Indikator Tujuan dan Sasaran)",
        "LABEL",
        1,
        "Termasuk label Indikator Sasaran.",
    ),
    (
        "IKK",
        "IKK",
        "Capaian Kinerja Indikator Kinerja Kunci (IKK)",
        "LABEL",
        2,
        "",
    ),
    (
        "SPM",
        "SPM",
        "Capaian Kinerja Standar Pelayanan Minimal (SPM)",
        "LABEL",
        3,
        "12 indikator SPM pada docs/03-contoh-data.md.",
    ),
    (
        "RIBK",
        "RIBK",
        "Capaian Kinerja Indikator Kinerja RIBK",
        "LABEL",
        4,
        "",
    ),
    (
        "PROGRAM",
        "Program",
        "Capaian Kinerja Indikator Kinerja Program",
        "LABEL",
        5,
        "",
    ),
    (
        "KEGIATAN",
        "Kegiatan",
        "Capaian Kinerja Indikator Kinerja Kegiatan",
        "LABEL",
        6,
        "",
    ),
    (
        "SUB_KEGIATAN",
        "Sub Kegiatan",
        "Capaian Kinerja Indikator Kinerja Sub Kegiatan",
        "LABEL",
        7,
        "",
    ),
    (
        "BIDANG_TIMKER",
        "Bidang/Sekretariat/Tim Kerja",
        "Capaian Kinerja Indikator Kinerja Bidang/Sekretariat/Tim Kerja",
        "OWNER",
        8,
        "Dimensi pemilik data; tidak dipetakan otomatis dari label Bidang/Timker. Pilih manual bila indikator memang bidang/timker.",
    ),
]

# Existing SPM metadata from the pilot master. Source rows 17-28 are the
# twelve SPM indicators; these values are preserved from the previous
# template and docs/03-contoh-data.md.
SPM_ROWS = {
    17: (2000, "layanan", "numerator"),
    18: (100, "%", "value"),
    19: (100, "%", "value"),
    20: (100, "%", "value"),
    21: (100, "%", "value"),
    22: (100, "%", "value"),
    23: (100, "%", "value"),
    24: (100, "%", "value"),
    25: (100, "%", "value"),
    26: (100, "%", "value"),
    27: (100, "%", "value"),
    28: (100, "%", "value"),
}

# Example targets for the ten DATA examples. These are illustrative only and
# are marked "Target contoh" in _REF_IKU; they are not official master targets.
EXAMPLE_TARGETS = {
    5: (75, "tahun"),
    6: (10, "Kasus"),
    8: (100, "%"),
    10: (100, "%"),
    16: (85, "Poin"),
    44: (2, "Rasio"),
    53: (12, "Dokumen"),
    55: (5, "Laporan"),
    60: (3, "Berita Acara"),
}

# Ten DATA examples; one per sheet-2 unit. Row numbers refer to sheet 2.
EXAMPLE_ROWS = [5, 6, 8, 10, 16, 17, 44, 53, 55, 60]

TEAL = "0F766E"
TEAL_LIGHT = "E6F4F1"
YELLOW = "FFF8E7"
DANGER = "FF7A7A"  # merah, selaras --nb-red frontend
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


def style_body(cell, align="left", color=WHITE, wrap=True):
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


def set_defined_name(wb, name: str, attr_text: str):
    if name in wb.defined_names:
        wb.defined_names[name].attr_text = attr_text
    else:
        wb.defined_names[name] = DefinedName(name, attr_text=attr_text)


def normalize_satuan(value: str) -> str:
    s = str(value or "").strip()
    low = s.lower()
    if low in ("%", "persentase", "(%)", "percent", "percentage"):
        return "%"
    if low in ("(tahun)", "tahun"):
        return "(tahun)"
    if low in ("poin", "point", "points"):
        return "Poin"
    if low in ("rasio", "ratio"):
        return "Rasio"
    if low in ("kasus", "case"):
        return "Kasus"
    if low == "dokumen":
        return "Dokumen"
    if low == "laporan":
        return "Laporan"
    if low == "berita acara":
        return "Berita Acara"
    if low == "orang":
        return "orang"
    return s


def tipe_for_satuan(satuan: str) -> str:
    s = (satuan or "").strip().lower()
    if s in ("%", "rasio"):
        return "RASIO"
    if s in ("kasus", "dokumen", "laporan", "berita acara", "orang"):
        return "JUMLAH"
    if s in ("(tahun)", "poin"):
        return "NILAI"
    return ""


def map_categories(raw_label: str) -> str:
    """Map source Label Indikator tokens to the eight dashboard categories."""
    mapping = {
        "iku": "IKU",
        "indikator sasaran": "IKU",
        "ikk": "IKK",
        "spm": "SPM",
        "ribk": "RIBK",
        "program": "PROGRAM",
        "kegiatan": "KEGIATAN",
        "sub kegiatan": "SUB_KEGIATAN",
    }
    seen: list[str] = []
    for token in re.split(r"[;,]", str(raw_label or "")):
        t = " ".join(token.split()).strip()
        if not t:
            continue
        low = t.lower()
        # "Bidang ..." and "Timker ..." in the source Label Indikator are PJ
        # dimensions, not taxonomy categories (docs/02 line 8). They are
        # stored in PJ_BIDANG/PJ_TIMKER and must not be auto-mapped to
        # BIDANG_TIMKER.
        code = mapping.get(low)
        if code and code not in seen:
            seen.append(code)
    return "; ".join(seen)


def load_business_indicators() -> list[dict]:
    """Read sheet 2 (Daftar Indikator Kinerja) rows 5..61."""
    wb = load_workbook(BIZ, data_only=True)
    ws = wb["Daftar Indikator Kinerja"]
    indicators: list[dict] = []
    for r in range(5, ws.max_row + 1):
        name = ws.cell(row=r, column=2).value
        if not name:
            continue
        name = " ".join(str(name).split())
        if name.lower().startswith("dst "):
            continue
        satuan = ws.cell(row=r, column=3).value
        if satuan:
            satuan = normalize_satuan(str(satuan))
        else:
            units = re.findall(r"\(([^()]*)\)\s*$", name)
            satuan = normalize_satuan(units[-1]) if units else ""
        raw_label = str(ws.cell(row=r, column=5).value or "").strip()
        pj_bidang = str(ws.cell(row=r, column=7).value or "").strip()
        pj_timker = str(ws.cell(row=r, column=8).value or "").strip()
        kategori = map_categories(raw_label)
        if r in SPM_ROWS:
            # The source label is blank for the twelve SPM rows. Preserve the
            # documented SPM mapping from docs/03-contoh-data.md and the pilot
            # master, and record it transparently in CATATAN.
            raw_label = "SPM"
            kategori = "SPM"
        indicators.append(
            {
                "source_row": r,
                "name": name,
                "satuan": satuan,
                "tipe": tipe_for_satuan(satuan),
                "raw_label": raw_label,
                "kategori": kategori,
                "pj_bidang": pj_bidang,
                "pj_timker": pj_timker,
            }
        )
    return indicators


def code_for(source_row: int) -> str:
    return f"SRC-{source_row:03d}"


def label_for(indicator: dict) -> str:
    return f"[{code_for(indicator['source_row'])}] {indicator['name']} — {indicator['satuan']}"


def ref_iku_row(indicator: dict) -> list:
    source_row = indicator["source_row"]
    satuan = indicator["satuan"]
    kategori = indicator["kategori"]
    raw_label = indicator["raw_label"]
    frekuensi = ""
    dimensi = ""
    polaritas = ""
    target = ""
    satuan_target = ""
    basis = ""
    metode = ""
    pj_bidang = indicator["pj_bidang"]
    pj_timker = indicator["pj_timker"]
    catatan = "Label di sheet 2 kosong." if not raw_label else "Label dari sheet 2. Bidang/Timker masuk PJ, bukan KATEGORI."

    if source_row == 5:
        frekuensi = "yearly"
        dimensi = "kabupaten"
        catatan = "Input 1x/tahun, level kabupaten (sheet 2)."
    elif source_row in (6, 7):
        dimensi = "desa"
        catatan = "Di-breakdown desa/puskesmas/kecamatan (sheet 2). Bidang/Timker masuk PJ, bukan KATEGORI."
    elif source_row in SPM_ROWS:
        target, satuan_target, basis = SPM_ROWS[source_row]
        frekuensi = "monthly"
        dimensi = "puskesmas"
        polaritas = "higher"
        metode = "upload"
        pj_bidang = "Bidang Kesehatan Masyarakat"
        pj_timker = "Timker SPM"
        raw_label = "SPM"
        kategori = "SPM"
        catatan = "Kategori SPM dari docs/03; label di sheet 2 kosong."

    if source_row in EXAMPLE_TARGETS and source_row not in SPM_ROWS:
        target, satuan_target = EXAMPLE_TARGETS[source_row]
        catatan = f"{catatan} Target contoh."

    return [
        code_for(source_row),
        label_for(indicator),
        indicator["name"],
        satuan,
        indicator["tipe"],
        frekuensi,
        raw_label,
        dimensi,
        polaritas,
        target,
        satuan_target,
        basis,
        metode,
        pj_bidang,
        pj_timker,
        kategori,
        source_row,
        catatan,
    ]


def build_ref_iku(wb, indicators: list[dict]):
    if "_REF_IKU" in wb.sheetnames:
        wb.remove(wb["_REF_IKU"])
    ws = wb.create_sheet("_REF_IKU", 2)
    ws.sheet_state = "hidden"
    ws.sheet_view.showGridLines = False
    widths = [16, 62, 52, 12, 12, 12, 38, 14, 12, 14, 14, 12, 12, 30, 18, 34, 12, 48]
    for idx, width in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
    for idx, header in enumerate(REF_IKU_HEADERS, 1):
        style_header(ws.cell(row=1, column=idx, value=header))
    for r, indicator in enumerate(indicators, 2):
        for c, value in enumerate(ref_iku_row(indicator), 1):
            cell = ws.cell(row=r, column=c, value=value)
            style_body(cell, align="center" if c in (1, 4, 5, 6, 9, 10, 11, 17) else "left", color=WHITE)
        ws.row_dimensions[r].height = 30
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:R{len(indicators) + 1}"
    set_defined_name(wb, "IKU_LIST", f"_REF_IKU!$B$2:$B${len(indicators) + 1}")
    return ws


def build_ref_kategori(wb):
    if "_REF_KATEGORI" in wb.sheetnames:
        wb.remove(wb["_REF_KATEGORI"])
    ws = wb.create_sheet("_REF_KATEGORI", 3)
    ws.sheet_state = "hidden"
    ws.sheet_view.showGridLines = False
    headers = ["KODE_KATEGORI", "NAMA_KATEGORI", "LABEL_DASHBOARD", "JENIS", "URUTAN", "CATATAN"]
    widths = [18, 30, 78, 12, 8, 58]
    for idx, width in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
    for idx, header in enumerate(headers, 1):
        style_header(ws.cell(row=1, column=idx, value=header))
    for r, row in enumerate(CATEGORIES, 2):
        for c, value in enumerate(row, 1):
            cell = ws.cell(row=r, column=c, value=value)
            style_body(cell, align="center" if c in (1, 4, 5) else "left", color=WHITE)
        ws.row_dimensions[r].height = 44
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:F{len(CATEGORIES) + 1}"
    set_defined_name(wb, "KATEGORI_LIST", f"_REF_KATEGORI!$A$2:$A${len(CATEGORIES) + 1}")
    return ws


def ensure_kategori_column(ws):
    headers = [ws.cell(row=1, column=c).value for c in range(1, ws.max_column + 1)]
    if headers == HEADERS:
        return
    # Migrate the previous 18-column DATA (KATEGORI + SUMBER_DATA + CATATAN)
    # to the new 16-column layout by dropping the last two columns.
    if headers == HEADERS + ["SUMBER_DATA", "CATATAN"]:
        ws.delete_cols(len(HEADERS) + 1, 2)
        return
    if "KATEGORI" in headers:
        raise SystemExit("DATA has KATEGORI but a different header order; inspect the workbook before rebuilding.")
    if headers != HEADERS[:2] + HEADERS[3:]:
        raise SystemExit(f"Unexpected DATA headers: {headers}")
    ws.insert_cols(COL["KATEGORI"])
    header = ws.cell(row=1, column=COL["KATEGORI"], value="KATEGORI")
    source = ws.cell(row=1, column=COL["KODE_INDIKATOR"])
    header._style = copy(source._style)
    header.font = Font(name=FONT, size=10, bold=True, color=WHITE)
    header.fill = fill(TEAL)
    header.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    header.border = BORDER
    set_width(ws, "C", 30)


def write_examples(ws, indicators: list[dict]):
    by_row = {i["source_row"]: i for i in indicators}
    examples = []
    config = {
        5: dict(period="TAHUNAN", wilayah="KAB-51.07", nilai=73.5, num=None, den=None),
        6: dict(period="05", wilayah="PKM-TALIWANG", nilai=2, num=None, den=None),
        8: dict(period="05", wilayah="PKM-TALIWANG", nilai=13.75, num=55, den=400),
        10: dict(period="05", wilayah="PKM-TALIWANG", nilai=15, num=60, den=400),
        16: dict(period="05", wilayah="KAB-51.07", nilai=85, num=None, den=None),
        17: dict(period="05", wilayah="PKM-TALIWANG", nilai=45, num=45, den=100),
        44: dict(period="05", wilayah="KAB-51.07", nilai=2, num=4, den=2),
        53: dict(period="05", wilayah="KAB-51.07", nilai=12, num=None, den=None),
        55: dict(period="05", wilayah="KAB-51.07", nilai=5, num=None, den=None),
        60: dict(period="05", wilayah="KAB-51.07", nilai=3, num=None, den=None),
    }
    for source_row in EXAMPLE_ROWS:
        indicator = by_row[source_row]
        cfg = config[source_row]
        examples.append(
            (
                label_for(indicator),
                indicator["kategori"],
                2026,
                cfg["period"],
                cfg["wilayah"],
                cfg["num"],
                cfg["den"],
                cfg["nilai"],
            )
        )

    for r in range(2, 502):
        for c in range(1, LAST_COL + 1):
            ws.cell(row=r, column=c).value = None

    for r, (label, kategori, tahun, periode, wilayah, num, den, nilai) in enumerate(examples, 2):
        values = {
            "INDIKATOR": label,
            "KATEGORI": kategori,
            "KODE_INDIKATOR": f'=IFERROR(SUBSTITUTE(LEFT(B{r},FIND("]",B{r})-1),"[",""),"")',
            "TAHUN": tahun,
            "PERIODE": periode,
            "KODE_WILAYAH": wilayah,
            "NUMERATOR": num,
            "DENOMINATOR": den,
            "NILAI": nilai,
        }
        for name, value in values.items():
            c = COL[name]
            cell = ws.cell(row=r, column=c, value=value)
            cell.font = Font(name=FONT, size=9)
            cell.border = BORDER
            cell.alignment = Alignment(
                horizontal="right" if name in ("NUMERATOR", "DENOMINATOR", "NILAI", "TARGET_TAHUNAN") else "left",
                vertical="top",
                wrap_text=True,
            )
            if name in ("NUMERATOR", "DENOMINATOR", "NILAI"):
                cell.number_format = "#,##0.00"
            elif name == "TAHUN":
                cell.number_format = "0"
        ws.row_dimensions[r].height = 32


def write_data_formulas(ws):
    for r in range(2, 502):
        ws.cell(row=r, column=COL["NO"], value=f"=ROW()-1")
        ws.cell(row=r, column=COL["KODE_INDIKATOR"], value=f'=IFERROR(SUBSTITUTE(LEFT(B{r},FIND("]",B{r})-1),"[",""),"")')
        ws.cell(row=r, column=COL["PUSKESMAS"], value=f'=IFERROR(VLOOKUP($G{r},_REF_WILAYAH!$A:$H,5,FALSE),"")')
        ws.cell(row=r, column=COL["KECAMATAN"], value=f'=IFERROR(VLOOKUP($G{r},_REF_WILAYAH!$A:$H,6,FALSE),"")')
        ws.cell(row=r, column=COL["DESA"], value=f'=IFERROR(VLOOKUP($G{r},_REF_WILAYAH!$A:$H,7,FALSE),"")')
        ws.cell(row=r, column=COL["SATUAN"], value=f'=IFERROR(VLOOKUP($D{r},_REF_IKU!$A:$R,4,FALSE),"")')
        ws.cell(row=r, column=COL["TIPE_NILAI"], value=f'=IFERROR(VLOOKUP($O{r},_REF_SATUAN!$A:$C,3,FALSE),"")')
        ws.cell(row=r, column=COL["TARGET_TAHUNAN"], value=f'=IFERROR(VLOOKUP($D{r},_REF_IKU!$A:$R,10,FALSE),"")')


def setup_data_sheet(ws, final: bool):
    for idx, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=idx, value=header)
        cell._style = copy(ws.cell(row=1, column=idx)._style)
        style_header(cell)
    widths = {
        "A": 5,
        "B": 58,
        "C": 32,
        "D": 16,
        "E": 8,
        "F": 10,
        "G": 18,
        "H": 24,
        "I": 16,
        "J": 16,
        "K": 14,
        "L": 12,
        "M": 12,
        "N": 14,
        "O": 18,
        "P": 16,
    }
    for letter, width in widths.items():
        set_width(ws, letter, width)
    ws.row_dimensions[1].height = 34

    for r in range(2, 502):
        for c in range(1, LAST_COL + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = Font(name=FONT, size=9)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if c in (COL["NUMERATOR"], COL["DENOMINATOR"], COL["NILAI"], COL["TARGET_TAHUNAN"]):
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right", vertical="top", wrap_text=True)
            elif c == COL["TAHUN"]:
                cell.number_format = "0"
        if r <= 11:
            ws.row_dimensions[r].height = 32

    ws.data_validations.dataValidation = []
    dv = DataValidation(
        type="list",
        formula1="IKU_LIST",
        allow_blank=True,
        showInputMessage=True,
        showErrorMessage=True,
        errorTitle="Indikator tidak valid",
        error="Pilih indikator dari daftar sheet 2.",
        promptTitle="Indikator (WAJIB)",
        prompt="Pilih indikator dari _REF_IKU (sheet 2).",
    )
    ws.add_data_validation(dv)
    dv.add(f"B2:B501")

    dv = DataValidation(
        type="list",
        formula1="KATEGORI_LIST",
        allow_blank=True,
        showInputMessage=True,
        showDropDown=False,
        showErrorMessage=False,
        promptTitle="Kategori (WAJIB)",
        prompt="Wajib minimal satu. Pilih satu atau beberapa kode; pisahkan dengan ; contoh: IKU; IKK; SPM.",
    )
    ws.add_data_validation(dv)
    dv.add(f"C2:C501")

    dv = DataValidation(
        type="list",
        formula1="PERIODE_LIST",
        allow_blank=True,
        showInputMessage=True,
        showErrorMessage=True,
        errorTitle="Periode tidak valid",
        error="Pilih periode dari _REF_PERIODE.",
    )
    ws.add_data_validation(dv)
    dv.add(f"F2:F501")

    dv = DataValidation(
        type="list",
        formula1="WILAYAH_LIST",
        allow_blank=True,
        showInputMessage=True,
        showErrorMessage=True,
        errorTitle="Wilayah tidak valid",
        error="Pilih kode wilayah dari _REF_WILAYAH.",
    )
    ws.add_data_validation(dv)
    dv.add(f"G2:G501")

    dv = DataValidation(
        type="list",
        formula1="SATUAN_LIST",
        allow_blank=True,
        showInputMessage=True,
        showDropDown=False,
        showErrorMessage=True,
        errorTitle="Satuan tidak valid",
        error="Pilih satuan dari _REF_SATUAN. Varian Persentase/(%) dinormalisasi ke %.",
        promptTitle="Satuan (WAJIB)",
        prompt="Otomatis dari INDIKATOR; ubah hanya bila perlu. TIPE_NILAI mengikuti SATUAN.",
    )
    ws.add_data_validation(dv)
    dv.add(f"O2:O501")

    dv = DataValidation(
        type="whole",
        operator="between",
        formula1="2000",
        formula2="2100",
        allow_blank=True,
        showInputMessage=True,
        showErrorMessage=True,
        errorTitle="Tahun tidak valid",
        error="Isi tahun 2000–2100.",
        promptTitle="Tahun",
        prompt="Contoh: 2026.",
    )
    ws.add_data_validation(dv)
    dv.add(f"E2:E501")

    dv = DataValidation(
        type="decimal",
        operator="greaterThanOrEqual",
        formula1="0",
        allow_blank=True,
        showInputMessage=True,
        showErrorMessage=True,
        errorTitle="Angka tidak valid",
        error="Isi angka >= 0.",
        promptTitle="Nilai",
        prompt="Numerator, denominator, dan nilai tidak boleh negatif.",
    )
    ws.add_data_validation(dv)
    dv.add(f"L2:N501")

    ws.conditional_formatting = ConditionalFormattingList()

    # Conditional value columns: RASIO needs numerator/denominator; JUMLAH
    # and NILAI need NILAI. The unused pair must stay empty.
    ws.conditional_formatting.add(
        "L2:L501",
        FormulaRule(formula=['AND($K2="RASIO",$L2="")'], fill=fill(DANGER)),
    )
    ws.conditional_formatting.add(
        "M2:M501",
        FormulaRule(formula=['AND($K2="RASIO",$M2="")'], fill=fill(DANGER)),
    )
    ws.conditional_formatting.add(
        "N2:N501",
        FormulaRule(formula=['AND(OR($K2="JUMLAH",$K2="NILAI"),$N2="")'], fill=fill(DANGER)),
    )
    ws.conditional_formatting.add(
        "M2:M501",
        FormulaRule(formula=['AND($K2="RASIO",$M2<>"",$M2<=0)'], fill=fill(DANGER)),
    )
    ws.conditional_formatting.add(
        "L2:L501",
        FormulaRule(formula=['AND(OR($K2="JUMLAH",$K2="NILAI"),$L2<>"")'], fill=fill(DANGER)),
    )
    ws.conditional_formatting.add(
        "M2:M501",
        FormulaRule(formula=['AND(OR($K2="JUMLAH",$K2="NILAI"),$M2<>"")'], fill=fill(DANGER)),
    )

    # All other columns are required. Highlight only the missing cell(s) in
    # a row that already contains input data, so prepared blank rows stay clean.
    for col in ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "O", "P"):
        ws.conditional_formatting.add(
            f"{col}2:{col}501",
            FormulaRule(
                formula=[f'AND(COUNTA($B2,$C2,$E2:$G2,$L2:$N2)>0,${col}2="")'],
                fill=fill(DANGER),
            ),
        )

    comments = {
        "A": "Otomatis: nomor baris.",
        "B": "WAJIB. Pilih indikator dari daftar sheet 2. KODE_INDIKATOR mengikuti kode di nama indikator.",
        "C": "WAJIB minimal satu kode. Boleh lebih dari satu, pisahkan dengan ; contoh: IKU; IKK; SPM. Lihat _REF_KATEGORI.",
        "D": "WAJIB. Kode indikator otomatis dari INDIKATOR; jangan dikosongkan/diketik manual.",
        "E": "WAJIB. Tahun data, 4 digit, mis. 2026.",
        "F": "WAJIB. Kode periode: 01–12, TW1–TW4, S1–S2, atau TAHUNAN.",
        "G": "WAJIB. Kode wilayah/faskes dari _REF_WILAYAH.",
        "H": "WAJIB. Mengikuti KODE_WILAYAH.",
        "I": "WAJIB. Mengikuti KODE_WILAYAH.",
        "J": "WAJIB. Mengikuti KODE_WILAYAH.",
        "K": "WAJIB. Otomatis dari SATUAN (RASIO/JUMLAH/NILAI); jangan diubah.",
        "L": "Jika TIPE_NILAI=RASIO: pembilang wajib. Jika JUMLAH/NILAI: kosongkan.",
        "M": "Jika TIPE_NILAI=RASIO: penyebut wajib > 0. Jika JUMLAH/NILAI: kosongkan.",
        "N": "Jika TIPE_NILAI=JUMLAH/NILAI: nilai wajib. Jika RASIO: opsional/pratinjau.",
        "O": "WAJIB. Otomatis dari INDIKATOR; TIPE_NILAI mengikuti SATUAN. Ubah hanya bila perlu.",
        "P": "WAJIB. Target tahunan dari master; jika kosong, isi manual.",
    }
    for col, text in comments.items():
        ws[f"{col}1"].comment = Comment(text, "MATA SIDIK")

    ws.auto_filter.ref = f"A1:P1"
    ws.freeze_panes = "A2"

    for row in ws.iter_rows(min_row=1, max_row=501, min_col=1, max_col=LAST_COL):
        for cell in row:
            cell.protection = Protection(locked=False)
    for r in range(1, 502):
        for c in (
            1,
            COL["KODE_INDIKATOR"],
            COL["PUSKESMAS"],
            COL["KECAMATAN"],
            COL["DESA"],
            COL["TIPE_NILAI"],
        ):
            ws.cell(row=r, column=c).protection = Protection(locked=True)

    if final:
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


def rewrite_guide(ws, final: bool):
    for merged in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merged))
    ws.delete_rows(1, ws.max_row)
    ws.merge_cells("A1:B1")
    title = ws["A1"]
    title.value = "TEMPLATE BNBA FINAL — 3 POLA NILAI + KATEGORI" if final else "TEMPLATE BNBA — 3 POLA NILAI + KATEGORI"
    title.font = Font(name=FONT, size=16, bold=True, color=WHITE)
    title.fill = fill(TEAL)
    title.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 34
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 116

    r = 3
    guide_kv(ws, r, "Versi template", "2026-11-22-final-wajib" if final else "2026-11-22-contoh-wajib"); r += 1
    guide_kv(ws, r, "Basis indikator", "Proses Bisnis Mata Sidik.xlsx — sheet Daftar Indikator Kinerja baris 5–61"); r += 1
    guide_kv(ws, r, "Basis kolom", "template-upload-contoh.xlsx + KATEGORI; TIPE_NILAI otomatis dari SATUAN"); r += 1
    r += 1

    guide_section(ws, r, "A. Kolom wajib"); r += 1
    for label, text in [
        ("Semua kolom", "Wajib: NO, INDIKATOR, KATEGORI, KODE_INDIKATOR, TAHUN, PERIODE, KODE_WILAYAH, PUSKESMAS, KECAMATAN, DESA, TIPE_NILAI, SATUAN, TARGET_TAHUNAN."),
        ("NUMERATOR/DENOMINATOR", "Wajib jika TIPE_NILAI=RASIO; kosongkan jika JUMLAH/NILAI."),
        ("NILAI", "Wajib jika TIPE_NILAI=JUMLAH/NILAI; opsional untuk RASIO."),
        ("TIPE_NILAI", "Otomatis dari SATUAN; berubah saat SATUAN berubah."),
        ("SATUAN", "Otomatis dari INDIKATOR; jika diubah, TIPE_NILAI mengikuti."),
        ("Penanda", "Baris berisi data dengan kolom wajib kosong ditandai merah."),
    ]:
        guide_kv(ws, r, label, text, 34); r += 1
    r += 1

    guide_section(ws, r, "1. Tiga pola nilai (TIPE_NILAI otomatis)"); r += 1
    for label, text in [
        ("RASIO", "Isi NUMERATOR dan DENOMINATOR. DENOMINATOR wajib > 0. NILAI opsional/pratinjau."),
        ("JUMLAH", "Isi NILAI dengan jumlah. NUMERATOR/DENOMINATOR harus kosong."),
        ("NILAI", "Isi NILAI dengan scalar (mis. UHH, Poin, indeks). NUMERATOR/DENOMINATOR kosong."),
    ]:
        guide_kv(ws, r, label, text, 36); r += 1
    r += 1

    guide_section(ws, r, "2. Satuan sheet 2 + legacy"); r += 1
    for label, text in [
        ("(tahun)", "NILAI / SCALAR. Alias: Tahun. Contoh: UHH."),
        ("Kasus", "JUMLAH / COUNT. Contoh: kematian ibu/balita."),
        ("%", "RASIO. Isi NUMERATOR dan DENOMINATOR. Alias: Persentase, (%)."),
        ("Poin", "NILAI / SCALAR. Contoh: AKIP/indeks."),
        ("Rasio", "RASIO non-persen. Isi NUMERATOR dan DENOMINATOR; hasil num/den."),
        ("Dokumen / Laporan / Berita Acara", "JUMLAH / COUNT. Isi NILAI."),
        ("orang", "LEGACY: tidak ada di sheet 2; otomatis JUMLAH. Untuk rasio gunakan satuan %/Rasio."),
    ]:
        guide_kv(ws, r, label, text, 32); r += 1
    r += 1

    guide_section(ws, r, "3. Kategori dashboard (kolom KATEGORI)"); r += 1
    for code, _name, full, _jenis, _urutan, _catatan in CATEGORIES:
        guide_kv(ws, r, code, f"{full}.", 30); r += 1
    guide_kv(ws, r, "Multi-select", "Isi satu atau lebih kode; pisahkan dengan ; contoh: IKU; IKK; RIBK.", 30); r += 1
    guide_kv(ws, r, "Kosong", "Berarti sheet 2 tidak memberi label kategori; jangan menebak.", 28); r += 1
    guide_kv(ws, r, "PJ Bidang/Timker", "Label Bidang/Timker di sheet 2 masuk kolom PJ, bukan KATEGORI. Pilih BIDANG_TIMKER hanya bila indikator memang mengukur bidang/timker.", 34); r += 1
    r += 1

    guide_section(ws, r, "4. Cara isi sheet DATA"); r += 1
    for label, text in [
        ("Langkah 1", "Pilih INDIKATOR dari dropdown (57 baris sheet 2). KODE_INDIKATOR, SATUAN, dan TIPE_NILAI otomatis mengikuti."),
        ("Langkah 2", "Pilih KATEGORI. Boleh lebih dari satu, pisahkan dengan ;."),
        ("Langkah 3", "Isi TAHUN dan PERIODE sesuai data."),
        ("Langkah 4", "Pilih KODE_WILAYAH. PUSKESMAS/KECAMATAN/DESA mengikuti referensi."),
        ("Langkah 5", "Isi NUMERATOR/DENOMINATOR jika RASIO, atau NILAI jika JUMLAH/NILAI."),
        ("Langkah 6", "Isi TARGET_TAHUNAN jika kosong. Jangan mengubah header."),
    ]:
        guide_kv(ws, r, label, text, 34); r += 1
    r += 1

    guide_section(ws, r, "5. Periode"); r += 1
    for label, text in [
        ("Bulanan", "PERIODE 01–12. Contoh: TAHUN 2026 + PERIODE 05 = Mei 2026."),
        ("Triwulan", "PERIODE TW1–TW4. Target periode memakai bobot 1/4."),
        ("Semester", "PERIODE S1–S2. Target periode memakai bobot 1/2."),
        ("Tahunan", "PERIODE TAHUNAN; bobot target 1; input 1× per tahun."),
    ]:
        guide_kv(ws, r, label, text, 30); r += 1
    r += 1

    guide_section(ws, r, "6. Kolom otomatis/preview"); r += 1
    for label, text in [
        ("NO", "Otomatis: nomor baris."),
        ("KODE_INDIKATOR", "Mengikuti INDIKATOR; jangan diketik manual."),
        ("PUSKESMAS/KECAMATAN/DESA", "Mengikuti KODE_WILAYAH; jangan diketik manual."),
        ("SATUAN", "Mengikuti INDIKATOR; TIPE_NILAI mengikuti SATUAN."),
        ("TIPE_NILAI", "Otomatis dari SATUAN: RASIO, JUMLAH, atau NILAI."),
        ("TARGET_TAHUNAN", "Dari _REF_IKU; jika kosong, isi manual."),
    ]:
        guide_kv(ws, r, label, text, 30); r += 1
    r += 1

    guide_section(ws, r, "7. Aturan wajib"); r += 1
    for label, text in [
        ("Kolom wajib", "Semua kolom wajib; NUMERATOR/DENOMINATOR/NILAI mengikuti TIPE_NILAI."),
        ("Satu baris", "Satu baris = satu indikator + satu wilayah + satu periode + satu pola nilai."),
        ("Blank ≠ 0", "Sel kosong berarti belum ada data; angka 0 berarti nol yang dilaporkan."),
        ("Tanpa total", "Jangan menambahkan baris total/subtotal atau merged cell di DATA."),
        ("Tanpa PII", "Jangan masukkan nama, NIK, atau identitas individu."),
    ]:
        guide_kv(ws, r, label, text, 32); r += 1
    r += 1

    guide_section(ws, r, "8. Catatan"); r += 1
    for label, text in [
        ("Indikator", "_REF_IKU memuat 57 baris sheet 2 (kode SRC-005–SRC-061); duplikat dipertahankan."),
        ("Kategori", "Hanya baris 5–9 yang berlabel di sheet 2; 12 baris SPM memakai kategori SPM dari docs/03; sisanya kosong. Baris dengan KATEGORI kosong ditandai merah; isi sebelum dipakai, jangan menebak."),
        ("Target contoh", "Baris contoh memakai target contoh; bukan data resmi."),
        ("Contoh", "10 baris DATA adalah contoh semua satuan sheet 2; ganti dengan data nyata."),
        ("Referensi", "_REF_IKU, _REF_KATEGORI, _REF_SATUAN, _REF_PERIODE, _REF_WILAYAH, dan _META disembunyikan."),
        ("Versi", "Format final; penyesuaian parser/aplikasi dilakukan terpisah."),
    ]:
        guide_kv(ws, r, label, text, 32); r += 1


def update_meta(wb, final: bool, indicator_count: int):
    if "_META" not in wb.sheetnames:
        ws = wb.create_sheet("_META")
    else:
        ws = wb["_META"]
    ws.sheet_state = "hidden"
    ws.delete_rows(1, ws.max_row)
    rows = [
        ("KEY", "VALUE"),
        ("TEMPLATE_VERSION", "2026-11-22-final-wajib" if final else "2026-11-22-contoh-wajib"),
        ("GENERATED_AT", "2026-11-22T00:00:00Z"),
        ("LABEL", "SPM"),
        ("INDIKATOR_COUNT", indicator_count),
        ("INDIKATOR_UNIK", len({i["name"] for i in load_business_indicators()})),
        ("TAHUN", 2026),
        ("CATATAN", "Template 16 kolom DATA; indikator sheet 2; kategori multi-select; TIPE_NILAI otomatis dari SATUAN; SUMBER_DATA/CATATAN dihapus."),
        ("DATA_COLUMNS", 16),
        ("POLA_NILAI", "RASIO, JUMLAH, NILAI"),
        ("TIPE_NILAI_AUTO", "SATUAN"),
        ("KOLOM_WAJIB", "Semua kecuali NUMERATOR, DENOMINATOR, NILAI (kondisional)"),
        ("SATUAN_COUNT", 8),
        ("SATUAN_LEGACY", "orang"),
        ("KATEGORI_COUNT", len(CATEGORIES)),
        ("KATEGORI_MULTI", ";"),
        ("SUMBER_INDIKATOR", "Proses Bisnis Mata Sidik.xlsx / Daftar Indikator Kinerja baris 5-61"),
    ]
    for r, (key, value) in enumerate(rows, 1):
        a = ws.cell(row=r, column=1, value=key)
        b = ws.cell(row=r, column=2, value=value)
        a.font = Font(name=FONT, size=10, bold=True)
        a.border = BORDER
        b.font = Font(name=FONT, size=10)
        b.border = BORDER
        b.alignment = Alignment(vertical="top", wrap_text=True)
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 78


def add_example_sheet(wb):
    if "CONTOH" in wb.sheetnames:
        wb.remove(wb["CONTOH"])
    ws = wb.create_sheet("CONTOH", 2)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = TEAL
    headers = ["TIPE_NILAI", "KATEGORI", "NUMERATOR", "DENOMINATOR", "NILAI", "KETERANGAN"]
    widths = [14, 30, 14, 14, 12, 70]
    for idx, width in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
    for idx, header in enumerate(headers, 1):
        style_header(ws.cell(row=1, column=idx, value=header))
    rows = [
        ("RASIO", "IKU; IKK", 55, 400, None, "Persentase/cakupan; DENOMINATOR wajib > 0. KATEGORI boleh lebih dari satu."),
        ("JUMLAH", "SPM", None, None, 7, "Count kasus/dokumen/laporan; isi NILAI; DENOMINATOR kosong."),
        ("NILAI", "IKU; RIBK", None, None, 73.5, "Scalar/UHH/Poin; NUMERATOR dan DENOMINATOR kosong."),
    ]
    for r, vals in enumerate(rows, 2):
        for c, val in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=val)
            style_body(cell, align="center" if c in (1, 2, 3, 4, 5) else "left", color=YELLOW)
        ws.row_dimensions[r].height = 30
    ws.merge_cells("A6:F6")
    note = ws["A6"]
    note.value = "CONTOH POLA DAN KATEGORI. Jangan mengunggah sheet ini; isi data nyata di sheet DATA."
    note.font = Font(name=FONT, size=10, bold=True)
    note.fill = fill(YELLOW)
    note.border = BORDER
    note.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[6].height = 32
    ws.freeze_panes = "A2"


def add_satuan_ref(wb):
    if "_REF_SATUAN" in wb.sheetnames:
        wb.remove(wb["_REF_SATUAN"])
    ws = wb.create_sheet("_REF_SATUAN", 3)
    ws.sheet_state = "hidden"
    ws.sheet_view.showGridLines = False
    headers = ["SATUAN", "ALIAS", "TIPE_NILAI", "PADANAN", "FIELD_WAJIB", "AGREGASI", "STATUS", "CONTOH"]
    widths = [22, 24, 14, 12, 34, 20, 12, 48]
    for idx, width in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
    for idx, header in enumerate(headers, 1):
        style_header(ws.cell(row=1, column=idx, value=header))
    rows = [
        ("(tahun)", "Tahun", "NILAI", "SCALAR", "NILAI", "LAST_VALUE", "SHEET2", "UHH; input 1x/tahun"),
        ("Kasus", "", "JUMLAH", "COUNT", "NILAI", "SUM", "SHEET2", "Kematian ibu/balita"),
        ("%", "Persentase; (%)", "RASIO", "RATIO", "NUMERATOR + DENOMINATOR", "RATIO_OF_SUMS", "SHEET2", "Prevalensi/cakupan"),
        ("Poin", "", "NILAI", "SCALAR", "NILAI", "LAST_VALUE", "SHEET2", "AKIP/indeks"),
        ("Rasio", "", "RASIO", "RATIO", "NUMERATOR + DENOMINATOR", "RATIO_OF_SUMS", "SHEET2", "Rasio non-persen"),
        ("Dokumen", "", "JUMLAH", "COUNT", "NILAI", "SUM", "SHEET2", "Jumlah dokumen"),
        ("Laporan", "", "JUMLAH", "COUNT", "NILAI", "SUM", "SHEET2", "Jumlah laporan"),
        ("Berita Acara", "", "JUMLAH", "COUNT", "NILAI", "SUM", "SHEET2", "Jumlah berita acara"),
        ("orang", "Orang", "JUMLAH", "COUNT", "NILAI", "SUM", "LEGACY", "Tidak ada di sheet 2; untuk rasio gunakan satuan %/Rasio"),
    ]
    for r, vals in enumerate(rows, 2):
        for c, val in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=val)
            style_body(cell, align="center" if c in (3, 4, 7) else "left", color=YELLOW)
        ws.row_dimensions[r].height = 30
    ws.freeze_panes = "A2"
    set_defined_name(wb, "SATUAN_LIST", f"_REF_SATUAN!$A$2:$A${len(rows) + 1}")


def protect_ref(ws):
    for row in ws.iter_rows():
        for cell in row:
            cell.protection = Protection(locked=True)
    ws.protection.sheet = True
    ws.protection.autoFilter = False


def build_source():
    if not BIZ.exists():
        raise SystemExit(f"Business workbook not found: {BIZ}")
    indicators = load_business_indicators()
    wb = load_workbook(SRC)
    data = wb["DATA"]
    ensure_kategori_column(data)
    build_ref_iku(wb, indicators)
    build_ref_kategori(wb)
    add_satuan_ref(wb)
    write_examples(data, indicators)
    setup_data_sheet(data, final=False)
    write_data_formulas(data)
    rewrite_guide(wb["PETUNJUK"], final=False)
    update_meta(wb, final=False, indicator_count=len(indicators))
    for name in ("_REF_IKU", "_REF_KATEGORI", "_REF_SATUAN", "_REF_PERIODE", "_REF_WILAYAH", "_META"):
        if name in wb.sheetnames:
            wb[name].sheet_state = "hidden"
    wb.active = 0
    wb.save(SRC)
    print("wrote", SRC)


def build_final():
    indicators = load_business_indicators()
    wb = load_workbook(SRC)
    data = wb["DATA"]
    setup_data_sheet(data, final=True)
    add_example_sheet(wb)
    add_satuan_ref(wb)
    rewrite_guide(wb["PETUNJUK"], final=True)
    update_meta(wb, final=True, indicator_count=len(indicators))
    for name in ("_REF_IKU", "_REF_KATEGORI", "_REF_SATUAN", "_REF_PERIODE", "_REF_WILAYAH", "_META"):
        if name in wb.sheetnames:
            protect_ref(wb[name])
            wb[name].sheet_state = "hidden"
    wb.active = 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    STATIC.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    shutil.copy2(OUT, STATIC)
    print("wrote", OUT)
    print("copied", STATIC)


def main():
    build_source()
    build_final()


if __name__ == "__main__":
    import sys

    if "--source-only" in sys.argv:
        build_source()
    else:
        main()
