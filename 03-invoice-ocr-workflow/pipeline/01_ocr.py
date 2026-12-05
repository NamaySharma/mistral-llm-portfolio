# 01_ocr.py
# Goal: send every invoice to Mistral's OCR model and save the text it reads.
# Step 1 of the invoice pipeline. It only gets the text. It does not pull out any fields yet.
# Each invoice's text is saved to output/ocr/<invoice name>.md, and the terminal shows the pages, time, and cost.

# Load the built-in tool for file paths and folders.
import os

# Load the built-in tool for timing each call.
import time

# Load the built-in tool for turning file bytes into text that can go in a JSON request.
# Why: the Mistral OCR call accepts a base64 data URI, so we don't need a separate upload step.
import base64

# Load python-dotenv, which reads the API key from the .env file.
# Why: the key stays out of the code. Same setup as project 1 and 2.
from dotenv import load_dotenv

# Load the Mistral client, the official package for all Mistral API calls.
from mistralai.client import Mistral

# Read the .env file, so MISTRAL_API_KEY is available as an environment variable.
load_dotenv()

# Print in UTF-8 so euro signs and special characters show correctly on Windows.
import sys
sys.stdout.reconfigure(encoding="utf-8")

# The OCR model name. "mistral-ocr-latest" is the alias in Mistral's docs.
# Why this alias: it always points to the current OCR model. Alternative not picked: a fixed version like "mistral-ocr-2512", which stays the same but may be retired.
OCR_MODEL = "mistral-ocr-latest"

# The price used for the cost estimate, in US dollars per 1,000 pages.
# Source: Mistral's OCR 3 model card ($2 per 1,000 pages). Not confirmed for the alias, so the printed model name should be checked against it.
PRICE_PER_1000_PAGES = 2.00

# Folder that holds this script, so paths work no matter where you run it from.
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Folder with the 15 invoice files.
INVOICE_DIR = os.path.join(PROJECT_DIR, "data", "invoices")
# Folder where the OCR text is saved.
OUTPUT_DIR = os.path.join(PROJECT_DIR, "output", "ocr")

# Make the output folder if it does not exist yet.
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Create the Mistral client. It reads MISTRAL_API_KEY from the environment.
client = Mistral()

# Map each file extension to the type the OCR API expects and its MIME type.
# A PDF is a "document_url". A photo is an "image_url".
FILE_TYPES = {
    ".pdf": ("document_url", "application/pdf"),
    ".jpg": ("image_url", "image/jpeg"),
}

# Running totals for the summary at the end.
total_pages = 0
total_seconds = 0.0
total_cost = 0.0
file_count = 0

# Go through the invoice files in alphabetical order, so the output is the same every run.
for file_name in sorted(os.listdir(INVOICE_DIR)):
    # Build the full path to this invoice.
    file_path = os.path.join(INVOICE_DIR, file_name)
    # Split the name into the base name and the extension, for example ("invoice_01", ".pdf").
    base_name, extension = os.path.splitext(file_name)
    # Skip any file type we do not handle, such as a note or a hidden file.
    if extension not in FILE_TYPES:
        continue

    # Look up the OCR document type and the MIME type for this extension.
    document_type, mime_type = FILE_TYPES[extension]

    # Read the whole file as bytes.
    with open(file_path, "rb") as invoice_file:
        file_bytes = invoice_file.read()
    # Turn the bytes into a base64 text string, so it can be sent inside the request.
    encoded = base64.b64encode(file_bytes).decode("utf-8")
    # Wrap the text in a data URI, which tells the API the file type and the content.
    data_uri = "data:" + mime_type + ";base64," + encoded

    # Note the start time, to measure how long the call takes.
    start = time.time()
    # Send the file to the OCR model and wait for the answer.
    response = client.ocr.process(
        model=OCR_MODEL,
        document={"type": document_type, document_type: data_uri},
    )
    # Work out how long the call took, in seconds.
    seconds = time.time() - start

    # The response has one entry per page. Count them to get the page count.
    pages = response.pages
    page_count = len(pages)
    # Join the markdown text of all pages, with a blank line between pages.
    text = "\n\n".join(page.markdown for page in pages)

    # Work out the cost of this file from its page count and the price.
    cost = page_count / 1000 * PRICE_PER_1000_PAGES

    # Save the text to output/ocr/<invoice name>.md.
    output_path = os.path.join(OUTPUT_DIR, base_name + ".md")
    with open(output_path, "w", encoding="utf-8") as output_file:
        output_file.write(text)

    # Print one line of results for this file, including which model actually ran.
    print(file_name, "| model:", response.model, "| pages:", page_count, "| time:", round(seconds, 2), "s | cost: $", round(cost, 6))

    # Add this file to the running totals.
    total_pages = total_pages + page_count
    total_seconds = total_seconds + seconds
    total_cost = total_cost + cost
    file_count = file_count + 1

# Print the totals after all files are done.
print()
print("Files processed:", file_count)
print("Total pages:", total_pages)
print("Total time:", round(total_seconds, 2), "s")
print("Total estimated cost: $", round(total_cost, 6))
