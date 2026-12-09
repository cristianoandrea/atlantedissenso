#!/usr/bin/env python3
"""Convert the Performing Dissent Excel catalog into a normalized CSV and image folder.

Reads all worksheets from an .xlsx workbook using only the Python standard library,
extracts embedded images into ``data/images/<category>/``, resolves Excel cell
hyperlinks, normalizes Excel serial dates, and writes a unified UTF-8 CSV file.

Usage:
    python3 -m src.data_pipeline.xlsx_to_csv
    python3 -m src.data_pipeline.xlsx_to_csv --input "PERFORMING DISSENT.xlsx" --output data/performances.csv
"""

from __future__ import annotations

import argparse
import csv
import posixpath
import re
import shutil
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.data_pipeline.date_utils import parse_date_text

NS = {
    "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

# Built-in OOXML number format IDs representing dates/timestamps.
BUILTIN_DATE_FMT_IDS = set(range(14, 23)) | {45, 46, 47}

CSV_COLUMNS = [
    "id",
    "category",
    "category_label",
    "source_num",
    "subcategory",
    "event",
    "date_start",
    "date_end",
    "date_note",
    "year",
    "location",
    "context",
    "image_path",
    "image_caption",
    "image_source_url",
    "online_sources",
    "publications",
    "archives",
]

HEADER_MAP = {
    "num": "source_num",
    "sub cat": "subcategory",
    "subcat": "subcategory",
    "subcategory": "subcategory",
    "evento": "event",
    "event": "event",
    "anno": "date",
    "data": "date",
    "date": "date",
    "luogo": "location",
    "location": "location",
    "contesto": "context",
    "context": "context",
    "immagini di riferimento": "image_ref",
    "immagine di riferimento": "image_ref",
    "immagini": "image_ref",
    "picture's caption + link": "image_caption",
    "caption": "image_caption",
    "fonti online": "online_sources",
    "online sources": "online_sources",
    "pubblicazioni": "publications",
    "publications": "publications",
    "archivi": "archives",
    "archives": "archives",
}

PLACEHOLDER_LINK_RE = re.compile(r"^(?:here|link)(?:[\s,;/|-]+(?:here|link))*$", re.IGNORECASE)
URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)


@dataclass
class SheetMeta:
    name: str
    slug: str
    xml_path: str
    rels_path: str


def slugify(text: str, max_length: int = 48) -> str:
    """Convert text into an ASCII lowercase URL/filename-safe slug."""
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    if len(slug) > max_length:
        truncated = slug[:max_length]
        if "-" in truncated and slug[max_length : max_length + 1] != "-":
            truncated = truncated.rsplit("-", 1)[0]
        slug = truncated.rstrip("-")
    return slug


def clean_text(value: Optional[str]) -> str:
    """Normalize line endings and strip surrounding whitespace."""
    if not value:
        return ""
    text = value.replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def resolve_zip_target(base_file: str, target: str) -> str:
    """Resolve an OOXML relative relationship target inside the zip archive."""
    if target.startswith("/"):
        return target.lstrip("/")
    base_dir = posixpath.dirname(base_file)
    return posixpath.normpath(posixpath.join(base_dir, target))


def parse_rels(zf: zipfile.ZipFile, rels_path: str) -> Dict[str, Tuple[str, str]]:
    """Return mapping of relationship Id -> (short_type, target)."""
    if rels_path not in zf.namelist():
        return {}
    root = ET.fromstring(zf.read(rels_path))
    rels: Dict[str, Tuple[str, str]] = {}
    for el in root.findall("rel:Relationship", NS):
        rel_id = el.attrib["Id"]
        rel_type = el.attrib.get("Type", "").rsplit("/", 1)[-1]
        target = el.attrib.get("Target", "")
        rels[rel_id] = (rel_type, target)
    return rels


def load_shared_strings(zf: zipfile.ZipFile) -> List[str]:
    """Load the workbook shared string table."""
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    return [
        "".join(t.text or "" for t in si.findall(".//m:t", NS))
        for si in root.findall("m:si", NS)
    ]


