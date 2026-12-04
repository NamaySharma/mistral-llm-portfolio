# 05_structured_output.py
# Goal: ask the model to pull facts out of a sentence and return them as JSON, first in plain text,
# then with JSON mode, so we can see the difference between the two replies.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal defaults to an old text format that cannot show some characters
# the model may write, such as the dash (—). Printing in UTF-8 avoids a crash.
import sys

# Tell the terminal to print in UTF-8, which can show every character the model sends.
# Why: same fix as scripts 03 and 04; the alternative is replacing unknown characters with "?".
sys.stdout.reconfigure(encoding="utf-8")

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
# Why: one client is enough for both calls.
client = Mistral()

# Name of the model. "-latest" means Mistral's current small model.
# Why small: the cheapest model that does the job, as CLAUDE.md asks.
MODEL_NAME = "mistral-small-latest"

# The sentence we want facts pulled out of. Both calls get exactly this text.
# Why: the only thing that changes between the two replies should be the output mode.
SENTENCE = "John Smith, age 34, works as a software engineer in Berlin."

# The instruction that asks for JSON with four named fields.
# Why: JSON mode needs the prompt to ask for JSON too; the mode alone is not enough.
INSTRUCTION = "Return this as JSON with fields name, age, job, city: " + SENTENCE

# Limit on how long each reply can be.
# Why: this reply is short, so 200 tokens is plenty and keeps the call cheap.
MAX_REPLY_TOKENS = 200

# --- Reply 1: plain text ---

# Send the instruction as a normal question, with no special output mode.
# Why: this is the baseline; the model decides the format itself, so the reply may be messy.
plain_response = client.chat.complete(
    model=MODEL_NAME,
    messages=[{"role": "user", "content": INSTRUCTION}],
    max_tokens=MAX_REPLY_TOKENS,
)

# Pull the raw reply text out of the response.
# Why: we print it exactly as the model wrote it, with no cleaning up.
plain_reply = plain_response.choices[0].message.content

# Print the raw reply with a clear label.
print("[Reply 1 - Plain text, no JSON mode]")
print(plain_reply)
print()

# --- Reply 2: JSON mode ---

# Send the same instruction again, this time with JSON mode turned on.
# Why: JSON mode tells the API to only accept output that is valid JSON.
json_response = client.chat.complete(
    model=MODEL_NAME,
    messages=[{"role": "user", "content": INSTRUCTION}],
    response_format={"type": "json_object"},
    max_tokens=MAX_REPLY_TOKENS,
)

# Pull the reply text out of the second response.
json_reply = json_response.choices[0].message.content

# Print the raw JSON reply with a clear label.
print("[Reply 2 - JSON mode]")
print(json_reply)
