# 03_check_and_route.py
# Goal: check each extracted invoice against plain rules, then approve it or send it to a human.
# Step 3 of the invoice pipeline. No AI is used here. Every decision comes from the rules below,
# so the same invoice always gets the same answer, and every answer can be explained.
# Output: output/decisions.csv. Then the script grades the decisions against data/ground_truth.csv.

# Load the built-in tool for file paths and folders.
import os

# Load the built-in tool for reading JSON files.
import json

# Load the built-in CSV tool, used to read the purchase orders, the answer key and to write the decisions.
import csv

# Load the built-in tool for printing in UTF-8 on Windows.
import sys
sys.stdout.reconfigure(encoding="utf-8")

# The folder that holds this script, so paths work no matter where you run it from.
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Folder with the extracted JSON from step 2.
EXTRACTED_DIR = os.path.join(PROJECT_DIR, "output", "extracted")
# The purchase order list.
PO_PATH = os.path.join(PROJECT_DIR, "data", "purchase_orders.csv")
# The answer key, used only for grading at the end.
GROUND_TRUTH_PATH = os.path.join(PROJECT_DIR, "data", "ground_truth.csv")
# Where the decisions are saved.
DECISIONS_PATH = os.path.join(PROJECT_DIR, "output", "decisions.csv")

# Price tolerance from the invoice approval policy: prices may differ by up to 2 percent or 25 euro, whichever is lower.
# Why both numbers: the policy gives both, and "whichever is lower" is applied per unit price.
PRICE_TOLERANCE_PERCENT = 0.02
PRICE_TOLERANCE_EURO = 25.0

# VAT rate for each country, read from the first two letters of the supplier VAT number.
# Why: the policy does not state VAT rates. These are the standard national rates for Germany and France.
# This is an assumption from outside the handbook and should be confirmed by Finance.
VAT_RATES = {"DE": 0.19, "FR": 0.20}

# Allowed difference for amounts that should match exactly, such as VAT, to allow for rounding to the cent.
# Why: half a cent is the smallest difference that is not a rounding issue.
ROUNDING_TOLERANCE = 0.005

# The approval band for a gross amount, from the invoice approval policy, section 4.
def approval_band(gross):
    # Up to 1,500 needs only the cost centre owner.
    if gross <= 1500:
        return "Up to 1,500 euro: cost centre owner"
    # 1,501 to 12,000 needs the cost centre owner and the Finance Controller.
    if gross <= 12000:
        return "1,501 to 12,000 euro: cost centre owner and Finance Controller"
    # 12,001 to 60,000 also needs the Head of Department.
    if gross <= 60000:
        return "12,001 to 60,000 euro: cost centre owner, Finance Controller and Head of Department"
    # Above 60,000 also needs the Chief Financial Officer.
    return "Above 60,000 euro: all of the above plus Chief Financial Officer"

# Read the purchase orders into a dictionary keyed by PO number, so each PO can be found directly.
purchase_orders = {}
with open(PO_PATH, newline="", encoding="utf-8") as po_file:
    for row in csv.DictReader(po_file):
        purchase_orders[row["po_number"]] = row

