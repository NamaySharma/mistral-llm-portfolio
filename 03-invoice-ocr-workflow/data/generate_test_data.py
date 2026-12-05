# generate_test_data.py
# Goal: create the test data for Project 3 (invoice OCR workflow).
# It writes: purchase_orders.csv, 15 invoices (11 PDFs and 4 phone-style photos), and ground_truth.csv.
# The invoices belong to Oskalyn Technik GmbH, the fictional company from Project 2.
# Every number is written out in this file, so the answer key comes from the same data as the invoices.
# This script only makes test data. It is not part of the invoice pipeline.

# Load the built-in CSV tool, used to write purchase_orders.csv and ground_truth.csv.
import csv

# Load the built-in tool for folders and file paths.
import os

# Load reportlab, a library that draws PDF files.
# Why: it lets us draw invoices like a printed document. Alternative not picked: writing HTML and converting it (needs extra tools).
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

# Load Pillow, a library that draws and edits images.
# Why: it lets us draw the phone-photo invoices and make them look grey, blurry, and rotated.
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

# Folder that holds this script and the generated files, next to this file.
DATA_DIR = os.path.dirname(os.path.abspath(__file__))
# Folder for the invoice files.
INVOICE_DIR = os.path.join(DATA_DIR, "invoices")
# Path to the purchase order list.
PO_PATH = os.path.join(DATA_DIR, "purchase_orders.csv")
# Path to the answer key.
GROUND_TRUTH_PATH = os.path.join(DATA_DIR, "ground_truth.csv")
# Path to the line items answer key, one row per line item.
LINES_PATH = os.path.join(DATA_DIR, "ground_truth_lines.csv")
# The currency of every invoice in this test set.
CURRENCY = "EUR"

# The purchase orders: one row per purchase order.
# Columns: po_number, supplier_name, supplier_vat, item_description, quantity, unit_price, net_total, order_date.
PURCHASE_ORDERS = [
    ["PO-2026-0101", "Brandt & Lenz Metallwaren GmbH", "DE284105937", "Steel brackets, type B", 400, "4.20", "1680.00", "2026-09-02"],
    ["PO-2026-0102", "Nordwerk Elektrotechnik KG", "DE301774562", "Control cable (per metre)", 2000, "0.85", "1700.00", "2026-09-05"],
    ["PO-2026-0103", "Kessler Verpackung GmbH", "DE177320684", "Cardboard shipping boxes, large", 1500, "0.62", "930.00", "2026-09-07"],
    ["PO-2026-0104", "Altmark Industrieservice GmbH", "DE209846133", "Maintenance visit, technician day", 3, "1150.00", "3450.00", "2026-09-09"],
    ["PO-2026-0105", "Silbersee Logistik GmbH", "DE254190871", "Pallet freight, regional", 12, "95.00", "1140.00", "2026-09-10"],
    ["PO-2026-0106", "Hallenberg Schmiedetechnik GmbH", "DE163508279", "Forged drive shafts", 120, "68.00", "8160.00", "2026-09-12"],
    ["PO-2026-0107", "Rheinfeld Sensortechnik GmbH", "DE318065247", "Pressure sensor, model PS-40", 250, "52.40", "13100.00", "2026-09-14"],
    ["PO-2026-0108", "Kolbenhof Maschinenbau GmbH", "DE196452810", "Hydraulic pump, model HP-6", 6, "1850.00", "11100.00", "2026-09-15"],
    ["PO-2026-0109", "Pelletier Composants SAS", "FR44512806930", "Connector housing set", 3000, "1.10", "3300.00", "2026-09-16"],
    ["PO-2026-0110", "Quellmann Facility Services GmbH", "DE241683507", "Cleaning service, per month", 3, "780.00", "2340.00", "2026-09-18"],
    ["PO-2026-0111", "Bergwald IT-Dienste GmbH", "DE372519846", "Docking station, dual monitor", 40, "245.00", "9800.00", "2026-09-21"],
    ["PO-2026-0112", "Tannhof Büroservice GmbH", "DE125937604", "Office chair, ergonomic", 25, "189.00", "4725.00", "2026-09-22"],
    ["PO-2026-0113", "Westhof Reinigungsbedarf GmbH", "DE487231560", "Industrial cleaning concentrate", 500, "6.40", "3200.00", "2026-09-24"],
]