def load_styles(zf: zipfile.ZipFile) -> Tuple[Dict[int, str], List[int]]:
    """Load custom number formats and cell style -> numFmtId table."""
    if "xl/styles.xml" not in zf.namelist():
        return {}, []
    root = ET.fromstring(zf.read("xl/styles.xml"))
    num_fmts = {
        int(nf.attrib["numFmtId"]): nf.attrib["formatCode"]
        for nf in root.findall(".//m:numFmts/m:numFmt", NS)
    }
    xfs = [
        int(xf.attrib.get("numFmtId", 0))
        for xf in root.findall(".//m:cellXfs/m:xf", NS)
    ]
    return num_fmts, xfs


def load_workbook_sheets(zf: zipfile.ZipFile) -> Tuple[List[SheetMeta], datetime]:
    """Read visible sheets and the workbook date epoch (1900 vs 1904)."""
    wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
    wb_rels = parse_rels(zf, "xl/_rels/workbook.xml.rels")

    wb_pr = wb_root.find("m:workbookPr", NS)
    use_1904 = wb_pr is not None and wb_pr.attrib.get("date1904") in ("1", "true")
    epoch = datetime(1904, 1, 1) if use_1904 else datetime(1899, 12, 30)

    sheets: List[SheetMeta] = []
    for sheet_el in wb_root.findall(".//m:sheets/m:sheet", NS):
        if sheet_el.attrib.get("state") == "hidden":
            continue
        name = sheet_el.attrib["name"].strip()
        rid = sheet_el.attrib[f"{REL_NS}id"]
        _, target = wb_rels[rid]
        xml_path = resolve_zip_target("xl/workbook.xml", target)
        rels_path = posixpath.join(
            posixpath.dirname(xml_path),
            "_rels",
            posixpath.basename(xml_path) + ".rels",
        )
        sheets.append(
            SheetMeta(
                name=name,
                slug=slugify(name),
                xml_path=xml_path,
                rels_path=rels_path,
            )
        )
    return sheets, epoch


def is_date_format(num_fmt_id: int, num_fmts: Dict[int, str]) -> Tuple[bool, str]:
    """Check whether an Excel numFmtId formats values as dates and return the format code."""
    if num_fmt_id in BUILTIN_DATE_FMT_IDS:
        return True, "yyyy-mm-dd"
    code = num_fmts.get(num_fmt_id, "")
    if not code:
        return False, ""
    cleaned = re.sub(r"\"[^\"]*\"|\[[^\]]*\]", "", code).lower()
    if any(tok in cleaned for tok in ("yyyy", "yy", "mmmm", "mmm", "dd", "d ")):
        return True, cleaned
    return False, ""


def format_excel_date(serial_value: float, fmt_code: str, epoch: datetime) -> str:
    """Format an Excel serial date respecting its original day/month/year precision."""
    dt = epoch + timedelta(days=int(round(serial_value)))
    has_day = "d" in fmt_code
    has_month = "m" in fmt_code
    if has_day:
        return dt.strftime("%Y-%m-%d")
    if has_month:
        return dt.strftime("%Y-%m")
    return dt.strftime("%Y")


def merge_hyperlink(text: str, url: Optional[str]) -> str:
    """Combine cell text with its Excel hyperlink URL without losing either."""
    cleaned = clean_text(text)
    if not url:
        return cleaned
    url = url.strip()
    if not cleaned or PLACEHOLDER_LINK_RE.match(cleaned):
        return url
    if url in cleaned:
        return cleaned
    return f"{cleaned} ({url})"


def extract_sheet_drawings(
    zf: zipfile.ZipFile, sheet: SheetMeta, sheet_rels: Dict[str, Tuple[str, str]]
) -> Dict[int, List[str]]:
    """Map 1-based row number -> list of zip media paths anchored on that row."""
    images_by_row: Dict[int, List[str]] = {}
    drawing_targets = [
        target for rtype, target in sheet_rels.values() if rtype == "drawing"
    ]
    for target in drawing_targets:
        drawing_path = resolve_zip_target(sheet.xml_path, target)
        if drawing_path not in zf.namelist():
            continue
        drawing_rels_path = posixpath.join(
            posixpath.dirname(drawing_path),
            "_rels",
            posixpath.basename(drawing_path) + ".rels",
        )
        drawing_rels = parse_rels(zf, drawing_rels_path)
        droot = ET.fromstring(zf.read(drawing_path))

        for anchor in list(droot):
            from_el = anchor.find("xdr:from", NS)
            blip_el = anchor.find(".//a:blip", NS)
            if from_el is None or blip_el is None:
                continue
            row_el = from_el.find("xdr:row", NS)
            embed_rid = blip_el.attrib.get(f"{REL_NS}embed")
            if row_el is None or not embed_rid or embed_rid not in drawing_rels:
                continue
            row_num = int(row_el.text) + 1  # Convert 0-based anchor row to 1-based sheet row
            _, media_target = drawing_rels[embed_rid]
            media_zip_path = resolve_zip_target(drawing_path, media_target)
            images_by_row.setdefault(row_num, []).append(media_zip_path)
    return images_by_row