# Check one invoice against all the rules. Returns a list of failed checks, each as "code: explanation".
# An empty list means every check passed.
def check_invoice(inv, seen_keys):
    # Collect the failed checks here.
    failures = []

    # Read the amounts as numbers, so they can be added and compared.
    net = float(inv["net_amount"]) if inv["net_amount"] is not None else None
    vat = float(inv["vat_amount"]) if inv["vat_amount"] is not None else None
    total = float(inv["total_amount"]) if inv["total_amount"] is not None else None

    # Required fields: the policy says an invoice must show the supplier VAT number, date, net and gross amounts.
    if inv["supplier_vat_number"] is None or inv["invoice_date"] is None or net is None or total is None:
        failures.append("required_fields: the invoice is missing the supplier VAT number, date, net or gross amount")

    # Totals: net plus VAT must equal the total printed on the invoice.
    if net is not None and vat is not None and total is not None:
        if abs(net + vat - total) > ROUNDING_TOLERANCE:
            failures.append("totals: net " + str(net) + " + VAT " + str(vat) + " = " + str(round(net + vat, 2)) + ", but the total printed is " + str(total))

    # Line totals: the line totals must add up to the net amount.
    line_sum = 0.0
    for line in inv["line_items"] or []:
        # Add up the line totals, treating a missing one as zero.
        line_sum = line_sum + float(line["line_total"] or 0)
    if net is not None and line_sum and abs(line_sum - net) > ROUNDING_TOLERANCE:
        failures.append("line_totals: the lines add up to " + str(round(line_sum, 2)) + ", but the net amount is " + str(net))

    # VAT rate: the VAT must equal the net amount times the rate for the supplier's country.
    country = (inv["supplier_vat_number"] or "")[:2]
    if country in VAT_RATES and net is not None and vat is not None:
        expected_vat = round(net * VAT_RATES[country], 2)
        if abs(vat - expected_vat) > ROUNDING_TOLERANCE:
            failures.append("vat_rate: VAT should be " + str(expected_vat) + " at " + str(int(VAT_RATES[country] * 100)) + "% for " + country + ", but the invoice shows " + str(vat))

    # Purchase order: the policy says an invoice without a valid PO is not approved.
    po_number = inv["po_number"]
    if po_number is None:
        failures.append("po_missing: no purchase order number on the invoice")
    elif po_number not in purchase_orders:
        failures.append("po_unknown: purchase order " + po_number + " is not in the purchase order list")
    else:
        # Look up the purchase order this invoice is matched against.
        po = purchase_orders[po_number]

        # Supplier name and VAT number must match the purchase order.
        if inv["supplier_name"] != po["supplier_name"] or inv["supplier_vat_number"] != po["supplier_vat"]:
            failures.append("supplier_mismatch: the supplier name or VAT number does not match " + po_number)

        # Quantity: three-way matching requires an exact match, with zero tolerance.
        # Why the total check alone is not enough: a bigger quantity at the same price is caught here too.
        for line in inv["line_items"] or []:
            if float(line["quantity"]) != float(po["quantity"]):
                failures.append("quantity: invoice bills " + str(line["quantity"]) + ", but " + po_number + " allows " + po["quantity"])

        # Unit price: must be within the lower of 2 percent or 25 euro of the PO price.
        for line in inv["line_items"] or []:
            po_price = float(po["unit_price"])
            # Work out the allowed difference for this price.
            allowed = min(po_price * PRICE_TOLERANCE_PERCENT, PRICE_TOLERANCE_EURO)
            # Compare the invoice unit price with the PO unit price.
            if abs(float(line["unit_price"]) - po_price) > allowed + ROUNDING_TOLERANCE:
                failures.append("price: unit price " + str(line["unit_price"]) + " differs from " + po_number + " price " + str(po_price) + " by more than the allowed " + str(round(allowed, 4)))

        # Total: the invoice net amount must not be above the PO total, which also excludes VAT.
        if net is not None and net > float(po["net_total"]) + ROUNDING_TOLERANCE:
            failures.append("above_po: net " + str(net) + " is above the " + po_number + " total of " + po["net_total"])

    # Duplicate: the same supplier and invoice number already seen in an earlier invoice.
    key = (inv["supplier_name"], inv["invoice_number"])
    if key in seen_keys:
        failures.append("duplicate: same supplier and invoice number as an earlier invoice (" + inv["invoice_number"] + ")")

    # Give back the failed checks.
    return failures

# Go through the extracted invoices in name order, so the first copy of a duplicate is the one that is kept.
extracted_files = sorted(name for name in os.listdir(EXTRACTED_DIR) if name.endswith(".json"))

# Keys (supplier and invoice number) already seen, for the duplicate check.
seen_keys = set()

# One row per invoice, written to decisions.csv at the end.
decision_rows = []

# Check each invoice.
for json_name in extracted_files:
    # Read the extracted fields for this invoice.
    with open(os.path.join(EXTRACTED_DIR, json_name), encoding="utf-8") as json_file:
        inv = json.load(json_file)

    # Run every check on this invoice.
    failures = check_invoice(inv, seen_keys)

    # Remember this invoice's supplier and number, so later copies are caught as duplicates.
    seen_keys.add((inv["supplier_name"], inv["invoice_number"]))

    # Decide: approve only when every check passes, otherwise send it to a human.
    if failures:
        decision = "human_review"
        band = ""
    else:
        decision = "approve"
        # The approval band comes from the gross amount, including VAT.
        band = approval_band(float(inv["total_amount"]))

    # Work out the original invoice file name, which is a PDF or a JPG with the same base name.
    base_name = os.path.splitext(json_name)[0]
    if os.path.exists(os.path.join(PROJECT_DIR, "data", "invoices", base_name + ".pdf")):
        file_name = base_name + ".pdf"
    else:
        file_name = base_name + ".jpg"

    # Add one row for this invoice. The reasons are joined with "; ", so every failed check is listed.
    decision_rows.append([file_name, inv["supplier_name"], inv["invoice_number"], inv["total_amount"], decision, band, "; ".join(failures)])