# The 15 invoices. Each one is written out in full.
# "kind" is "pdf" or "photo". "style" (0, 1, or 2) picks one of three layouts for PDFs.
# "problem" is empty for a correct invoice. For a problem invoice it says what is wrong.
INVOICES = [
    # 1. Correct. Matches PO-2026-0101.
    {"file": "invoice_01.pdf", "kind": "pdf", "style": 0, "supplier": "Brandt & Lenz Metallwaren GmbH", "supplier_vat": "DE284105937",
     "invoice_no": "BL-26-1181", "date": "2026-09-14", "po": "PO-2026-0101", "vat_label": "19%",
     "lines": [["Steel brackets, type B", "400", "4.20", "1680.00"]], "net": "1680.00", "vat": "319.20", "total": "1999.20", "problem": ""},
    # 2. Correct photo. Matches PO-2026-0103.
    {"file": "invoice_02.jpg", "kind": "photo", "style": 0, "supplier": "Kessler Verpackung GmbH", "supplier_vat": "DE177320684",
     "invoice_no": "KV-26-0457", "date": "2026-09-16", "po": "PO-2026-0103", "vat_label": "19%",
     "lines": [["Cardboard shipping boxes, large", "1500", "0.62", "930.00"]], "net": "930.00", "vat": "176.70", "total": "1106.70", "problem": ""},
    # 3. Correct. Matches PO-2026-0104.
    {"file": "invoice_03.pdf", "kind": "pdf", "style": 1, "supplier": "Altmark Industrieservice GmbH", "supplier_vat": "DE209846133",
     "invoice_no": "AI-2026-0912", "date": "2026-09-18", "po": "PO-2026-0104", "vat_label": "19%",
     "lines": [["Maintenance visit, technician day", "3", "1150.00", "3450.00"]], "net": "3450.00", "vat": "655.50", "total": "4105.50", "problem": ""},
    # 4. Correct. Matches PO-2026-0105.
    {"file": "invoice_04.pdf", "kind": "pdf", "style": 2, "supplier": "Silbersee Logistik GmbH", "supplier_vat": "DE254190871",
     "invoice_no": "SL-26-3308", "date": "2026-09-19", "po": "PO-2026-0105", "vat_label": "19%",
     "lines": [["Pallet freight, regional", "12", "95.00", "1140.00"]], "net": "1140.00", "vat": "216.60", "total": "1356.60", "problem": ""},
    # 5. Correct. Matches PO-2026-0107.
    {"file": "invoice_05.pdf", "kind": "pdf", "style": 0, "supplier": "Rheinfeld Sensortechnik GmbH", "supplier_vat": "DE318065247",
     "invoice_no": "RS-2026-0774", "date": "2026-09-23", "po": "PO-2026-0107", "vat_label": "19%",
     "lines": [["Pressure sensor, model PS-40", "250", "52.40", "13100.00"]], "net": "13100.00", "vat": "2489.00", "total": "15589.00", "problem": ""},
    # 6. Correct photo. Matches PO-2026-0110.
    {"file": "invoice_06.jpg", "kind": "photo", "style": 0, "supplier": "Quellmann Facility Services GmbH", "supplier_vat": "DE241683507",
     "invoice_no": "QF-26-0231", "date": "2026-10-01", "po": "PO-2026-0110", "vat_label": "19%",
     "lines": [["Cleaning service, per month", "3", "780.00", "2340.00"]], "net": "2340.00", "vat": "444.60", "total": "2784.60", "problem": ""},
    # 7. Correct. Matches PO-2026-0111. Total is just under 12,000 gross.
    {"file": "invoice_07.pdf", "kind": "pdf", "style": 1, "supplier": "Bergwald IT-Dienste GmbH", "supplier_vat": "DE372519846",
     "invoice_no": "BW-26-5520", "date": "2026-10-02", "po": "PO-2026-0111", "vat_label": "19%",
     "lines": [["Docking station, dual monitor", "40", "245.00", "9800.00"]], "net": "9800.00", "vat": "1862.00", "total": "11662.00", "problem": ""},
    # 8. Correct. Matches PO-2026-0113.
    {"file": "invoice_08.pdf", "kind": "pdf", "style": 2, "supplier": "Westhof Reinigungsbedarf GmbH", "supplier_vat": "DE487231560",
     "invoice_no": "WR-26-0093", "date": "2026-10-05", "po": "PO-2026-0113", "vat_label": "19%",
     "lines": [["Industrial cleaning concentrate", "500", "6.40", "3200.00"]], "net": "3200.00", "vat": "608.00", "total": "3808.00", "problem": ""},
    # 9. Problem, photo: the totals do not add up.
    {"file": "invoice_09.jpg", "kind": "photo", "style": 0, "supplier": "Hallenberg Schmiedetechnik GmbH", "supplier_vat": "DE163508279",
     "invoice_no": "HS-26-2290", "date": "2026-09-29", "po": "PO-2026-0106", "vat_label": "19%",
     "lines": [["Forged drive shafts", "120", "68.00", "8160.00"]], "net": "8160.00", "vat": "1550.40", "total": "9810.40",
     "problem": "Totals do not add up: net 8,160.00 plus VAT 1,550.40 is 9,710.40, but the invoice states 9,810.40."},
    # 10. Problem: wrong VAT rate. 18% is used, the German rate is 19%.
    {"file": "invoice_10.pdf", "kind": "pdf", "style": 0, "supplier": "Kolbenhof Maschinenbau GmbH", "supplier_vat": "DE196452810",
     "invoice_no": "KM-26-0882", "date": "2026-09-30", "po": "PO-2026-0108", "vat_label": "18%",
     "lines": [["Hydraulic pump, model HP-6", "6", "1850.00", "11100.00"]], "net": "11100.00", "vat": "1998.00", "total": "13098.00",
     "problem": "Wrong VAT: 18% was used. The German rate is 19%, which gives 2,109.00, not 1,998.00."},
    # 11. Problem: the purchase order number does not exist.
    {"file": "invoice_11.pdf", "kind": "pdf", "style": 1, "supplier": "Nordwerk Elektrotechnik KG", "supplier_vat": "DE301774562",
     "invoice_no": "NE-26-1140", "date": "2026-10-03", "po": "PO-2026-0999", "vat_label": "19%",
     "lines": [["Control cable (per metre)", "800", "0.85", "680.00"]], "net": "680.00", "vat": "129.20", "total": "809.20",
     "problem": "PO number PO-2026-0999 does not exist in the purchase order list."},
    # 12. Problem: the unit price is above the allowed tolerance (PO price 0.85, invoice price 0.95).
    {"file": "invoice_12.pdf", "kind": "pdf", "style": 2, "supplier": "Nordwerk Elektrotechnik KG", "supplier_vat": "DE301774562",
     "invoice_no": "NE-26-1187", "date": "2026-10-06", "po": "PO-2026-0102", "vat_label": "19%",
     "lines": [["Control cable (per metre)", "2000", "0.95", "1900.00"]], "net": "1900.00", "vat": "361.00", "total": "2261.00",
     "problem": "Unit price 0.95 is above the PO price of 0.85 by more than the allowed tolerance (the lower of 2 percent or 25 euro, which is 0.017 per metre)."},
    # 13. Problem: a duplicate of invoice_02 (same supplier, same invoice number, same amounts).
    {"file": "invoice_13.pdf", "kind": "pdf", "style": 0, "supplier": "Kessler Verpackung GmbH", "supplier_vat": "DE177320684",
     "invoice_no": "KV-26-0457", "date": "2026-09-16", "po": "PO-2026-0103", "vat_label": "19%",
     "lines": [["Cardboard shipping boxes, large", "1500", "0.62", "930.00"]], "net": "930.00", "vat": "176.70", "total": "1106.70",
     "problem": "Duplicate of invoice_02.jpg: same supplier, same invoice number KV-26-0457, same amounts."},
    # 14. Problem, photo: no purchase order number. The matching PO is PO-2026-0109 but it is not quoted.
    {"file": "invoice_14.jpg", "kind": "photo", "style": 0, "supplier": "Pelletier Composants SAS", "supplier_vat": "FR44512806930",
     "invoice_no": "PC-26-0615", "date": "2026-10-07", "po": "", "vat_label": "20%",
     "lines": [["Connector housing set", "3000", "1.10", "3300.00"]], "net": "3300.00", "vat": "660.00", "total": "3960.00",
     "problem": "No purchase order number on the invoice. The matching order is PO-2026-0109, but it is not quoted, so the invoice cannot be matched."},
    # 15. Problem: the invoice bills 27 chairs, but PO-2026-0112 allows 25.
    {"file": "invoice_15.pdf", "kind": "pdf", "style": 1, "supplier": "Tannhof Büroservice GmbH", "supplier_vat": "DE125937604",
     "invoice_no": "TB-26-7745", "date": "2026-10-08", "po": "PO-2026-0112", "vat_label": "19%",
     "lines": [["Office chair, ergonomic", "27", "189.00", "5103.00"]], "net": "5103.00", "vat": "969.57", "total": "6072.57",
     "problem": "Invoice bills 27 chairs (5,103.00 net), but PO-2026-0112 allows 25 chairs (4,725.00). The invoice is 378.00 above the PO and the quantity does not match."},
]