def build_image_filename(
    record_id: str,
    event: str,
    location: str,
    ext: str,
    img_index: int = 0,
    total_imgs: int = 1,
) -> str:
    """Create a deterministic, human-readable filename for an extracted image."""
    label_slug = slugify(event or location, max_length=42)
    base = f"{record_id}_{label_slug}" if label_slug else record_id
    if total_imgs > 1:
        base = f"{base}_{img_index + 1}"
    return f"{base}{ext.lower()}"


def convert_xlsx_to_csv(
    input_xlsx: Path,
    output_csv: Path,
    images_dir: Path,
    project_root: Path,
    clean_images: bool = True,
) -> Tuple[List[Dict[str, str]], int]:
    """Convert the Excel workbook into a unified CSV and extracted image folder."""
    if not input_xlsx.exists():
        raise FileNotFoundError(f"Input workbook not found: {input_xlsx}")

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)

    records: List[Dict[str, str]] = []
    total_images_written = 0

    with zipfile.ZipFile(input_xlsx, "r") as zf:
        shared_strings = load_shared_strings(zf)
        num_fmts, xfs = load_styles(zf)
        sheets, epoch = load_workbook_sheets(zf)

        for sheet in sheets:
            category_img_dir = images_dir / sheet.slug
            if clean_images and category_img_dir.exists():
                shutil.rmtree(category_img_dir)
            category_img_dir.mkdir(parents=True, exist_ok=True)

            sroot = ET.fromstring(zf.read(sheet.xml_path))
            srels = parse_rels(zf, sheet.rels_path)

            hyperlinks: Dict[str, str] = {}
            for hl in sroot.findall(".//m:hyperlinks/m:hyperlink", NS):
                rid = hl.attrib.get(f"{REL_NS}id")
                if rid and rid in srels:
                    hyperlinks[hl.attrib["ref"]] = srels[rid][1]

            images_by_row = extract_sheet_drawings(zf, sheet, srels)

            rows_el = sroot.findall(".//m:sheetData/m:row", NS)
            if not rows_el:
                continue

            col_to_field: Dict[str, str] = {}
            seq = 0

            for row_el in rows_el:
                row_num = int(row_el.attrib["r"])
                raw_cells: Dict[str, Tuple[str, Optional[str], bool]] = {}

                for cell_el in row_el.findall("m:c", NS):
                    ref = cell_el.attrib["r"]
                    col = "".join(ch for ch in ref if ch.isalpha())
                    ctype = cell_el.attrib.get("t")
                    style_idx = int(cell_el.attrib.get("s", 0))
                    v_el = cell_el.find("m:v", NS)
                    is_el = cell_el.find("m:is", NS)

                    val = ""
                    from_excel_serial = False
                    if v_el is not None and v_el.text is not None:
                        if ctype == "s":
                            val = shared_strings[int(v_el.text)]
                        elif ctype in ("str", "b"):
                            val = v_el.text
                        else:
                            num_val = float(v_el.text)
                            nfid = xfs[style_idx] if style_idx < len(xfs) else 0
                            is_dt, fmt_code = is_date_format(nfid, num_fmts)
                            if is_dt:
                                val = format_excel_date(num_val, fmt_code, epoch)
                                from_excel_serial = True
                            elif num_val.is_integer():
                                val = str(int(num_val))
                            else:
                                val = v_el.text
                    elif is_el is not None:
                        val = "".join(t.text or "" for t in is_el.findall(".//m:t", NS))

                    val = clean_text(val)
                    hl_url = hyperlinks.get(ref)
                    if val or hl_url:
                        raw_cells[col] = (val, hl_url, from_excel_serial)

                # Row 1: build column-to-canonical-field mapping from header names.
                if row_num == 1:
                    for col, (header_val, _, _) in raw_cells.items():
                        key = re.sub(r"\s+", " ", header_val.strip().lower())
                        if key in HEADER_MAP:
                            col_to_field[col] = HEADER_MAP[key]
                    continue

                row_images = images_by_row.get(row_num, [])
                if not raw_cells and not row_images:
                    continue

                seq += 1
                record_id = f"{sheet.slug}-{seq:03d}"

                fields: Dict[str, Tuple[str, Optional[str], bool]] = {}
                for col, triple in raw_cells.items():
                    field = col_to_field.get(col)
                    if field:
                        fields[field] = triple

                event_text = fields.get("event", ("", None, False))[0]
                location_text = fields.get("location", ("", None, False))[0]
                date_raw, _, date_from_serial = fields.get("date", ("", None, False))
                parsed_date = parse_date_text(date_raw, from_excel_serial=date_from_serial)

                # Extract any embedded images anchored to this row.
                saved_rel_paths: List[str] = []
                for idx, media_zip_path in enumerate(row_images):
                    ext = Path(media_zip_path).suffix or ".jpg"
                    filename = build_image_filename(
                        record_id=record_id,
                        event=event_text,
                        location=location_text,
                        ext=ext,
                        img_index=idx,
                        total_imgs=len(row_images),
                    )
                    dest_path = category_img_dir / filename
                    dest_path.write_bytes(zf.read(media_zip_path))
                    rel_path = dest_path.relative_to(project_root).as_posix()
                    saved_rel_paths.append(rel_path)
                    total_images_written += 1

                # Handle image caption and external image source URL cleanly.
                caption_text, caption_url, _ = fields.get("image_caption", ("", None, False))
                img_ref_text, img_ref_url, _ = fields.get("image_ref", ("", None, False))

                image_source_url = caption_url or img_ref_url or ""
                if URL_RE.match(img_ref_text):
                    if not image_source_url:
                        image_source_url = img_ref_text
                    img_ref_text = ""

                image_caption = caption_text
                if img_ref_text and not image_caption:
                    image_caption = img_ref_text

                online_text, online_url, _ = fields.get("online_sources", ("", None, False))
                pub_text, pub_url, _ = fields.get("publications", ("", None, False))
                arch_text, arch_url, _ = fields.get("archives", ("", None, False))

                record = {
                    "id": record_id,
                    "category": sheet.slug,
                    "category_label": sheet.name,
                    "source_num": fields.get("source_num", ("", None, False))[0],
                    "subcategory": fields.get("subcategory", ("", None, False))[0],
                    "event": event_text,
                    "date_start": parsed_date.date_start,
                    "date_end": parsed_date.date_end,
                    "date_note": parsed_date.date_note,
                    "year": parsed_date.year,
                    "location": location_text,
                    "context": fields.get("context", ("", None, False))[0],
                    "image_path": "; ".join(saved_rel_paths),
                    "image_caption": image_caption,
                    "image_source_url": image_source_url,
                    "online_sources": merge_hyperlink(online_text, online_url),
                    "publications": merge_hyperlink(pub_text, pub_url),
                    "archives": merge_hyperlink(arch_text, arch_url),
                }
                records.append(record)

    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        writer.writerows(records)

    return records, total_images_written


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(
        description="Convert PERFORMING DISSENT.xlsx into a normalized CSV and extracted image directory."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=project_root / "PERFORMING DISSENT.xlsx",
        help="Path to the source .xlsx file.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=project_root / "data" / "performances.csv",
        help="Path to the generated CSV file.",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=project_root / "data" / "images",
        help="Directory where extracted images will be saved.",
    )
    parser.add_argument(
        "--no-clean",
        action="store_true",
        help="Do not delete existing files in category image folders before extracting.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parents[2]
    records, total_images = convert_xlsx_to_csv(
        input_xlsx=args.input.resolve(),
        output_csv=args.output.resolve(),
        images_dir=args.images_dir.resolve(),
        project_root=project_root,
        clean_images=not args.no_clean,
    )
    print(f"Wrote {len(records)} rows to {args.output.relative_to(project_root)}")
    print(f"Extracted {total_images} images into {args.images_dir.relative_to(project_root)}/")


if __name__ == "__main__":
    main()