# Make sure the output folder exists, then write the decisions.
os.makedirs(os.path.dirname(DECISIONS_PATH), exist_ok=True)
with open(DECISIONS_PATH, "w", newline="", encoding="utf-8") as decisions_file:
    writer = csv.writer(decisions_file)
    writer.writerow(["file_name", "supplier_name", "invoice_number", "total_amount", "decision", "approval_band", "failed_checks"])
    writer.writerows(decision_rows)

# Print the routing summary, one line per invoice.
print("Routing summary:")
for row in decision_rows:
    print(" ", row[0], "|", row[1], "|", row[3], "| decision:", row[4], "| reasons:", row[6] if row[6] else "none")
print()

# --- Grading against the answer key ---

# The check codes each planted problem should trigger, written from the answer key's review reasons.
# Why a list: invoice 15 can be caught by either the quantity check or the above-PO check, and both are correct.
EXPECTED_CHECKS = {
    "invoice_09": ["totals"],
    "invoice_10": ["vat_rate"],
    "invoice_11": ["po_unknown"],
    "invoice_12": ["price"],
    "invoice_13": ["duplicate"],
    "invoice_14": ["po_missing"],
    "invoice_15": ["quantity", "above_po"],
}

# Read the answer key into a dictionary keyed by invoice name.
truth_rows = {}
with open(GROUND_TRUTH_PATH, newline="", encoding="utf-8") as truth_file:
    for row in csv.DictReader(truth_file):
        truth_rows[os.path.splitext(row["file_name"])[0]] = row

# Counts for the summary.
decision_correct = 0
band_correct = 0
band_checked = 0
reason_found = 0
reason_expected = 0
wrongly_approved = []
mismatches = []

# Compare each decision with the answer key.
for row in decision_rows:
    file_name = row[0]
    invoice_name = os.path.splitext(file_name)[0]
    truth = truth_rows[invoice_name]
    decision = row[4]
    failed_text = row[6]

    # Is the decision correct?
    if decision == truth["expected_decision"]:
        decision_correct = decision_correct + 1
    else:
        mismatches.append((invoice_name, truth["expected_decision"], decision, failed_text))

    # A bad invoice that was approved. This must be zero.
    if decision == "approve" and truth["expected_decision"] == "human_review":
        wrongly_approved.append(invoice_name)

    # For invoices that should be reviewed, was the planted problem found?
    if truth["expected_decision"] == "human_review":
        reason_expected = reason_expected + 1
        # Check whether any expected check code appears in the failed checks.
        codes_found = [code for code in EXPECTED_CHECKS[invoice_name] if (code + ":") in failed_text]
        if codes_found:
            reason_found = reason_found + 1
        else:
            mismatches.append((invoice_name, "right reason", EXPECTED_CHECKS[invoice_name], failed_text))

    # For invoices that were approved, does the approval band match the answer key?
    if decision == "approve":
        band_checked = band_checked + 1
        # Compare only the amount range, the part before the colon. The answer key and this script word the approvers differently.
        if row[5].split(":")[0] == truth["approval_band"].split(":")[0]:
            band_correct = band_correct + 1
        else:
            mismatches.append((invoice_name, "approval band", truth["approval_band"], row[5]))

# Print the grading summary.
total_invoices = len(decision_rows)
print("Grading against ground_truth.csv")
print("  Decision accuracy:", decision_correct, "/", total_invoices)
print("  Right reason found for bad invoices:", reason_found, "/", reason_expected)
print("  Approval band correct for approved invoices:", band_correct, "/", band_checked)
print("  BAD INVOICES WRONGLY APPROVED:", len(wrongly_approved), "(must be 0)")
if wrongly_approved:
    print("  Wrongly approved:", ", ".join(wrongly_approved))
print()

# Print every mismatch so it can be seen.
print("Mismatches:", len(mismatches))
for invoice_name, expected, actual, detail in mismatches:
    print(" ", invoice_name, "| expected:", expected, "| actual:", actual, "| detail:", detail)