# Work out the approval band from the total on the invoice, using the Invoice Approval rules.
def approval_band(total_text):
    # Turn the text total into a number so it can be compared.
    total = float(total_text)
    # Up to 1,500 needs only the cost centre owner.
    if total <= 1500:
        return "Up to 1,500 euro: cost centre owner"
    # 1,501 to 12,000 needs the cost centre owner and the Finance Controller.
    if total <= 12000:
        return "1,501 to 12,000 euro: cost centre owner and Finance Controller"
    # 12,001 to 60,000 also needs the Head of Department.
    if total <= 60000:
        return "12,001 to 60,000 euro: plus Head of Department"
    # Above 60,000 also needs the CFO.
    return "Above 60,000 euro: plus CFO"

# Put the invoice details, one line each, for printing on a PDF or image.
def detail_lines(inv):
    # Start with the supplier VAT number, the invoice number, and the date.
    lines = ["Supplier VAT number: " + inv["supplier_vat"], "Invoice number: " + inv["invoice_no"], "Invoice date: " + inv["date"]]
    # Add the purchase order line only when there is a PO number.
    if inv["po"]:
        lines.append("Purchase order: " + inv["po"])
    # Say who the invoice is for.
    lines.append("Bill to: Oskalyn Technik GmbH, Dresden")
    # Give back the list.
    return lines

