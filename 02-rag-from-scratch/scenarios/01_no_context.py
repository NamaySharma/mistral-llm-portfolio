# 01_no_context.py
# Goal: ask all 20 golden-set questions to the model with NO documents and NO system prompt.
# This is the baseline: it shows what the model answers from its own training alone.
# We only collect the answers here. Grading correctness comes in a later step.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal cannot show some characters the model may write, such as "€" or "—".
import sys

# Tell the terminal to print in UTF-8, which can show every character the model sends.
# Why: same fix as the earlier scripts; the alternative is replacing unknown characters with "?".
sys.stdout.reconfigure(encoding="utf-8")

# Load the built-in tool for reading and writing CSV files (spreadsheet-style text files).
# Why: the golden set is a CSV file, and we also write our results to a CSV file.
import csv

# Load the tool that reads secret values from the .env file.
# Why: keeps the API key out of the code, same as the scripts in 01-llm-lab.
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

# Path to the golden set we read the questions from.
# Why: this path is relative to the project folder, where we run the script from.
GOLDEN_SET_PATH = "eval/golden_set.csv"

# Path to the results file we write at the end.
# Why: saving the answers to a file lets the grading step read them later without calling the API again.
RESULTS_PATH = "eval/results_no_context.csv"

# Limit on how long each answer can be.
# Why: 500 tokens is high enough that answers are not cut off, and the short-answer note below keeps most answers well under it.
MAX_ANSWER_TOKENS = 500

# A short note added to the end of every question, asking the model to keep its answer brief.
# Why: long answers were cut off at the token limit and cost more; short answers are easier to grade.
# This note is added to the question text only. The "question" column in the results stays as written in the golden set.
SHORT_ANSWER_NOTE = " Answer in one or two short sentences."

# Read every row of the golden set into a list.
# Why: we need all 20 questions in memory before we start calling the API.
rows = []
with open(GOLDEN_SET_PATH, newline="", encoding="utf-8") as golden_file:
    # DictReader turns each row into a dictionary, so we can read columns by name.
    reader = csv.DictReader(golden_file)
    for row in reader:
        rows.append(row)

# Start the running totals at zero.
# Why: we add each call's tokens and cost to these, then print them at the end.
total_input_tokens = 0
total_output_tokens = 0
total_cost = 0.0

# Start the list that will hold one result row per question, for the output file.
results = []

# Go through each question, one at a time.
for row in rows:
    # Pull out the id and the question text from this row.
    question_id = row["id"]
    question = row["question"]

    # Send the question with the short-answer note. No system message and no documents.
    # Why: this is the baseline, so the model has nothing but its own training to answer from.
    response = client.chat.complete(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": question + SHORT_ANSWER_NOTE}],
        temperature=0,
        max_tokens=MAX_ANSWER_TOKENS,
    )

    # Pull the answer text out of the reply.
    answer = response.choices[0].message.content

    # Read how many tokens were sent (input) and produced (output).
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens

    # Work out the cost of this one call: tokens / 1,000,000 times the price, for each side.
    input_cost = input_tokens / 1_000_000 * INPUT_PRICE_PER_MILLION
    output_cost = output_tokens / 1_000_000 * OUTPUT_PRICE_PER_MILLION
    cost = input_cost + output_cost

    # Add this call's numbers to the running totals.
    total_input_tokens = total_input_tokens + input_tokens
    total_output_tokens = total_output_tokens + output_tokens
    total_cost = total_cost + cost

    # Print the results for this question so you can watch progress in the terminal.
    print(f"[{question_id}] {question}")
    print("Answer:", answer)
    print("Input tokens:", input_tokens, "| Output tokens:", output_tokens)
    print(f"Cost: ${cost:.8f}")
    print()

    # Save this question's results, with the golden-set columns, for the output file.
    # Why: the grading step will compare model_answer with expected_answer.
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

# Write all results to the output CSV file.
# Why: newline="" stops Windows from adding blank lines between rows, and utf-8 keeps "€" intact.
with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as results_file:
    # The column names, in the order you asked for.
    columns = ["id", "question", "model_answer", "expected_answer", "source_doc", "input_tokens", "output_tokens", "cost"]
    # DictWriter writes each dictionary as one row, using the column names above.
    writer = csv.DictWriter(results_file, fieldnames=columns)
    # Write the header row with the column names.
    writer.writeheader()
    # Write one row per question.
    writer.writerows(results)

# Print the totals across all 20 calls.
print("=== Totals across all calls ===")
print("Questions:", len(rows))
print("Total input tokens:", total_input_tokens)
print("Total output tokens:", total_output_tokens)
print("Total tokens:", total_input_tokens + total_output_tokens)
print(f"Total cost: ${total_cost:.8f}")
print("Results saved to:", RESULTS_PATH)
