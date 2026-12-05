# 02_extract.py
# Goal: read each OCR text and ask the model to fill in the invoice fields as JSON.
# Step 2 of the invoice pipeline. Then compare every field, and every line item, with the answer key and print the results.
# Each result is saved to output/extracted/<invoice name>.json.

# Load the built-in tool for file paths and folders.
import os

# Load the built-in tool for reading and writing JSON.
# Why: the model's answer is JSON, so we can save it and read it back exactly.
import json

# Load the built-in CSV tool, used to read the answer keys.
import csv

# Load the built-in tool for printing in UTF-8 on Windows.
import sys
sys.stdout.reconfigure(encoding="utf-8")

# Load python-dotenv, which reads the API key from the .env file.
# Why: the key stays out of the code, same as the earlier steps.
from dotenv import load_dotenv

# Load the Mistral client, the official package for all Mistral API calls.
from mistralai.client import Mistral

# Read the .env file, so MISTRAL_API_KEY is available.
load_dotenv()

# Create the Mistral client. It reads the key from the environment.
client = Mistral()

# The model that does the extraction. "-latest" is Mistral's current small model.
# Why small: CLAUDE.md asks for the cheapest model that does the job.
MODEL_NAME = "mistral-small-latest"

# Prices in US dollars per million tokens, for the cost estimate.
# Why: these are the same mistral-small prices used in project 1. Not re-checked for this step.
INPUT_PRICE_PER_MILLION = 0.15
OUTPUT_PRICE_PER_MILLION = 0.60

# Limit on how long each answer can be. Line items make the answer longer than project 1's.
# Why: an invoice with a few lines fits easily, so 1000 tokens is enough and keeps the cost low.
MAX_ANSWER_TOKENS = 1000

# The folder that holds this script, so paths work no matter where you run it from.
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Folder with the OCR text files from step 1.
OCR_DIR = os.path.join(PROJECT_DIR, "output", "ocr")
# Folder where the extracted JSON is saved.
EXTRACTED_DIR = os.path.join(PROJECT_DIR, "output", "extracted")
# The answer key for the invoice fields.
GROUND_TRUTH_PATH = os.path.join(PROJECT_DIR, "data", "ground_truth.csv")
# The answer key for the line items, one row per line.
LINES_TRUTH_PATH = os.path.join(PROJECT_DIR, "data", "ground_truth_lines.csv")

# Make the output folder if it does not exist yet.
os.makedirs(EXTRACTED_DIR, exist_ok=True)

# The instruction sent with every invoice. It sets the rules the model must follow.
# Why these rules: the test checks what is printed, so the model must copy, not correct or guess.
SYSTEM_PROMPT = """You extract fields from an invoice's OCR text and return only a JSON object.

Use exactly these keys:
supplier_name, supplier_vat_number, invoice_number, invoice_date, po_number,
net_amount, vat_amount, total_amount, currency, line_items.

Each line_items entry has: description, quantity, unit_price, line_total.

Rules:
1. Copy values exactly as written on the invoice. Do not fix or recalculate anything, even if the numbers look wrong.
2. If a field is not on the invoice, return null. Never guess.
3. invoice_date must be written as YYYY-MM-DD.
4. Amounts (net_amount, vat_amount, total_amount, unit_price, line_total) and quantity must be numbers, not text. Do not add currency symbols.
5. Return only the JSON object, with no other text."""

# Running totals for the token and cost summary.
total_input_tokens = 0
total_output_tokens = 0

# Build a list of the OCR files to process, in name order so the output is the same every run.
ocr_files = sorted(name for name in os.listdir(OCR_DIR) if name.endswith(".md"))

# Go through each OCR file.
for ocr_name in ocr_files:
    # Work out the invoice name without the .md part, for example invoice_01.
    invoice_name = os.path.splitext(ocr_name)[0]

    # Read the OCR text of this invoice.
    with open(os.path.join(OCR_DIR, ocr_name), encoding="utf-8") as ocr_file:
        ocr_text = ocr_file.read()

    # Ask the model for the fields, with JSON mode turned on so the answer is valid JSON.
    response = client.chat.complete(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "OCR text of the invoice:\n\n" + ocr_text},
        ],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=MAX_ANSWER_TOKENS,
    )

    # Read the answer text and turn it into a Python dictionary.
    extracted = json.loads(response.choices[0].message.content)

    # Save the extracted fields to output/extracted/<invoice name>.json.
    output_path = os.path.join(EXTRACTED_DIR, invoice_name + ".json")
    with open(output_path, "w", encoding="utf-8") as output_file:
        json.dump(extracted, output_file, indent=2, ensure_ascii=False)

    # Add this call's token counts to the running totals.
    total_input_tokens = total_input_tokens + response.usage.prompt_tokens
    total_output_tokens = total_output_tokens + response.usage.completion_tokens
    print("Extracted", invoice_name)

# Work out the total cost from the token totals and the prices.
total_cost = total_input_tokens / 1000000 * INPUT_PRICE_PER_MILLION + total_output_tokens / 1000000 * OUTPUT_PRICE_PER_MILLION

# Read the invoice answer key into a dictionary keyed by invoice name, so we can find each row.
truth_rows = {}
with open(GROUND_TRUTH_PATH, newline="", encoding="utf-8") as truth_file:
    for row in csv.DictReader(truth_file):
        truth_rows[os.path.splitext(row["file_name"])[0]] = row