# Draw an invoice as a PDF. The style number changes the header and table design.
def draw_pdf(inv, path):
    # Make a new PDF page of A4 size.
    pdf = canvas.Canvas(path, pagesize=A4)
    # Read the page width and height.
    width, height = A4

    # Style 1 has a coloured band across the top, with white text on it.
    if inv["style"] == 1:
        pdf.setFillColor(colors.HexColor("#1F3A5F"))
        pdf.rect(0, height - 110, width, 110, fill=1, stroke=0)
        pdf.setFillColor(colors.white)
    else:
        pdf.setFillColor(colors.black)

    # Write the supplier name at the top left, in bold.
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(40, height - 60, inv["supplier"])
    # Write the word INVOICE at the top right.
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawRightString(width - 40, height - 60, "INVOICE")

    # Go back to black text for the body of the page.
    pdf.setFillColor(colors.black)
    # Write the detail lines, starting below the header.
    pdf.setFont("Helvetica", 11)
    y = height - 150
    for line in detail_lines(inv):
        pdf.drawString(40, y, line)
        y = y - 16

    # Draw the table header.
    y = y - 20
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(40, y, "Description")
    pdf.drawRightString(340, y, "Qty")
    pdf.drawRightString(440, y, "Unit price")
    pdf.drawRightString(width - 40, y, "Line total (EUR)")
    # Draw a line under the header. Style 0 also gets a box around the table.
    pdf.line(40, y - 4, width - 40, y - 4)
    pdf.setFont("Helvetica", 10)

    # Write each line item.
    y = y - 20
    for description, quantity, unit_price, line_total in inv["lines"]:
        pdf.drawString(40, y, description)
        pdf.drawRightString(340, y, quantity)
        pdf.drawRightString(440, y, unit_price)
        pdf.drawRightString(width - 40, y, line_total)
        y = y - 18

    # Draw the totals on the right side.
    y = y - 20
    pdf.setFont("Helvetica", 11)
    pdf.drawRightString(width - 40, y, "Net: " + inv["net"])
    y = y - 16
    pdf.drawRightString(width - 40, y, "VAT " + inv["vat_label"] + ": " + inv["vat"])
    y = y - 16
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawRightString(width - 40, y, "Total: " + inv["total"])

    # Save the page to the file.
    pdf.showPage()
    pdf.save()

