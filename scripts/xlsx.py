"""Read the rows of an Excel workbook one at a time, with the standard library only, so that a large file needs little memory."""

from __future__ import annotations

import re
import zipfile
from datetime import datetime, timedelta
from xml.etree.ElementTree import iterparse

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def _strings(z):
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    out = []
    with z.open("xl/sharedStrings.xml") as f:
        for _, el in iterparse(f):
            if el.tag == NS + "si":
                out.append("".join(t.text or "" for t in el.iter(NS + "t")))
                el.clear()
    return out


def _column(ref):
    n = 0
    for c in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(c) - 64
    return n - 1


def sheets(path) -> dict:
    """Sheet names and where each is kept in the file, in order."""
    with zipfile.ZipFile(path) as z:
        with z.open("xl/_rels/workbook.xml.rels") as f:
            where = {el.get("Id"): el.get("Target") for _, el in iterparse(f) if el.tag.endswith("Relationship")}
        with z.open("xl/workbook.xml") as f:
            found = [(el.get("name"), where[el.get(REL)]) for _, el in iterparse(f) if el.tag == NS + "sheet"]
    return {n: t.lstrip("/") if t.startswith("/") else "xl/" + t for n, t in found}


def rows(path, only=None):
    """Yield ``(sheet, [cell, ...])``. Numbers come back as floats, everything else as text, an empty cell as None."""
    names = sheets(path)
    with zipfile.ZipFile(path) as z:
        text = _strings(z)
        for name, part in names.items():
            if only and not only(name):
                continue
            with z.open(part) as f:
                parent = None
                for event, el in iterparse(f, events=("start", "end")):
                    if event == "start":
                        if el.tag == NS + "sheetData":
                            parent = el
                        continue
                    if el.tag != NS + "row":
                        continue
                    row = []
                    for i, c in enumerate(el.iter(NS + "c")):
                        k = _column(c.get("r")) if c.get("r") else i
                        row += [None] * (k + 1 - len(row))
                        kind, v = c.get("t"), c.find(NS + "v")
                        if kind == "inlineStr":
                            row[k] = "".join(t.text or "" for t in c.iter(NS + "t"))
                        elif v is not None and v.text is not None:
                            row[k] = text[int(v.text)] if kind == "s" else v.text if kind in ("str", "e", "d") else float(v.text)
                    yield name, row
                    if parent is not None:
                        parent.clear()


def day(number: float) -> datetime:
    """An Excel date number as a date and time, to the nearest second."""
    return datetime(1899, 12, 30) + timedelta(seconds=round(number * 86400))
