# 02_whole_handbook.py
# Goal: ask all 20 golden-set questions with the WHOLE handbook included in the prompt.
# This is the "just put everything in" approach: no search, no chunking, every document every time.
# It shows how well the model can use the documents when it has all of them.
# We only collect the answers here. Grading correctness comes in a later step.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal cannot show some characters the model may write, such as "€" or "—".
import sys

# Tell the terminal to print in UTF-8, which can show every character the model sends.
# Why: same fix as the earlier scripts; the alternative is replacing unknown characters with "?".
sys.stdout.reconfigure(encoding="utf-8")

# Load the built-in CSV tool for reading the golden set and writing results.
# Why: the golden set and the results are both CSV files.
import csv

# Load the built-in tool for file names, used to build the results file name from the question file name.
import os

# Load the built-in tool that finds files matching a pattern, such as every .md file in docs/.
# Why: we need all 18 handbook documents without typing each file name.
import glob

# Load the tool that reads secret values from the .env file.
# Why: keeps the API key out of the code, same as the earlier scripts.
from dotenv import load_dotenv

# Load the official Mistral client library.
# Why: same library as the earlier scripts, so the setup is the same.
from mistralai.client import Mistral

# Read MISTRAL_API_KEY from the .env file into the environment.
# Why: the client below needs the key before it can make any call.
load_dotenv()

# Create the client. It reads the key from the environment that load_dotenv() filled.
# Why: one client is enough for all 20 calls.
client = Mistral()

# Name of the model. "-latest" means Mistral's current small model.
# Why small: the cheapest model that does the job, as CLAUDE.md asks.
MODEL_NAME = "mistral-small-latest"

# Prices per 1 million tokens, in US dollars.
# Source: Mistral's pricing page, https://docs.mistral.ai/inference/pricing (same source as 01-llm-lab).
# Caveat: the page does not name the alias; this is the closest match we found.
INPUT_PRICE_PER_MILLION = 0.15
OUTPUT_PRICE_PER_MILLION = 0.60

# The question file to use. Pass a different file as an option, for example:
#   python scenarios/02_whole_handbook.py eval/golden_set_hard.csv
# Why: lets the same script run on the easy set and the hard set without copying the script.
# If no option is given, the default is the original golden set.
GOLDEN_SET_PATH = sys.argv[1] if len(sys.argv) > 1 else "eval/golden_set.csv"

# Name of the results file, made from the question file name.
# Why: golden_set.csv gives results_whole_handbook.csv, and golden_set_hard.csv gives results_whole_handbook_hard.csv.
RESULTS_PATH = "eval/" + os.path.basename(GOLDEN_SET_PATH).replace("golden_set", "results_whole_handbook")

# Folder of handbook documents.
DOCS_PATTERN = "docs/*.md"

# Limit on how long each answer can be.
# Why: same 500-token limit as scenario 1, so the two runs can be compared.
MAX_ANSWER_TOKENS = 500

# Short-answer note added to the end of each question, same as scenario 1.
# Why: keeps the answers short and comparable; the document citation is still asked for in the system prompt.
SHORT_ANSWER_NOTE = " Answer in one or two short sentences."

# The system prompt, exactly as the project asks for it.
# Why: this tells the model to stay inside the documents and to say so when the answer is missing.
SYSTEM_INSTRUCTION = (
    "Answer using only the documents provided below. "
    "If the answer isn't in the documents, say so clearly. "
    "Cite which document you used."
)

# Find all 18 handbook files, in alphabetical order so the block is the same every run.
# Why: sorting makes the prompt identical each time, so results can be compared fairly.
doc_paths = sorted(glob.glob(DOCS_PATTERN))

# Build one block of text containing every document.
# Each document gets a header with its file name, so the model can name the document it used.
handbook_parts = []
for doc_path in doc_paths:
    # Read the whole document as text.
    with open(doc_path, encoding="utf-8") as doc_file:
        doc_text = doc_file.read()
    # Add a header line with the file name, then the document text.
    handbook_parts.append("=== FILE: " + doc_path.replace("docs\\", "").replace("docs/", "") + " ===\n" + doc_text)

# Join all the documents into one long text, with a blank line between each.
handbook_text = "\n\n".join(handbook_parts)

# The system message: the instruction, then the whole handbook.
# Why: the model reads this first, so it knows the rules and has every document before the question.
SYSTEM_MESSAGE = SYSTEM_INSTRUCTION + "\n\nDocuments:\n\n" + handbook_text

# Read every row of the golden set into a list.
rows = []
with open(GOLDEN_SET_PATH, newline="", encoding="utf-8") as golden_file:
    reader = csv.DictReader(golden_file)
    for row in reader:
        rows.append(row)

# Start the running totals at zero.
total_input_tokens = 0
total_output_tokens = 0
total_cost = 0.0

# Start the list that will hold one result row per question.
results = []

# Go through each question, one at a time.
for row in rows:
    # Pull out the id and the question text from this row.
    question_id = row["id"]
    question = row["question"]

    # Send the system message (instruction plus whole handbook) and the question with the short-answer note.
    # Why: every call gets the same handbook, so only the question changes between calls.
    response = client.chat.complete(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_MESSAGE},
            {"role": "user", "content": question + SHORT_ANSWER_NOTE},
        ],
        temperature=0,
        max_tokens=MAX_ANSWER_TOKENS,
    )

    # Pull the answer text out of the reply.
    answer = response.choices[0].message.content

    # Read how many tokens were sent (input) and produced (output).
    # Why: input tokens will be large here, because the whole handbook is sent with every question.
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens

    # Work out the cost of this one call.
    input_cost = input_tokens / 1_000_000 * INPUT_PRICE_PER_MILLION
    output_cost = output_tokens / 1_000_000 * OUTPUT_PRICE_PER_MILLION
    cost = input_cost + output_cost

    # Add this call's numbers to the running totals.
    total_input_tokens = total_input_tokens + input_tokens
    total_output_tokens = total_output_tokens + output_tokens
    total_cost = total_cost + cost

    # Print the results for this question, in the same format as scenario 1.
    print(f"[{question_id}] {question}")
    print("Answer:", answer)
    print("Input tokens:", input_tokens, "| Output tokens:", output_tokens)
    print(f"Cost: ${cost:.8f}")
    print()

    # Save this question's results, with the same columns as scenario 1.
    results.append({
        "id": question_id,
        "question": question,
        "model_answer": answer,
        "expected_answer": row["expected_answer"],
        "source_doc": row["source_doc"],
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost": f"{cost:.8f}",
    })

# Write all results to the output CSV file, with the same columns as scenario 1.
with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as results_file:
    columns = ["id", "question", "model_answer", "expected_answer", "source_doc", "input_tokens", "output_tokens", "cost"]
    writer = csv.DictWriter(results_file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(results)

# Print the totals across all 20 calls.
print("=== Totals across all calls ===")
print("Documents included:", len(doc_paths))
print("Questions:", len(rows))
print("Total input tokens:", total_input_tokens)
print("Total output tokens:", total_output_tokens)
print("Total tokens:", total_input_tokens + total_output_tokens)
print(f"Total cost: ${total_cost:.8f}")
print("Results saved to:", RESULTS_PATH)
