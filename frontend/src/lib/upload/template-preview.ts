import ExcelJS from 'exceljs';
import type { Indicator, Label, Periode, Wilayah } from '$lib/types';

export const MONTH_NAMES = [
  'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
  'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
];

const REQUIRED_HEADERS = [
  'INDIKATOR', 'KATEGORI', 'KODE_INDIKATOR', 'TAHUN', 'PERIODE', 'KODE_WILAYAH',
  'PUSKESMAS', 'KECAMATAN', 'DESA', 'TIPE_NILAI', 'NUMERATOR', 'DENOMINATOR',
  'NILAI', 'SATUAN', 'TARGET_TAHUNAN'
];

export type PreviewClassification =
  | 'MATCHED'
  | 'INVALID_PERIOD'
  | 'INVALID_YEAR'
  | 'SCOPE_DENIED'
  | 'UNKNOWN_INDICATOR'
  | 'IKU_ROLLUP_ONLY'
  | 'INVALID_VALUE'
  | 'DUPLICATE';

export interface PreviewRow {
  dataNo: number;
  sourceRow: number;
  indicatorText: string;
  indicatorCode: string;
  indicatorNama?: string;
  kategori?: string;
  tahun: number;
  periodeKode: string;
  periodeLabel: string;
  month: number;
  scopeCode: string;
  scopeType: string;
  scopeNama: string;
  kecamatan?: string;
  desa?: string;
  tipeNilai?: string;
  satuan?: string;
  numerator?: number;
  denominator?: number;
  nilai?: number;
  targetTahunan?: number;
  classification: PreviewClassification;
  message?: string;
  labelId?: string;
  labelKode?: string;
  labelNama?: string;
}

export interface PreviewGroup {
  key: string;
  labelId: string;
  labelKode: string;
  labelNama: string;
  year: number;
  tipeNilai: string;
  satuan: string;
  rowCount: number;
  numerator: number;
  denominator: number;
  value?: number;
  status: 'COMPLETE' | 'NO_DATA';
}

export interface TemplatePreview {
  fileName: string;
  fileHash: string;
  year: number;
  templateVersion: string;
  rows: PreviewRow[];
  groups: PreviewGroup[];
  errors: number;
  valid: boolean;
  warnings: string[];
}

export interface PreviewMaster {
  indicators: Indicator[];
  labels: Label[];
  wilayah: Wilayah[];
  periods: Periode[];
}

function cellText(value: ExcelJS.CellValue): string {
  if (value === null || value === undefined) return '';
  if (typeof value === 'string') return value.trim();
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  if (value instanceof Date) {
    return `${String(value.getDate()).padStart(2, '0')}/${String(value.getMonth() + 1).padStart(2, '0')}/${value.getFullYear()}`;
  }
  if (typeof value === 'object') {
    if ('error' in value) return '';
    if ('result' in value) {
      return value.result === null || value.result === undefined
        ? ''
        : cellText(value.result as ExcelJS.CellValue);
    }
    if ('richText' in value && Array.isArray(value.richText)) {
      return value.richText.map((part) => part.text).join('').trim();
    }
    if ('text' in value && typeof value.text === 'string') return value.text.trim();
    return '';
  }
  return String(value).trim();
}

function parseDecimal(value: ExcelJS.CellValue): number | null {
  if (typeof value === 'number') return Number.isFinite(value) ? value : null;
  let raw = cellText(value);
  if (!raw) return null;
  raw = raw.replace(/%/g, '').replace(/\s/g, '');
  if (raw.includes(',') && raw.includes('.')) raw = raw.replace(/,/g, '');
  else if (raw.includes(',')) raw = raw.replace(',', '.');
  const parsed = Number(raw);
  return Number.isFinite(parsed) ? parsed : null;
}

function normalizeHeader(value: ExcelJS.CellValue): string {
  return cellText(value).toUpperCase().replace(/\s+/g, '_');
}

