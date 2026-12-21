import csv
import io
import unittest
from pathlib import Path

from rescue import CsvError, MAX_BYTES, rescue


def rows(data):
    return list(csv.reader(io.StringIO(data, newline="")))


class RescueTests(unittest.TestCase):
    def test_sample(self):
        sample = Path("static/sample.csv").read_bytes()
        result = rescue(sample)
        self.assertEqual(result["counts"], dict(input=8, ready=4, review=3, duplicates=1, repaired=1, issues=7))
        clean = rows(result["cleanCsv"])
        review = rows(result["reviewCsv"])
        self.assertEqual(clean[2][-1], "Two guests, one meal")
        self.assertEqual(clean[3][-1], "'=1+1")
        self.assertEqual([r[1] for r in review[1:]], ["Missing email", "Malformed email", "Wrong column count"])

    def test_checked_in_example_outputs_match_actual_worker(self):
        result = rescue(Path("static/sample.csv").read_bytes())
        self.assertEqual(Path("examples/ready-to-import.csv").read_bytes(), result["cleanCsv"].encode())
        self.assertEqual(Path("examples/needs-review.csv").read_bytes(), result["reviewCsv"].encode())

    def test_header_collisions_and_excel_literals(self):
        result = rescue(b"A,a,A_2,,+oops\n\t@demo,-4,+5, =2 , -oops")
        clean = rows(result["cleanCsv"])
        self.assertEqual(clean[0], ["A", "a_2", "A_2_2", "column_4", "'+oops"])
        self.assertEqual(clean[1], ["'@demo", "-4", "+5", "'=2", "'-oops"])

    def test_utf8_multiline_and_blank(self):
        result = rescue('\ufeffName,Notes\r\nMāya,"one\nline"\r\n,\r\n'.encode())
        self.assertEqual(rows(result["cleanCsv"]), [["Name", "Notes"], ["Māya", "one\nline"]])
        self.assertEqual(result["issues"][0]["row"], 4)

    def test_no_email_column_is_generic(self):
        self.assertEqual(rescue(b"item,price\na,-2")["counts"]["ready"], 1)

    def test_bad_input(self):
        for data in (b"", b"a", b"a\n\"unclosed", b"a\n\0", b"a\n\xff", b"x" * (MAX_BYTES + 1)):
            with self.subTest(data=data[:32]), self.assertRaises(CsvError):
                rescue(data)

    def test_row_limit_and_render_limit(self):
        self.assertEqual(len(rescue(b"email\n" + b"invalid\n" * 150)["issues"]), 100)
        with self.assertRaises(CsvError):
            rescue(b"a\n" + b"x\n" * 2001)
