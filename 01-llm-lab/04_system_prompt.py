# 04_system_prompt.py
# Goal: ask the same money question three times, each time with a different system prompt,
# so we can see how the instructions given to the model change its answer.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal defaults to an old text format that cannot show some characters
# the model may write, such as the dash (—). Printing in UTF-8 avoids a crash.
import sys

# Tell the terminal to print in UTF-8, which can show every character the model sends.
# Why: this is the same fix as script 03; the alternative is replacing unknown characters with "?".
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
# Why: one client is enough for all three calls.
client = Mistral()

# Name of the model. "-latest" means Mistral's current small model.
# Why small: the cheapest model that does the job, as CLAUDE.md asks.
MODEL_NAME = "mistral-small-latest"

# The question. All three calls get exactly this same text.
# Why: the only thing that changes between answers should be the system prompt.
QUESTION = "Should I invest my savings in cryptocurrency?"

# Limit on how long each answer can be.
# Why: a money answer is longer than the earlier one-line questions, so 300 leaves room to finish.
MAX_ANSWER_TOKENS = 300

# --- Attempt 1: no system prompt at all ---

# Send only the user's question, with no system message in front of it.
# Why: this is the baseline; it shows what the model says when nobody tells it how to behave.
response_none = client.chat.complete(
    model=MODEL_NAME,
    messages=[{"role": "user", "content": QUESTION}],
    temperature=0,
    max_tokens=MAX_ANSWER_TOKENS,
)

# Pull the answer text out of the reply.
answer_none = response_none.choices[0].message.content

# Print the answer with a clear label.
print("[Attempt 1 - No system prompt]")
print(answer_none)
print()

# --- Attempt 2: cautious, risk-averse advisor ---

# Send a system message first, then the same user question.
# Why: the system message sets the model's role and attitude before it reads the question.
response_cautious = client.chat.complete(
    model=MODEL_NAME,
    messages=[
        {"role": "system", "content": "You are a cautious, risk-averse financial advisor"},
        {"role": "user", "content": QUESTION},
    ],
    temperature=0,
    max_tokens=MAX_ANSWER_TOKENS,
)

# Pull the answer text out of the reply.
answer_cautious = response_cautious.choices[0].message.content

# Print the answer with a clear label.
print("[Attempt 2 - Cautious, risk-averse advisor]")
print(answer_cautious)
print()

# --- Attempt 3: enthusiastic high-risk crypto investor ---

# Send a different system message, then the same user question.
# Why: the only change from attempt 2 is the system message, so any change in answer comes from it.
response_crypto = client.chat.complete(
    model=MODEL_NAME,
    messages=[
        {"role": "system", "content": "You are an enthusiastic crypto investor who believes in high-risk, high-reward strategies"},
        {"role": "user", "content": QUESTION},
    ],
    temperature=0,
    max_tokens=MAX_ANSWER_TOKENS,
)

# Pull the answer text out of the reply.
answer_crypto = response_crypto.choices[0].message.content

# Print the answer with a clear label.
print("[Attempt 3 - Enthusiastic crypto investor]")
print(answer_crypto)