function bracketCode(text: string): string {
  const match = text.match(/\[([^\]]+)\]/);
  return match ? match[1].trim() : '';
}

function periodFromCell(periodeRaw: string, tahunRaw: string): { kode: string; year: number; month: number } | null {
  const monthly = periodeRaw.match(/^(0[1-9]|1[0-2])\/(\d{4})$/);
  if (monthly) {
    return { kode: `${monthly[2]}-${monthly[1]}`, year: Number(monthly[2]), month: Number(monthly[1]) };
  }
  const legacy = periodeRaw.match(/^(0[1-9]|1[0-2])$/);
  if (legacy) {
    const year = Number(tahunRaw);
    if (Number.isInteger(year) && year >= 2000 && year <= 2100) {
      return { kode: `${year}-${legacy[1]}`, year, month: Number(legacy[1]) };
    }
  }
  return null;
}

function hashHex(buffer: ArrayBuffer): Promise<string> {
  return crypto.subtle.digest('SHA-256', buffer).then((digest) =>
    Array.from(new Uint8Array(digest)).map((byte) => byte.toString(16).padStart(2, '0')).join('')
  );
}

export async function readTemplatePreview(file: File, master: PreviewMaster): Promise<TemplatePreview> {
  const buffer = await file.arrayBuffer();
  const fileHash = await hashHex(buffer);
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.load(buffer);
  const sheet = workbook.getWorksheet('DATA');
  if (!sheet) throw new Error('Sheet DATA tidak ditemukan. Gunakan template upload final.');

  const headers: Record<string, number> = {};
  const headerRow = sheet.getRow(1);
  for (let col = 1; col <= Math.max(headerRow.cellCount, 16); col++) {
    const key = normalizeHeader(headerRow.getCell(col).value);
    if (!key) continue;
    if (headers[key] !== undefined) throw new Error(`Header duplikat: ${key}`);
    headers[key] = col;
  }
  const missing = REQUIRED_HEADERS.filter((key) => headers[key] === undefined);
  if (missing.length > 0) throw new Error(`Header wajib tidak ditemukan: ${missing.join(', ')}`);

  const indicatorByCode = new Map<string, Indicator>();
  for (const indicator of master.indicators) {
    indicatorByCode.set(indicator.kode.toUpperCase(), indicator);
    for (const alias of indicator.aliases ?? []) indicatorByCode.set(alias.toUpperCase(), indicator);
  }
  const labelById = new Map(master.labels.map((label) => [label.id, label]));
  const wilayahByCode = new Map(master.wilayah.map((wilayah) => [wilayah.kode.toUpperCase(), wilayah]));
  const periodByKode = new Map(master.periods.map((period) => [period.kode, period]));

  const records: Array<{
    sourceRow: number;
    indicatorText: string;
    indicatorCode: string;
    kategori: string;
    tahunRaw: string;
    periodRaw: string;
    scopeRaw: string;
    puskesmas: string;
    kecamatan: string;
    desa: string;
    numeratorRaw: ExcelJS.CellValue;
    denominatorRaw: ExcelJS.CellValue;
    nilaiRaw: ExcelJS.CellValue;
    targetRaw: ExcelJS.CellValue;
  }> = [];

  for (let rowNo = 2; rowNo <= sheet.rowCount; rowNo++) {
    const row = sheet.getRow(rowNo);
    const cell = (key: string) => row.getCell(headers[key]).value;
    const hasData = ['INDIKATOR', 'KODE_INDIKATOR', 'PERIODE', 'KODE_WILAYAH', 'NUMERATOR', 'DENOMINATOR', 'NILAI']
      .some((key) => cellText(cell(key)) !== '');
    if (!hasData) continue;
    records.push({
      sourceRow: rowNo,
      indicatorText: cellText(cell('INDIKATOR')),
      indicatorCode: cellText(cell('KODE_INDIKATOR')),
      kategori: cellText(cell('KATEGORI')),
      tahunRaw: cellText(cell('TAHUN')),
      periodRaw: cellText(cell('PERIODE')),
      scopeRaw: cellText(cell('KODE_WILAYAH')),
      puskesmas: cellText(cell('PUSKESMAS')),
      kecamatan: cellText(cell('KECAMATAN')),
      desa: cellText(cell('DESA')),
      numeratorRaw: cell('NUMERATOR'),
      denominatorRaw: cell('DENOMINATOR'),
      nilaiRaw: cell('NILAI'),
      targetRaw: cell('TARGET_TAHUNAN')
    });
  }
  if (records.length === 0) throw new Error('Sheet DATA tidak memiliki baris data.');

  const templateVersionSheet = workbook.getWorksheet('_META');
  let templateVersion = '';
  if (templateVersionSheet) {
    templateVersionSheet.eachRow((row) => {
      if (cellText(row.getCell(1).value).toUpperCase() === 'TEMPLATE_VERSION') {
        templateVersion = cellText(row.getCell(2).value);
      }
    });
  }

  const firstYear = Number(records[0].tahunRaw);
  const year = Number.isInteger(firstYear) && firstYear >= 2000 && firstYear <= 2100 ? firstYear : 0;
  const warnings: string[] = [];
  if (!year) warnings.push('Kolom TAHUN pada baris pertama tidak valid (2000–2100).');
  if (!templateVersion) warnings.push('Versi template tidak ditemukan pada sheet _META.');

  const rows: PreviewRow[] = [];
  const groups = new Map<string, PreviewGroup>();
  const seen = new Set<string>();
  let dataNo = 0;

  for (const record of records) {
    dataNo += 1;
    const period = periodFromCell(record.periodRaw, record.tahunRaw);
    const scope = wilayahByCode.get(record.scopeRaw.toUpperCase());
    const explicitCode = record.indicatorCode.toUpperCase();
    const fallbackCode = bracketCode(record.indicatorText).toUpperCase();
    const indicator = indicatorByCode.get(explicitCode) ?? indicatorByCode.get(fallbackCode);
    const preview: PreviewRow = {
      dataNo,
      sourceRow: record.sourceRow,
      indicatorText: record.indicatorText,
      indicatorCode: explicitCode || fallbackCode,
      tahun: Number(record.tahunRaw),
      periodeKode: period?.kode ?? '',
      periodeLabel: period ? `${String(period.month).padStart(2, '0')}/${period.year}` : record.periodRaw,
      month: period?.month ?? 0,
      scopeCode: record.scopeRaw,
      scopeType: '',
      scopeNama: scope?.nama ?? '',
      kecamatan: record.kecamatan,
      desa: record.desa,
      targetTahunan: parseDecimal(record.targetRaw) ?? undefined,
      classification: 'MATCHED'
    };

    const fail = (classification: PreviewClassification, message: string) => {
      preview.classification = classification;
      preview.message = message;
      rows.push(preview);
    };

    if (!period) {
      fail('INVALID_PERIOD', 'PERIODE harus bulanan MM/YYYY dan TAHUN valid.');
      continue;
    }
    if (!periodByKode.has(period.kode)) {
      fail('INVALID_PERIOD', `Periode ${period.kode} belum tersedia di master.`);
      continue;
    }
    if (!year || period.year !== year) {
      fail('INVALID_YEAR', `Baris harus berada pada tahun submission (${year || 'tidak diketahui'}).`);
      continue;
    }
    if (!indicator) {
      fail('UNKNOWN_INDICATOR', 'Kode indikator tidak dikenal. Periksa kolom KODE_INDIKATOR/INDIKATOR.');
      continue;
    }
    if (!scope || (scope.level !== 'desa' && scope.level !== 'kecamatan')) {
      fail('SCOPE_DENIED', 'KODE_WILAYAH harus desa/kecamatan yang dikenal.');
      continue;
    }
    const labelId = indicator.primary_label_id ?? indicator.label_ids?.[0];
    const label = labelId ? labelById.get(labelId) : undefined;
    if (!label) {
      fail('IKU_ROLLUP_ONLY', 'Indikator belum memiliki label/IKU.');
      continue;
    }
    if (!label.allow_direct_input || label.is_rollup_only) {
      fail('IKU_ROLLUP_ONLY', 'IKU induk/rollup tidak boleh menerima input langsung.');
      continue;
    }

    preview.scopeType = scope.level === 'desa' ? 'DESA' : 'KECAMATAN';
    preview.scopeNama = scope.nama;
    preview.indicatorNama = indicator.nama;
    preview.kategori = record.kategori;
    preview.tipeNilai = (indicator.tipe_nilai ?? 'RATIO').toUpperCase();
    preview.satuan = indicator.satuan;
    preview.labelId = label.id;
    preview.labelKode = label.kode;
    preview.labelNama = label.nama;

    const numerator = parseDecimal(record.numeratorRaw);
    const denominator = parseDecimal(record.denominatorRaw);
    const nilai = parseDecimal(record.nilaiRaw);
    if (preview.tipeNilai === 'RATIO') {
      if (numerator === null || denominator === null || denominator <= 0 || numerator < 0) {
        fail('INVALID_VALUE', 'NUMERATOR/DENOMINATOR tidak valid untuk rasio.');
        continue;
      }
      preview.numerator = numerator;
      preview.denominator = denominator;
      const multiplier = (indicator.satuan ?? '').toLowerCase().startsWith('rasio') ? 1 : 100;
      preview.nilai = (numerator / denominator) * multiplier;
    } else {
      if (nilai === null || nilai < 0) {
        fail('INVALID_VALUE', 'NILAI tidak valid untuk count/scalar.');
        continue;
      }
      preview.nilai = nilai;
      preview.numerator = 0;
      preview.denominator = 0;
    }

    const key = `${label.id}|${period.kode}|${scope.kode}`;
    if (seen.has(key)) {
      fail('DUPLICATE', 'Baris duplikat untuk IKU, bulan, dan wilayah yang sama.');
      continue;
    }
    seen.add(key);
    rows.push(preview);

    let group = groups.get(label.id);
    if (!group) {
      group = {
        key: label.id, labelId: label.id, labelKode: label.kode, labelNama: label.nama,
        year, tipeNilai: preview.tipeNilai, satuan: preview.satuan ?? '',
        rowCount: 0, numerator: 0, denominator: 0, status: 'COMPLETE'
      };
      groups.set(label.id, group);
    }
    group.rowCount += 1;
    if (preview.tipeNilai === 'RATIO') {
      group.numerator += preview.numerator ?? 0;
      group.denominator += preview.denominator ?? 0;
    } else if (preview.tipeNilai === 'COUNT') {
      group.numerator += preview.nilai ?? 0;
    } else {
      group.value = preview.nilai;
    }
  }

  for (const group of groups.values()) {
    if (group.tipeNilai === 'RATIO') {
      if (group.denominator > 0) {
        const multiplier = group.satuan.toLowerCase().startsWith('rasio') ? 1 : 100;
        group.value = (group.numerator / group.denominator) * multiplier;
      } else {
        group.status = 'NO_DATA';
      }
    } else if (group.tipeNilai === 'COUNT') {
      group.value = group.numerator;
    }
  }

  const errors = rows.filter((row) => row.classification !== 'MATCHED').length;
  return {
    fileName: file.name,
    fileHash,
    year,
    templateVersion,
    rows,
    groups: [...groups.values()].sort((a, b) => a.labelKode.localeCompare(b.labelKode)),
    errors,
    valid: errors === 0 && year > 0 && templateVersion !== '',
    warnings
  };
}
