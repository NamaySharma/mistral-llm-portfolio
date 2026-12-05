# chunk_and_embed.py
# Goal: split every handbook document into small chunks, turn each chunk into a vector
# (a list of numbers that represents its meaning), and save everything to rag/chunks.json.
# Later steps will search these vectors to find the chunks that match a question.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal cannot show some characters, such as "€" or "—". Printing in UTF-8 avoids a crash.
import sys

# Tell the terminal to print in UTF-8.
# Why: same fix as the earlier scripts.
sys.stdout.reconfigure(encoding="utf-8")

# Load the tool that finds files matching a pattern, such as every .md file in docs/.
# Why: we need all 18 handbook documents without typing each name.
import glob

# Load the tool that splits text into sentences using patterns.
# Why: long paragraphs must be broken at sentence ends, never in the middle of a sentence.
import re

# Load the tool for reading and writing JSON files.
# Why: chunks.json is a JSON file, so the next steps can read it easily.
import json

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
# Why: one client is enough for every embedding call.
client = Mistral()

# Name of the embedding model. mistral-embed turns text into a vector.
# Why this model: it is Mistral's general-purpose embedding model, and the same model is used for the questions later.
EMBED_MODEL = "mistral-embed"

# Price per 1 million input tokens, in US dollars.
# Source: Mistral's pricing page, https://docs.mistral.ai/inference/pricing, row "Mistral Embed": $0.10 input.
EMBED_PRICE_PER_MILLION = 0.10

# Target size of a chunk, in words.
# Why: about 200 words is small enough to match one topic, and large enough to hold a full rule.
TARGET_WORDS = 200

# Paths relative to the project folder, where we run the script from.
DOCS_PATTERN = "docs/*.md"
OUTPUT_PATH = "rag/chunks.json"

# Split one document's text into chunks of roughly TARGET_WORDS words.
# Why: we keep whole paragraphs together, and only break long paragraphs at sentence ends.
def split_into_chunks(text, max_words):
    # Cut the text into paragraphs. A paragraph ends with a blank line.
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

    # Make a list of pieces that are each small enough to fit in one chunk.
    pieces = []
    # Go through each paragraph.
    for paragraph in paragraphs:
        # If the paragraph is short enough, keep it whole.
        if len(paragraph.split()) <= max_words:
            pieces.append(paragraph)
        # Otherwise break it into sentences, so no sentence is cut in half.
        else:
            # Split after each full stop, question mark, or exclamation mark followed by a space.
            sentences = re.split(r"(?<=[.!?])\s+", paragraph)
            # Add each sentence as its own piece.
            pieces.extend(sentences)

    # The chunks we will build, and the chunk we are currently filling.
    chunks = []
    current_pieces = []
    current_words = 0

    # Go through each piece and add it to the current chunk.
    for piece in pieces:
        # Count the words in this piece.
        piece_words = len(piece.split())
        # If adding this piece would go over the target, close the current chunk first.
        if current_pieces and current_words + piece_words > max_words:
            # Join the pieces of the finished chunk with a blank line between them, and save it.
            chunks.append("\n\n".join(current_pieces))
            # Start a new empty chunk.
            current_pieces = []
            current_words = 0
        # Add this piece to the current chunk and update its word count.
        current_pieces.append(piece)
        current_words = current_words + piece_words

    # Save the last chunk, if any pieces are left.
    if current_pieces:
        chunks.append("\n\n".join(current_pieces))

    # Give back the list of chunk texts.
    return chunks

# Find all handbook documents, in alphabetical order so the output is the same every run.
doc_paths = sorted(glob.glob(DOCS_PATTERN))

# The list that will hold every chunk entry for the JSON file.
all_chunks = []

# Running totals for tokens and cost across all embedding calls.
total_tokens = 0
total_cost = 0.0

# Go through each document.
for doc_path in doc_paths:
    # Read the whole document as text.
    with open(doc_path, encoding="utf-8") as doc_file:
        doc_text = doc_file.read()

    # The file name without the folder and extension, such as "travel-policy".
    # Why: it makes a readable chunk id, and the source document is saved with each chunk.
    doc_name = doc_path.replace("docs\\", "").replace("docs/", "").replace(".md", "")

    # Split this document into chunks.
    chunk_texts = split_into_chunks(doc_text, TARGET_WORDS)

    # Go through each chunk of this document, numbered from 1.
    for number, chunk_text in enumerate(chunk_texts, start=1):
        # Build a readable id such as "travel-policy-01".
        chunk_id = doc_name + "-" + str(number).zfill(2)

        # Send the chunk text to the embedding model, and get back its vector.
        # Why: the vector captures the meaning of the chunk, so similar questions can find it later.
        response = client.embeddings.create(
            model=EMBED_MODEL,
            inputs=[chunk_text],
        )

        # Read the vector out of the reply. It is a list of numbers.
        vector = response.data[0].embedding

        # Read how many tokens this call used, and add it to the total.
        call_tokens = response.usage.prompt_tokens
        total_tokens = total_tokens + call_tokens
        total_cost = total_cost + call_tokens / 1_000_000 * EMBED_PRICE_PER_MILLION

        # Save this chunk's details as one entry.
        all_chunks.append({
            "chunk_id": chunk_id,
            "source_document": doc_name + ".md",
            "chunk_text": chunk_text,
            "embedding": vector,
        })

    # Print progress for this document.
    print(f"{doc_name}: {len(chunk_texts)} chunks")

# Write all chunks to the JSON file.
# Why: ensure_ascii=False keeps "€" and accents readable inside the file.
with open(OUTPUT_PATH, "w", encoding="utf-8") as output_file:
    json.dump(all_chunks, output_file, ensure_ascii=False)

# Print the totals.
print()
print("Documents:", len(doc_paths))
print("Chunks created:", len(all_chunks))
print("Embedding dimensions per chunk:", len(all_chunks[0]["embedding"]) if all_chunks else 0)
print("Total tokens embedded:", total_tokens)
print(f"Total embedding cost: ${total_cost:.8f}")
print("Saved to:", OUTPUT_PATH)
