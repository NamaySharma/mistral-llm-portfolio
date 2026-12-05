# 03_rag.py
# Goal: answer each golden-set question using only the 3 handbook chunks that are closest in meaning
# to the question. This is retrieval-augmented generation (RAG): search first, then answer from what was found.
# We only collect the answers and retrieval results here. Grading comes in a later step.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal cannot show some characters, such as "€" or "—". Printing in UTF-8 avoids a crash.
import sys

# Tell the terminal to print in UTF-8.
# Why: same fix as the earlier scripts.
sys.stdout.reconfigure(encoding="utf-8")

# Load the built-in CSV tool for reading the golden set and writing results.
import csv

# Load the built-in tool for reading and writing JSON, used to load the chunks.
import json

# Load the built-in tool for file names, used to build the results file name from the question file name.
import os

# Load the tool that reads secret values from the .env file.
# Why: keeps the API key out of the code, same as the earlier scripts.
from dotenv import load_dotenv

# Load the official Mistral client library.
from mistralai.client import Mistral

# Read MISTRAL_API_KEY from the .env file into the environment.
load_dotenv()

# Create the client. It reads the key from the environment that load_dotenv() filled.
client = Mistral()

# Name of the chat model that writes the answer.
# Why small: the cheapest model that does the job, as CLAUDE.md asks.
MODEL_NAME = "mistral-small-latest"

# Name of the embedding model. It must be the same model that made the chunk vectors.
# Why: vectors from different models are not comparable, so the question must use the same one.
EMBED_MODEL = "mistral-embed"

# Prices per 1 million tokens, in US dollars.
# Source: Mistral's pricing page, https://docs.mistral.ai/inference/pricing.
# Chat: "Mistral Small 4" row, $0.15 input and $0.60 output (closest match to mistral-small-latest).
# Embedding: "Mistral Embed" row, $0.10 input.
CHAT_INPUT_PRICE = 0.15
CHAT_OUTPUT_PRICE = 0.60
EMBED_PRICE = 0.10

# How many chunks to send to the model for each question.
# Why 3: enough to cover a multi-document answer, small enough to keep the prompt short.
TOP_K = 3

# Path to the chunks made by rag/chunk_and_embed.py.
CHUNKS_PATH = "rag/chunks.json"

# The question file to use. Pass a different file as an option, for example:
#   python scenarios/03_rag.py eval/golden_set_hard.csv
# If no option is given, the default is the original golden set.
GOLDEN_SET_PATH = sys.argv[1] if len(sys.argv) > 1 else "eval/golden_set.csv"

# Name of the results file, made from the question file name.
# Why: golden_set.csv gives results_rag.csv, and golden_set_hard.csv gives results_rag_hard.csv.
RESULTS_PATH = "eval/" + os.path.basename(GOLDEN_SET_PATH).replace("golden_set", "results_rag")

# Limit on how long each answer can be.
MAX_ANSWER_TOKENS = 500

# Short-answer note added to each question, same as scenarios 1 and 2.
SHORT_ANSWER_NOTE = " Answer in one or two short sentences."

# The system prompt, exactly as the project asks for it. Same text as scenario 2.
SYSTEM_INSTRUCTION = (
    "Answer using only the documents provided below. "
    "If the answer isn't in the documents, say so clearly. "
    "Cite which document you used."
)

# Measure how similar two vectors are, using cosine similarity.
# Idea: each vector is an arrow. Two arrows that point the same way have a similarity close to 1.
# Arrows at right angles score 0, and opposite arrows score close to -1.
def cosine_similarity(vector_a, vector_b):
    # Multiply each pair of matching numbers and add them up. This is the "dot product".
    # Why: it is large when the two vectors point in similar directions.
    dot_product = 0.0
    for number_a, number_b in zip(vector_a, vector_b):
        dot_product = dot_product + number_a * number_b

    # Find the length of vector A: square each number, add them, then take the square root.
    length_a = 0.0
    for number_a in vector_a:
        length_a = length_a + number_a * number_a
    length_a = length_a ** 0.5

    # Find the length of vector B the same way.
    length_b = 0.0
    for number_b in vector_b:
        length_b = length_b + number_b * number_b
    length_b = length_b ** 0.5

    # Divide the dot product by both lengths. Dividing by the lengths ignores how big the vectors are,
    # so only their direction matters.
    return dot_product / (length_a * length_b)

# Load all the chunks, with their vectors, from the file made by chunk_and_embed.py.
with open(CHUNKS_PATH, encoding="utf-8") as chunks_file:
    chunks = json.load(chunks_file)

