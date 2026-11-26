"""Generate the final upload template from template-upload-contoh.xlsx.

The source file stays untouched. The generated workbook keeps the 16 DATA
columns, removes the annual example, uses monthly MM/YYYY periods, and limits
the upload reference to desa/kecamatan.
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "template-upload-contoh.xlsx"
ASSET = ROOT / "assets/templates/bnba/final/template-upload-final.xlsx"
STATIC = ROOT / "frontend/static/templates/template-upload-final.xlsx"


def main() -> None:
    wb = load_workbook(SOURCE)
    data = wb["DATA"]

    # Drop the annual UHH example; annual indicators use the form flow.
    data.delete_rows(2, 1)

    for row in range(2, data.max_row + 1):
        indicator = str(data.cell(row, 2).value or "")
        # Repair row-relative formulas after deleting the annual example.
        data.cell(row, 1).value = f"=ROW()-1"
        data.cell(row, 4).value = f'=IFERROR(SUBSTITUTE(LEFT(B{row},FIND("]",B{row})-1),"[",""),"")'
        for col in (8, 9, 10):
            data.cell(row, col).value = f'=IFERROR(VLOOKUP($G{row},_REF_WILAYAH!$A:$H,{col - 3},FALSE),"")'
        data.cell(row, 11).value = f'=IFERROR(VLOOKUP($O{row},_REF_SATUAN!$A:$C,3,FALSE),"")'
        data.cell(row, 15).value = f'=IFERROR(VLOOKUP($D{row},_REF_IKU!$A:$R,4,FALSE),"")'
        data.cell(row, 16).value = f'=IFERROR(VLOOKUP($D{row},_REF_IKU!$A:$R,10,FALSE),"")'
        if not indicator:
            continue
        # Keep the example dates inside the active year and use the final
        # period format. Rows retain their source indicator so aliases resolve.
        data.cell(row, 6).value = "05/2026"
        data.cell(row, 7).value = "5201.01.01" if row % 2 == 0 else "5201.01"

    ref = wb["_REF_WILAYAH"]
    for row in range(2, ref.max_row + 1):
        for col in range(1, 9):
            ref.cell(row, col).value = None
    rows = [
        ("5201.01", "Kecamatan Taliwang", "KECAMATAN", "5201", "-", "Taliwang", "-", "YA"),
        ("5201.01.01", "Desa Dalam", "DESA", "5201.01", "PKM Taliwang", "Taliwang", "Dalam", "YA"),
        ("5201.01.02", "Desa Beru", "DESA", "5201.01", "PKM Taliwang", "Taliwang", "Beru", "YA"),
        ("5201.02", "Kecamatan Jereweh", "KECAMATAN", "5201", "-", "Jereweh", "-", "YA"),
        ("5201.02.01", "Desa Batu Putih", "DESA", "5201.02", "PKM Jereweh", "Jereweh", "Batu Putih", "YA"),
    ]
    for index, values in enumerate(rows, start=2):
        for col, value in enumerate(values, start=1):
            ref.cell(index, col).value = value

    period = wb["_REF_PERIODE"]
    months = [
        ("monthly", f"{month:02d}/2026", ("Januari", "Februari", "Maret", "April", "Mei", "Juni",
         "Juli", "Agustus", "September", "Oktober", "November", "Desember")[month - 1], 1 / 12, month)
        for month in range(1, 13)
    ]
    for index, values in enumerate(months, start=2):
        for col, value in enumerate(values, start=1):
            period.cell(index, col).value = value
    for row in range(14, period.max_row + 1):
        for col in range(1, 6):
            period.cell(row, col).value = None

    meta = wb["_META"]
    for row in range(2, meta.max_row + 1):
        if str(meta.cell(row, 1).value) == "TEMPLATE_VERSION":
            meta.cell(row, 2).value = "2026-11-26-final"
        elif str(meta.cell(row, 1).value) == "CATATAN":
            meta.cell(row, 2).value = "Template upload final: bulanan MM/YYYY, scope desa/kecamatan, 16 kolom DATA."

    ASSET.parent.mkdir(parents=True, exist_ok=True)
    STATIC.parent.mkdir(parents=True, exist_ok=True)
    wb.save(ASSET)
    normalize_relationships(ASSET)
    shutil.copy2(ASSET, STATIC)
    print(f"generated {ASSET}")
    print(f"copied {STATIC}")


def normalize_relationships(path: Path) -> None:
    """Make OOXML relationship targets relative.

    openpyxl writes absolute targets (``/xl/comments/...``). Some readers,
    including ExcelJS used by the browser preview, expect targets relative to
    the owning part and fail when the leading slash is present.
    """
    with tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx", dir=path.parent) as tmp:
        tmp_path = Path(tmp.name)
    try:
        with zipfile.ZipFile(path, "r") as source, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as target:
            for item in source.infolist():
                name = item.filename
                data = source.read(name)
                # ExcelJS expects comments at xl/commentsN.xml, not in a
                # subdirectory. Move the part and update all references.
                if name == "xl/comments/comment1.xml":
                    name = "xl/comments1.xml"
                if name == "xl/drawings/commentsDrawing1.vml":
                    name = "xl/drawings/vmlDrawing1.vml"
                if name == "xl/worksheets/_rels/sheet2.xml.rels":
                    text = data.decode("utf-8")
                    text = re.sub(r'Target="/xl/comments/[^"]+"', 'Target="../comments1.xml"', text)
                    text = text.replace('Target="/xl/drawings/commentsDrawing1.vml"', 'Target="../drawings/vmlDrawing1.vml"')
                    data = text.encode("utf-8")
                if name == "xl/_rels/workbook.xml.rels":
                    data = data.decode("utf-8").replace('Target="/xl/', 'Target="').encode("utf-8")
                if name == "[Content_Types].xml":
                    data = data.decode("utf-8").replace(
                        'PartName="/xl/comments/comment1.xml"', 'PartName="/xl/comments1.xml"'
                    ).encode("utf-8")
                target.writestr(name, data)
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


if __name__ == "__main__":
    main()
