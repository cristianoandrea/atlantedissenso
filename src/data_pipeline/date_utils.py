"""Date parsing, ISO-8601 normalization, validation, and natural-language formatting.

Standardizes heterogeneous historical dates from spreadsheets into strict ISO-8601
fields (``date_start``, ``date_end``, ``date_note``, ``year``) for storage and
sorting, and formats them into natural language (Italian / English) for website
display.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional

MONTH_NAME_TO_NUM: Dict[str, int] = {
    # Italian
    "gennaio": 1,
    "febbraio": 2,
    "marzo": 3,
    "aprile": 4,
    "maggio": 5,
    "giugno": 6,
    "luglio": 7,
    "agosto": 8,
    "settembre": 9,
    "ottobre": 10,
    "novembre": 11,
    "dicembre": 12,
    # English
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}

MONTH_NAMES_BY_LOCALE: Dict[str, tuple[str, ...]] = {
    "it": (
        "",
        "gennaio",
        "febbraio",
        "marzo",
        "aprile",
        "maggio",
        "giugno",
        "luglio",
        "agosto",
        "settembre",
        "ottobre",
        "novembre",
        "dicembre",
    ),
    "en": (
        "",
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ),
}

_MONTH_PATTERN = "|".join(sorted(MONTH_NAME_TO_NUM.keys(), key=len, reverse=True))
_DASH = r"[-–—]"

_ISO_RE = re.compile(r"^\d{4}(?:-\d{2}(?:-\d{2})?)?$")
_YEAR_RE = re.compile(r"\b(1[789]\d{2}|20\d{2})\b")

# Exact patterns (ordered from most specific to most general)
_RE_FULL_RANGE_IT = re.compile(
    rf"^(?:dal\s+)?(\d{{1,2}})[°º]?\s+({_MONTH_PATTERN})\s+(\d{{4}})\s*(?:al|{_DASH})\s*"
    rf"(\d{{1,2}})[°º]?\s+({_MONTH_PATTERN})\s+(\d{{4}})$",
    re.IGNORECASE,
)
_RE_SAME_MONTH_DAY_RANGE = re.compile(
    rf"^(\d{{1,2}})[°º]?\s*{_DASH}\s*(\d{{1,2}})[°º]?\s+({_MONTH_PATTERN}),?\s+(\d{{4}})$",
    re.IGNORECASE,
)
_RE_SINGLE_DAY_DMY = re.compile(
    rf"^(\d{{1,2}})[°º]?\s+({_MONTH_PATTERN}),?\s+(\d{{4}})$",
    re.IGNORECASE,
)
_RE_SINGLE_DAY_MDY = re.compile(
    rf"^({_MONTH_PATTERN})\s+(\d{{1,2}})[°º]?,?\s+(\d{{4}})$",
    re.IGNORECASE,
)
_RE_MONTH_RANGE_SAME_YEAR = re.compile(
    rf"^({_MONTH_PATTERN})\s*{_DASH}\s*({_MONTH_PATTERN}),?\s+(\d{{4}})$",
    re.IGNORECASE,
)
_RE_SINGLE_MONTH = re.compile(
    rf"^({_MONTH_PATTERN}),?\s+(\d{{4}})$",
    re.IGNORECASE,
)
_RE_YEAR_RANGE_FULL = re.compile(rf"^(\d{{4}})\s*{_DASH}\s*(\d{{4}})$")
_RE_YEAR_RANGE_SHORT = re.compile(rf"^(\d{{4}})\s*{_DASH}\s*(\d{{2}})$")
_RE_YEAR_WITH_NOTE = re.compile(r"^(\d{4})\s*,\s*(.+)$")
_RE_DATED_BETWEEN = re.compile(
    rf"^immagine\s+datata\s+tra\s+(\d{{4}})\s*{_DASH}\s*(\d{{4}})$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ParsedDate:
    """Normalized representation of a performance date."""

    date_start: str = ""
    date_end: str = ""
    date_note: str = ""

    @property
    def year(self) -> str:
        if self.date_start and len(self.date_start) >= 4:
            return self.date_start[:4]
        match = _YEAR_RE.search(self.date_note)
        return match.group(1) if match else ""


def is_valid_iso_date(value: str) -> bool:
    """Return True if ``value`` is a valid ISO-8601 date (YYYY, YYYY-MM, or YYYY-MM-DD)."""
    if not value or not _ISO_RE.match(value):
        return False
    parts = value.split("-")
    try:
        if len(parts) == 1:
            int(parts[0])
            return True
        if len(parts) == 2:
            datetime.strptime(value, "%Y-%m")
            return True
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def _fmt_iso_dmy(day: str, month_name: str, year: str) -> str:
    month_num = MONTH_NAME_TO_NUM[month_name.lower()]
    iso = f"{int(year):04d}-{month_num:02d}-{int(day):02d}"
    if not is_valid_iso_date(iso):
        raise ValueError(f"Invalid calendar date: {iso}")
    return iso


def _fmt_iso_my(month_name: str, year: str) -> str:
    month_num = MONTH_NAME_TO_NUM[month_name.lower()]
    return f"{int(year):04d}-{month_num:02d}"


def parse_date_text(raw: str, from_excel_serial: bool = False) -> ParsedDate:
    """Parse a raw date string into uniform ISO-8601 ``date_start`` / ``date_end`` + ``date_note``."""
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text:
        return ParsedDate()

    # Already formatted from an Excel date serial (guaranteed ISO YYYY-MM-DD / YYYY-MM / YYYY).
    if from_excel_serial and is_valid_iso_date(text):
        return ParsedDate(date_start=text)

    # Strict ISO date (single day or year; YYYY-MM only if month is 01..12 and not an abbreviated year range).
    if re.match(r"^\d{4}-\d{2}-\d{2}$", text) and is_valid_iso_date(text):
        return ParsedDate(date_start=text)
    if re.match(r"^\d{4}$", text):
        return ParsedDate(date_start=text)

    # Full day-month-year range (e.g. "Dal 4 luglio 1965 al 4 luglio 1969")
    m = _RE_FULL_RANGE_IT.match(text)
    if m:
        d1, mo1, y1, d2, mo2, y2 = m.groups()
        return ParsedDate(
            date_start=_fmt_iso_dmy(d1, mo1, y1),
            date_end=_fmt_iso_dmy(d2, mo2, y2),
        )

    # Same-month day range (e.g. "13-16 novembre 1912", "10–11 dicembre 2014", "6–7 giugno 2020")
    m = _RE_SAME_MONTH_DAY_RANGE.match(text)
    if m:
        d1, d2, mo, y = m.groups()
        return ParsedDate(
            date_start=_fmt_iso_dmy(d1, mo, y),
            date_end=_fmt_iso_dmy(d2, mo, y),
        )

    # Single day DMY (e.g. "1° giugno 1991", "1° dicembre 2014", "17 May 1970")
    m = _RE_SINGLE_DAY_DMY.match(text)
    if m:
        d, mo, y = m.groups()
        return ParsedDate(date_start=_fmt_iso_dmy(d, mo, y))

    # Single day MDY (e.g. "May 17, 1970")
    m = _RE_SINGLE_DAY_MDY.match(text)
    if m:
        mo, d, y = m.groups()
        return ParsedDate(date_start=_fmt_iso_dmy(d, mo, y))

    # Same-year month range (e.g. "novembre - dicembre 1929")
    m = _RE_MONTH_RANGE_SAME_YEAR.match(text)
    if m:
        mo1, mo2, y = m.groups()
        return ParsedDate(
            date_start=_fmt_iso_my(mo1, y),
            date_end=_fmt_iso_my(mo2, y),
        )

    # Single month + year (e.g. "marzo 1966")
    m = _RE_SINGLE_MONTH.match(text)
    if m:
        mo, y = m.groups()
        return ParsedDate(date_start=_fmt_iso_my(mo, y))

    # Full year range (e.g. "1839-1844", "1850–1870")
    m = _RE_YEAR_RANGE_FULL.match(text)
    if m:
        y1, y2 = m.groups()
        return ParsedDate(date_start=y1, date_end=y2)

    # Short year range vs YYYY-MM (e.g. "1949-64" -> 1949..1964, whereas "1966-03" -> 1966-03)
    m = _RE_YEAR_RANGE_SHORT.match(text)
    if m:
        y1, tail = m.groups()
        tail_num = int(tail)
        # If separator is en-dash/em-dash or tail > 12, it is an abbreviated end year.
        if tail_num > 12 or "–" in text or "—" in text:
            y2 = f"{y1[:2]}{tail}"
            return ParsedDate(date_start=y1, date_end=y2)
        if is_valid_iso_date(f"{y1}-{tail}"):
            return ParsedDate(date_start=f"{y1}-{tail}")

    # "immagine datata tra 1890-1910"
    m = _RE_DATED_BETWEEN.match(text)
    if m:
        y1, y2 = m.groups()
        return ParsedDate(
            date_start=y1,
            date_end=y2,
            date_note=f"immagine datata tra {y1} e {y2}",
        )

    # Year with trailing editorial note (e.g. "1990, data da verificare")
    m = _RE_YEAR_WITH_NOTE.match(text)
    if m:
        y, note = m.groups()
        return ParsedDate(date_start=y, date_note=note.strip())

    # Fallback for complex or approximate historical spans (e.g. "1867–1868, 1877 e 1879",
    # "1851-fine ottocento", "fine 800 inizio 900").
    years = _YEAR_RE.findall(text)
    if len(years) >= 2:
        return ParsedDate(date_start=years[0], date_end=years[-1], date_note=text)
    if len(years) == 1:
        return ParsedDate(date_start=years[0], date_note=text)
    return ParsedDate(date_note=text)


def _format_day(day: int, locale: str) -> str:
    if locale == "it" and day == 1:
        return "1°"
    return str(day)


def _format_single_iso(iso_date: str, locale: str = "it") -> str:
    months = MONTH_NAMES_BY_LOCALE[locale]
    parts = iso_date.split("-")
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        year, month = int(parts[0]), int(parts[1])
        return f"{months[month]} {year}"
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    return f"{_format_day(day, locale)} {months[month]} {year}"


def format_date_natural(
    date_start: str,
    date_end: str = "",
    date_note: str = "",
    locale: str = "it",
) -> str:
    """Format normalized ISO date fields into natural language for website display.

    Examples (locale="it"):
        ("1991-06-01", "", "") -> "1° giugno 1991"
        ("2014-12-10", "2014-12-11", "") -> "10–11 dicembre 2014"
        ("1929-11", "1929-12", "") -> "novembre–dicembre 1929"
        ("1965-07-04", "1969-07-04", "") -> "4 luglio 1965 – 4 luglio 1969"
        ("1839", "1844", "") -> "1839–1844"
        ("1990", "", "data da verificare") -> "1990 (data da verificare)"
    """
    if locale not in MONTH_NAMES_BY_LOCALE:
        raise ValueError(f"Unsupported locale: {locale!r}")

    start = (date_start or "").strip()
    end = (date_end or "").strip()
    note = (date_note or "").strip()

    if not start:
        return note

    # If note already contains the full human-readable multi-period expression (e.g.
    # "1867–1868, 1877 e 1879" or "1851-fine ottocento"), show it directly.
    if note and start[:4] in note and not note.lower().startswith("immagine "):
        return note

    months = MONTH_NAMES_BY_LOCALE[locale]
    if not end or end == start:
        rendered = _format_single_iso(start, locale)
    else:
        sp = start.split("-")
        ep = end.split("-")
        if len(sp) == 3 and len(ep) == 3 and sp[0] == ep[0] and sp[1] == ep[1]:
            # Same year and month: "10–11 dicembre 2014"
            d1, d2 = _format_day(int(sp[2]), locale), _format_day(int(ep[2]), locale)
            rendered = f"{d1}–{d2} {months[int(sp[1])]} {sp[0]}"
        elif len(sp) == 2 and len(ep) == 2 and sp[0] == ep[0]:
            # Same year month range: "novembre–dicembre 1929"
            rendered = f"{months[int(sp[1])]}–{months[int(ep[1])]} {sp[0]}"
        elif len(sp) == 1 and len(ep) == 1:
            # Year range: "1839–1844"
            rendered = f"{sp[0]}–{ep[0]}"
        else:
            rendered = f"{_format_single_iso(start, locale)} – {_format_single_iso(end, locale)}"

    if note:
        return f"{rendered} ({note})"
    return rendered
