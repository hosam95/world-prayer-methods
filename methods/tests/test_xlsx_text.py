"""Unit tests for xlsx_to_text in methods/methods.py (stdlib only: xlsx files built in memory with zipfile)."""
import io
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from methods import xlsx_to_text  # noqa: E402

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
RNS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'

CONTENT_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
WORKBOOK = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<workbook {NS} {RNS}><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
WORKBOOK_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')


def styles(cellxfs_xfs, numfmts=""):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<styleSheet {NS}>{numfmts}'
            f'<cellXfs count="{len(cellxfs_xfs)}">{"".join(cellxfs_xfs)}</cellXfs></styleSheet>')


def shared(strings):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<sst {NS} count="{len(strings)}">'
            + "".join(f"<si><t>{s}</t></si>" for s in strings) + "</sst>")


def sheet(rows_xml):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<worksheet {NS}><sheetData>{rows_xml}</sheetData></worksheet>')


def build_xlsx(sheet_xml, shared_xml=None, styles_xml=styles(['<xf numFmtId="0"/>'])):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("xl/workbook.xml", WORKBOOK)
        z.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_RELS)
        z.writestr("xl/styles.xml", styles_xml)
        if shared_xml is not None:
            z.writestr("xl/sharedStrings.xml", shared_xml)
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


# style index 1 -> built-in numFmtId 20 (h:mm), 2 -> numFmtId 14 (date), 3 -> custom "h:mm" (id 164)
XFS_14_20 = ['<xf numFmtId="0"/>', '<xf numFmtId="20"/>', '<xf numFmtId="14"/>', '<xf numFmtId="164"/>']
STYLES_CUSTOM = styles(XFS_14_20,
                       numfmts='<numFmts count="1"><numFmt numFmtId="164" formatCode="h:mm"/></numFmts>')


class XlsxTextTests(unittest.TestCase):
    def test_shared_strings_and_numbers(self):
        s = sheet('<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>42</v></c>'
                  '<c r="C1"><v>3.5</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s, shared(["Cairo", "Fajr"])))
        self.assertIsNone(err)
        self.assertEqual(text, "Cairo 42 3.5")

    def test_inline_string_and_boolean(self):
        s = sheet('<row r="1"><c r="A1" t="inlineStr"><is><t>inline</t></is></c>'
                  '<c r="B1" t="b"><v>1</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s))
        self.assertIsNone(err)
        self.assertEqual(text, "inline 1")

    def test_time_cell_builtin_20(self):
        # 0.2361111 of a day = 5:40
        s = sheet('<row r="1"><c r="A1" s="1"><v>0.2361111</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s, styles_xml=STYLES_CUSTOM))
        self.assertIsNone(err)
        self.assertEqual(text, "5:40")

    def test_time_cell_am_fraction(self):
        # 0.1402778 (3:22 stored as the day's fraction)
        s = sheet('<row r="1"><c r="A1" s="1"><v>0.1402778</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s, styles_xml=STYLES_CUSTOM))
        self.assertIsNone(err)
        self.assertEqual(text, "3:22")

    def test_date_cell_builtin_14(self):
        # serial 44562 = 2022-01-01
        s = sheet('<row r="1"><c r="A1" s="2"><v>44562</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s, styles_xml=STYLES_CUSTOM))
        self.assertIsNone(err)
        self.assertEqual(text, "2022-01-01")

    def test_custom_hmm_format(self):
        s = sheet('<row r="1"><c r="A1" s="3"><v>0.5</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s, styles_xml=STYLES_CUSTOM))
        self.assertIsNone(err)
        self.assertEqual(text, "12:00")

    def test_row_is_one_line_in_column_order(self):
        # cells written out of order (C before A) must still come out A B C
        s = (sheet('<row r="1"><c r="C1"><v>3</v></c><c r="A1" t="s"><v>1</v></c><c r="B1"><v>2.0</v></c></row>'
                   '<row r="2"><c r="A2" t="s"><v>0</v></c><c r="B2"><v>9</v></c></row>'))
        text, err = xlsx_to_text(build_xlsx(s, shared(["Cairo", "Maghrib"])))
        self.assertIsNone(err)
        self.assertEqual(text, "Maghrib 2 3\nCairo 9")

    def test_corrupt_zip(self):
        text, err = xlsx_to_text(b"this is not a zip file")
        self.assertIsNone(text)
        self.assertIsNotNone(err)
        self.assertIn("xlsx", err.lower())

    def test_number_trailing_zero_removed_only_when_dot_zero(self):
        s = sheet('<row r="1"><c r="A1"><v>7.0</v></c><c r="B1"><v>7.50</v></c></row>')
        text, err = xlsx_to_text(build_xlsx(s))
        self.assertIsNone(err)
        self.assertEqual(text, "7 7.50")


if __name__ == "__main__":
    unittest.main()