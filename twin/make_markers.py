"""Rebuild the A4 vector markers with the same dictionary as the tracker."""

from pathlib import Path

import cv2
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from vision import DICTIONARY


def make_sheet():
    page = canvas.Canvas(str(Path(__file__).with_name("markers.pdf")), pagesize=A4, invariant=1)
    page.setTitle("Gustav Nissen | Optical tracking markers")
    page.translate(0, A4[1])
    page.scale(mm, mm)
    ink, teal = "#173342", "#006C6C"

    def label(x, y, text, size=11, bold=False, colour=ink, centre=False):
        page.setFillColor(colour)
        page.setFont("Helvetica-Bold" if bold else "Helvetica", size / mm)
        draw = page.drawCentredString if centre else page.drawString
        draw(x, -y, text)

    label(15, 15, "NISSEN    /    PASSIVE TRACKING                                     ArUco    /    DICT_4X4_50", 9, True, teal)
    label(15, 29, "Overhead camera markers", 23, True)
    label(15, 39, "Print on matte A4 at 100%. Disable fit to page.")
    label(15, 45, "Check the scale bar with a ruler before cutting.")
    page.setStrokeColor(ink)
    page.setLineWidth(0.3)
    page.line(145, -38, 195, -38)
    for x in (145, 195):
        page.line(x, -36, x, -40)
    label(170, 45, "50 mm", 10, True, centre=True)
    page.line(15, -51, 195, -51)

    def marker(i, x, y, name):
        label(x, y-23, f"{i}   /   {name}", 10, True, teal, True)
        page.saveState()
        page.translate(x, -y)
        page.setStrokeColor("#879699")
        page.setLineWidth(0.15)
        page.setDash([1, 1])
        page.rect(-18, -18, 36, 36)
        cells = cv2.aruco.generateImageMarker(DICTIONARY, i, 6)
        path = page.beginPath()
        for row, line in enumerate(cells):
            for col, value in enumerate(line):
                if value == 0:
                    path.rect(4*col-12, 8-4*row, 4, 4)
        page.setFillColor("black")
        page.drawPath(path, fill=1, stroke=0)
        page.restoreState()

    marker(0, 47, 84, "TOP LEFT")
    marker(1, 163, 84, "TOP RIGHT")
    marker(2, 163, 160, "BOTTOM RIGHT")
    marker(3, 47, 160, "BOTTOM LEFT")
    marker(4, 105, 122, "MOVING")
    label(105, 189, "Cut along the dashed lines. Each black square is 24 mm with a 6 mm white border.", 10, centre=True)
    page.line(15, -198, 195, -198)
    for i, (title, detail) in enumerate([
        ("Mount all five markers flat in the same plane.",
         "Use a fixed overhead camera. Keep every edge visible, with at least 24 pixels per side."),
        ("Arrange the four fixed centres in a rectangle. This page only shows their order.",
         "Measure width from 0 to 1 and height from 0 to 3, centre to centre, in millimetres."),
        ("Measure the axis from 0. X points right and Y points down.",
         "Measure radius to the centre of 4. Record the zero angle clockwise from positive X."),
    ]):
        y = 210 + 20*i
        label(15, y, str(i+1).zfill(2), 11, True, teal)
        label(25, y, title, 11, True)
        label(25, y+6, detail, 10)
    page.line(15, -267, 195, -267)
    label(15, 276, "Before moving the machine", 10, True, teal)
    label(15, 282, "Secure the labels clear of yarn and moving parts. Check a full turn by hand with power isolated.", 10)
    page.save()


if __name__ == "__main__":
    make_sheet()