# Draw an invoice as a phone photo: plain text on paper, then turned, blurred, and greyed.
def draw_photo(inv, path, angle):
    # Make a white page the size of an A4 sheet at about 150 dots per inch.
    page = Image.new("RGB", (1240, 1754), "white")
    # Make a drawing tool for the page.
    draw = ImageDraw.Draw(page)
    # Load a font. The size is chosen so the text is readable.
    font = ImageFont.load_default(size=34)
    bold = ImageFont.load_default(size=44)

    # Write the supplier name and the word INVOICE at the top.
    draw.text((80, 90), inv["supplier"], font=bold, fill="black")
    draw.text((80, 170), "INVOICE", font=bold, fill="black")

    # Write the detail lines.
    y = 290
    for line in detail_lines(inv):
        draw.text((80, y), line, font=font, fill="black")
        y = y + 52

    # Write the table header and line items.
    y = y + 40
    draw.text((80, y), "Description        Qty   Unit price   Line total", font=font, fill="black")
    y = y + 60
    for description, quantity, unit_price, line_total in inv["lines"]:
        draw.text((80, y), description + "   " + quantity + "   " + unit_price + "   " + line_total, font=font, fill="black")
        y = y + 52

    # Write the totals.
    y = y + 60
    draw.text((80, y), "Net: " + inv["net"], font=font, fill="black")
    y = y + 52
    draw.text((80, y), "VAT " + inv["vat_label"] + ": " + inv["vat"], font=font, fill="black")
    y = y + 52
    draw.text((80, y), "Total: " + inv["total"], font=bold, fill="black")

    # Turn the page slightly, as if photographed at an angle. White fills the corners.
    page = page.rotate(angle, expand=True, fillcolor="white", resample=Image.BICUBIC)
    # Blur it a little, as a phone camera might.
    page = page.filter(ImageFilter.GaussianBlur(1.2))
    # Take most of the colour out, so it looks grey.
    page = ImageEnhance.Color(page).enhance(0.3)
    # Darken it a little, as a dim photo would be.
    page = ImageEnhance.Brightness(page).enhance(0.9)
    # Save as a JPEG image, which is how a phone photo is usually stored.
    page.save(path, "JPEG", quality=70)

# Make the output folders.
os.makedirs(INVOICE_DIR, exist_ok=True)

# Write the purchase order list.
with open(PO_PATH, "w", newline="", encoding="utf-8") as po_file:
    writer = csv.writer(po_file)
    writer.writerow(["po_number", "supplier_name", "supplier_vat", "item_description", "quantity", "unit_price", "net_total", "order_date"])
    writer.writerows(PURCHASE_ORDERS)

# Make each invoice file, and collect the answer key rows.
ground_truth_rows = []
line_rows = []
photo_count = 0
for inv in INVOICES:
    path = os.path.join(INVOICE_DIR, inv["file"])
    # Draw a PDF or a phone-style photo, depending on the invoice.
    if inv["kind"] == "pdf":
        draw_pdf(inv, path)
    else:
        # Each photo is turned by a different amount, so they do not look the same.
        angles = [3.0, -4.0, 2.5, -3.5]
        draw_photo(inv, path, angles[photo_count % len(angles)])
        photo_count = photo_count + 1

    # Work out the expected decision: approve if there is no problem, otherwise human review.
    if inv["problem"] == "":
        decision = "approve"
    else:
        decision = "human_review"

    # Add one answer key row for this invoice. Every invoice is in euros.
    ground_truth_rows.append([inv["file"], inv["supplier"], inv["supplier_vat"], inv["invoice_no"], inv["date"], inv["po"],
                              inv["net"], inv["vat"], inv["total"], CURRENCY, decision, approval_band(inv["total"]), inv["problem"]])

    # Add one row per line item, numbered from 1, for the line items answer key.
    for line_number, line in enumerate(inv["lines"], start=1):
        description, quantity, unit_price, line_total = line
        line_rows.append([inv["file"], line_number, description, quantity, unit_price, line_total])

# Write the answer key.
with open(GROUND_TRUTH_PATH, "w", newline="", encoding="utf-8") as truth_file:
    writer = csv.writer(truth_file)
    writer.writerow(["file_name", "supplier", "supplier_vat_number", "invoice_number", "invoice_date", "po_number", "net_amount", "vat_amount", "total",
                     "currency", "expected_decision", "approval_band", "review_reason"])
    writer.writerows(ground_truth_rows)

# Write the line items answer key, one row per line item.
with open(LINES_PATH, "w", newline="", encoding="utf-8") as lines_file:
    writer = csv.writer(lines_file)
    writer.writerow(["invoice_file", "line_number", "description", "quantity", "unit_price", "line_total"])
    writer.writerows(line_rows)

# Print a short summary.
print("Purchase orders written:", len(PURCHASE_ORDERS))
print("Invoices written:", len(INVOICES))
print("Photo-style invoices:", photo_count)
print("Expected approve:", sum(1 for row in ground_truth_rows if row[10] == "approve"))
print("Expected human review:", sum(1 for row in ground_truth_rows if row[10] == "human_review"))