# Read the line items answer key into a dictionary keyed by invoice name. Each value is the list of that invoice's lines, in order.
lines_by_invoice = {}
with open(LINES_TRUTH_PATH, newline="", encoding="utf-8") as lines_file:
    for row in csv.DictReader(lines_file):
        invoice_name = os.path.splitext(row["invoice_file"])[0]
        # Start a list for this invoice the first time we see it, then add this line to it.
        lines_by_invoice.setdefault(invoice_name, []).append(row)

# The invoice fields to compare: the name in our JSON, the column in the answer key, and whether it is a number.
COMPARE_FIELDS = [
    ("supplier_name", "supplier", False),
    ("supplier_vat_number", "supplier_vat_number", False),
    ("invoice_number", "invoice_number", False),
    ("invoice_date", "invoice_date", False),
    ("po_number", "po_number", False),
    ("net_amount", "net_amount", True),
    ("vat_amount", "vat_amount", True),
    ("total_amount", "total", True),
    ("currency", "currency", False),
]

# The line item fields to compare: the name in our JSON, the column in the line items key, and whether it is a number.
LINE_FIELDS = [
    ("description", "description", False),
    ("quantity", "quantity", True),
    ("unit_price", "unit_price", True),
    ("line_total", "line_total", True),
]

# Every score we report: each invoice field, the number of lines, and each line field.
# Why one list: the counts and the printout use the same names, so nothing gets missed.
SCORE_KEYS = [name for name, _, _ in COMPARE_FIELDS] + ["line_count"] + ["line " + name for name, _, _ in LINE_FIELDS]

# Count how many invoices or lines match and how many were checked, for each score.
correct_counts = {}
checked_counts = {}
for key in SCORE_KEYS:
    correct_counts[key] = 0
    checked_counts[key] = 0

# Collect every mismatch to print at the end.
mismatches = []

# Check one value against the answer key. Returns True when they match.
def values_match(actual, expected_text, is_number):
    # An empty answer-key cell means "no value", so it is treated as None.
    expected = expected_text if expected_text != "" else None
    # Numbers are compared as numbers, so 1680 and 1680.00 count as the same.
    if is_number:
        # If either side has no value, both must have none.
        if actual is None or expected is None:
            return actual is None and expected is None
        try:
            # The difference must be under half a cent.
            return abs(float(actual) - float(expected)) < 0.005
        except (TypeError, ValueError):
            # A value that is not a number (for example text) does not match.
            return False
    # Text is compared after removing spaces at both ends.
    actual_text = None if actual is None else str(actual).strip()
    return actual_text == expected

# Compare each extracted file with its answer key rows.
for ocr_name in ocr_files:
    invoice_name = os.path.splitext(ocr_name)[0]
    # Read back the JSON we saved for this invoice.
    with open(os.path.join(EXTRACTED_DIR, invoice_name + ".json"), encoding="utf-8") as json_file:
        extracted = json.load(json_file)
    # Get the answer key row for this invoice.
    truth = truth_rows[invoice_name]

    # Check each invoice field in turn.
    for json_field, truth_column, is_number in COMPARE_FIELDS:
        # Count this invoice for this field.
        checked_counts[json_field] = checked_counts[json_field] + 1
        # Compare the model's value with the answer key.
        if values_match(extracted.get(json_field), truth[truth_column], is_number):
            correct_counts[json_field] = correct_counts[json_field] + 1
        else:
            mismatches.append((invoice_name, json_field, truth[truth_column], extracted.get(json_field)))

    # Get the line items the model returned. A null or missing list counts as no lines.
    actual_lines = extracted.get("line_items") or []
    # Get the expected lines for this invoice, in line order.
    expected_lines = lines_by_invoice.get(invoice_name, [])

    # The number of lines must match. Extra or missing lines count as a mismatch here.
    checked_counts["line_count"] = checked_counts["line_count"] + 1
    if len(actual_lines) == len(expected_lines):
        correct_counts["line_count"] = correct_counts["line_count"] + 1
    else:
        mismatches.append((invoice_name, "line_count", len(expected_lines), len(actual_lines)))

    # Score each expected line against the model's line in the same position.
    for position, expected_row in enumerate(expected_lines):
        # Use an empty dictionary if the model returned fewer lines, so every field counts as a mismatch.
        actual_line = actual_lines[position] if position < len(actual_lines) else {}
        for json_field, truth_column, is_number in LINE_FIELDS:
            # The score name for this line field, for example "line unit_price".
            score_name = "line " + json_field
            checked_counts[score_name] = checked_counts[score_name] + 1
            # Compare the model's value for this line with the answer key.
            if values_match(actual_line.get(json_field), expected_row[truth_column], is_number):
                correct_counts[score_name] = correct_counts[score_name] + 1
            else:
                # Name the mismatch by line number, so it is easy to find.
                label = "line " + str(position + 1) + " " + json_field
                mismatches.append((invoice_name, label, expected_row[truth_column], actual_line.get(json_field)))

# Print the accuracy for each score.
print()
print("Accuracy per field:")
for key in SCORE_KEYS:
    print(" ", key, correct_counts[key], "/", checked_counts[key])

# Print every mismatch with the expected and the actual value.
print()
print("Mismatches:", len(mismatches))
for invoice_name, field, expected, actual in mismatches:
    print(" ", invoice_name, field, "| expected:", expected, "| actual:", actual)

# Print the token and cost summary.
print()
print("Input tokens:", total_input_tokens)
print("Output tokens:", total_output_tokens)
print("Total tokens:", total_input_tokens + total_output_tokens)
print("Estimated cost: $", round(total_cost, 8))
