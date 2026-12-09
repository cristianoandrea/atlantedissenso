"""Unit tests for date normalization and natural-language formatting."""

import unittest

from src.data_pipeline.date_utils import (
    ParsedDate,
    format_date_natural,
    is_valid_iso_date,
    parse_date_text,
)


class TestDateParsing(unittest.TestCase):
    def test_single_day_italian_natural_language(self) -> None:
        self.assertEqual(
            parse_date_text("1° giugno 1991"),
            ParsedDate(date_start="1991-06-01"),
        )
        self.assertEqual(
            parse_date_text("1° dicembre 2014"),
            ParsedDate(date_start="2014-12-01"),
        )

    def test_same_month_day_ranges(self) -> None:
        self.assertEqual(
            parse_date_text("13-16 novembre 1912"),
            ParsedDate(date_start="1912-11-13", date_end="1912-11-16"),
        )
        self.assertEqual(
            parse_date_text("10–11 dicembre 2014"),
            ParsedDate(date_start="2014-12-10", date_end="2014-12-11"),
        )
        self.assertEqual(
            parse_date_text("6–7 giugno 2020"),
            ParsedDate(date_start="2020-06-06", date_end="2020-06-07"),
        )

    def test_full_date_range(self) -> None:
        self.assertEqual(
            parse_date_text("Dal 4 luglio 1965 al 4 luglio 1969"),
            ParsedDate(date_start="1965-07-04", date_end="1969-07-04"),
        )

    def test_month_range_and_year_ranges(self) -> None:
        self.assertEqual(
            parse_date_text("novembre - dicembre 1929"),
            ParsedDate(date_start="1929-11", date_end="1929-12"),
        )
        self.assertEqual(
            parse_date_text("1839-1844"),
            ParsedDate(date_start="1839", date_end="1844"),
        )
        self.assertEqual(
            parse_date_text("1850–1870"),
            ParsedDate(date_start="1850", date_end="1870"),
        )
        self.assertEqual(
            parse_date_text("1949-64"),
            ParsedDate(date_start="1949", date_end="1964"),
        )

    def test_annotated_and_approximate_dates(self) -> None:
        self.assertEqual(
            parse_date_text("1990, data da verificare"),
            ParsedDate(date_start="1990", date_note="data da verificare"),
        )
        self.assertEqual(
            parse_date_text("immagine datata tra 1890-1910"),
            ParsedDate(
                date_start="1890",
                date_end="1910",
                date_note="immagine datata tra 1890 e 1910",
            ),
        )
        self.assertEqual(
            parse_date_text("fine 800 inizio 900"),
            ParsedDate(date_note="fine 800 inizio 900"),
        )

    def test_iso_validation(self) -> None:
        self.assertTrue(is_valid_iso_date("1969-11-14"))
        self.assertTrue(is_valid_iso_date("1966-03"))
        self.assertTrue(is_valid_iso_date("1845"))
        self.assertFalse(is_valid_iso_date("1949-64"))
        self.assertFalse(is_valid_iso_date("2020-02-30"))
        self.assertFalse(is_valid_iso_date("1° giugno 1991"))


class TestNaturalFormatting(unittest.TestCase):
    def test_italian_formatting(self) -> None:
        self.assertEqual(format_date_natural("1991-06-01", locale="it"), "1° giugno 1991")
        self.assertEqual(format_date_natural("1969-11-14", locale="it"), "14 novembre 1969")
        self.assertEqual(format_date_natural("1966-03", locale="it"), "marzo 1966")
        self.assertEqual(
            format_date_natural("2014-12-10", "2014-12-11", locale="it"),
            "10–11 dicembre 2014",
        )
        self.assertEqual(
            format_date_natural("1929-11", "1929-12", locale="it"),
            "novembre–dicembre 1929",
        )
        self.assertEqual(
            format_date_natural("1965-07-04", "1969-07-04", locale="it"),
            "4 luglio 1965 – 4 luglio 1969",
        )
        self.assertEqual(format_date_natural("1839", "1844", locale="it"), "1839–1844")
        self.assertEqual(
            format_date_natural("1990", "", "data da verificare", locale="it"),
            "1990 (data da verificare)",
        )

    def test_english_formatting(self) -> None:
        self.assertEqual(format_date_natural("1991-06-01", locale="en"), "1 June 1991")
        self.assertEqual(format_date_natural("1966-03", locale="en"), "March 1966")
        self.assertEqual(
            format_date_natural("2014-12-10", "2014-12-11", locale="en"),
            "10–11 December 2014",
        )


if __name__ == "__main__":
    unittest.main()