# Load the golden set questions.
rows = []
with open(GOLDEN_SET_PATH, newline="", encoding="utf-8") as golden_file:
    for row in csv.DictReader(golden_file):
        rows.append(row)

# Running totals.
total_input_tokens = 0
total_output_tokens = 0
total_cost = 0.0

# One result row per question, for the output file.
results = []

# Go through each question.
for row in rows:
    question_id = row["id"]
    question = row["question"]

    # Turn the question into a vector, using the same embedding model as the chunks.
    embed_response = client.embeddings.create(
        model=EMBED_MODEL,
        inputs=[question],
    )
    question_vector = embed_response.data[0].embedding
    embed_tokens = embed_response.usage.prompt_tokens
    embed_cost = embed_tokens / 1_000_000 * EMBED_PRICE

    # Score every chunk by how similar it is to the question.
    scored = []
    for chunk in chunks:
        score = cosine_similarity(question_vector, chunk["embedding"])
        scored.append((score, chunk))

    # Sort from most similar to least similar, and keep the top 3.
    scored.sort(key=lambda pair: pair[0], reverse=True)
    top_chunks = [pair[1] for pair in scored[:TOP_K]]

    # Build the document text for the prompt, with a header for each chunk so the model can cite it.
    document_parts = []
    for chunk in top_chunks:
        header = "=== FILE: " + chunk["source_document"] + " (chunk " + chunk["chunk_id"] + ") ==="
        document_parts.append(header + "\n" + chunk["chunk_text"])
    system_message = SYSTEM_INSTRUCTION + "\n\nDocuments:\n\n" + "\n\n".join(document_parts)

    # Send the system message (instruction plus the 3 chunks) and the question with the short-answer note.
    chat_response = client.chat.complete(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": question + SHORT_ANSWER_NOTE},
        ],
        temperature=0,
        max_tokens=MAX_ANSWER_TOKENS,
    )
    answer = chat_response.choices[0].message.content
    input_tokens = chat_response.usage.prompt_tokens
    output_tokens = chat_response.usage.completion_tokens

    # Cost of this question: the chat call plus the embedding of the question.
    chat_cost = input_tokens / 1_000_000 * CHAT_INPUT_PRICE + output_tokens / 1_000_000 * CHAT_OUTPUT_PRICE
    cost = chat_cost + embed_cost

    total_input_tokens = total_input_tokens + input_tokens
    total_output_tokens = total_output_tokens + output_tokens
    total_cost = total_cost + cost

    # The chunk ids that were retrieved, and the source documents they came from.
    chunk_ids = [chunk["chunk_id"] for chunk in top_chunks]
    retrieved_docs = [chunk["source_document"] for chunk in top_chunks]

    # Was every expected source document among the retrieved chunks?
    # The overlap and multi-doc questions list two documents separated by "; ".
    # Not-in-docs questions have no expected document, so the check does not apply.
    expected_docs = [doc.strip() for doc in row["source_doc"].split(";") if doc.strip()]
    if not expected_docs:
        right_doc = "n/a"
    elif all(doc in retrieved_docs for doc in expected_docs):
        right_doc = "yes"
    else:
        right_doc = "no"

    # Print the results for this question.
    print(f"[{question_id}] {question}")
    print("Retrieved:", "; ".join(chunk_ids))
    print("Right document retrieved:", right_doc)
    print("Answer:", answer)
    print("Input tokens:", input_tokens, "| Output tokens:", output_tokens)
    print(f"Cost: ${cost:.8f}")
    print()

    results.append({
        "id": question_id,
        "question": question,
        "model_answer": answer,
        "expected_answer": row["expected_answer"],
        "source_doc": row["source_doc"],
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost": f"{cost:.8f}",
        "retrieved_chunks": "; ".join(chunk_ids),
        "right_doc_retrieved": right_doc,
    })

# Write all results to the output CSV file.
with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as results_file:
    columns = ["id", "question", "model_answer", "expected_answer", "source_doc", "input_tokens", "output_tokens", "cost", "retrieved_chunks", "right_doc_retrieved"]
    writer = csv.DictWriter(results_file, fieldnames=columns)
    writer.writeheader()
    writer.writerows(results)

# Print the totals.
print("=== Totals across all calls ===")
print("Questions:", len(rows))
print("Total input tokens:", total_input_tokens)
print("Total output tokens:", total_output_tokens)
print("Total tokens:", total_input_tokens + total_output_tokens)
print(f"Total cost (chat + question embeddings): ${total_cost:.8f}")
print("Results saved to:", RESULTS_PATH)
