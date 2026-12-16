"""DSİ PDF tablolarını oku. Parametreler: 2016–2020 ZIP dosyası ve 2021 PDF dosyası."""
import csv
import re
import sys
from calendar import monthrange
from datetime import date
from pathlib import Path
from zipfile import ZipFile

import pypdfium2 as pdf

# Fiziksel PDF sayfaları, ilk sayfa 1.
PAGES = {
    "E03A017": [168, 159, 162],
    "D15A290": [631, 636, 651],
    "D18A045": [781, 778, 791],
}


def read_station(text, year, station, page):
    assert station in text[:110] and f"Ekim {year-1}" in text
    table = text.split("Gün Ekim")[1]
    rows = [line.split() for line in table.splitlines() if re.match(r"^\s*\d\d ", line)]
    assert len(rows) == 31 and all(len(row) == 13 for row in rows)
    means = re.search(r"Ortalama\s+(.+)", table)[1].split()
    for col, month in enumerate([10, 11, 12, *range(1, 10)], 1):
        y = year - int(month >= 10)
        values = []
        for day in range(1, monthrange(y, month)[1] + 1):
            row = rows[day - 1]
            assert int(row[0]) == day
            token = row[col]
            if token == "------":
                continue
            value = 0.0 if token == "KURU" else float(token)
            values.append(value)
            yield station, date(y, month, day), value, year, page, token
        if len(values) == monthrange(y, month)[1] and means[col - 1] != "KURU":
            published = float(means[col - 1])
            assert abs(sum(values) / len(values) - published) < max(.01, published * .01), (station, year, month)


def extract(archive, last_pdf):
    output = []
    with ZipFile(archive) as z:
        for year in (2019, 2020, 2021):
            source = last_pdf if year == 2021 else z.read(f"DSI_{year}.pdf")
            doc = pdf.PdfDocument(source)
            for station, pages in PAGES.items():
                num = pages[year - 2019]
                text = doc[num - 1].get_textpage().get_text_range().replace("\r", "")
                output.extend(read_station(text, year, station, num))
            doc.close()
    with Path(__file__).with_name("dsi_gunluk.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["istasyon", "tarih", "dsi", "su_yili", "pdf_sayfa", "hucre"])
        writer.writerows(row for row in output if row[1].year >= 2019)


if __name__ == "__main__":
    extract(*sys.argv[1:])
