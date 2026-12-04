# 03_temperature.py
# Goal: ask the same question six times, three times at temperature 0 and three times at
# temperature 1.2, then print all six answers so we can compare how much they vary.

# Load Python's system tools, used here only to change how text is printed.
# Why: the Windows terminal defaults to an old text format that cannot show some characters,
# such as the dash (—) the model sometimes writes, and the script crashed on it.
import sys

# Tell the terminal to print in UTF-8, which can show every character the model sends.
# Why: this is the simplest fix; the alternative is replacing unknown characters with "?".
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
# Why: one client is enough for all six calls.
client = Mistral()

# Name of the model. "-latest" means Mistral's current small model.
# Why small: the cheapest model that does the job, as CLAUDE.md asks.
MODEL_NAME = "mistral-small-latest"

# The question. All six calls get exactly this same text.
# Why: the only thing that changes between answers should be the temperature.
QUESTION = "Name one use for a paperclip"

# The two temperature settings we want to compare.
# Why: 0 means the model always picks its most likely word; 1.2 means it takes more risks.
TEMPERATURES = [0, 1.2]

# How many times to ask at each temperature.
# Why: one answer alone can be a fluke, so we ask three times to see the pattern.
ATTEMPTS = 3

# Go through each temperature setting, one at a time.
for temperature in TEMPERATURES:
    # Go through each attempt number at this temperature: 1, 2, 3.
    for attempt in range(1, ATTEMPTS + 1):
        # Send the question to the model with this temperature setting.
        # max_tokens=100: a ceiling on the answer length, so each call stays cheap.
        response = client.chat.complete(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": QUESTION}],
            temperature=temperature,
            max_tokens=100,
        )

        # Pull the answer text out of the reply.
        answer = response.choices[0].message.content

        # Print a clear label, so you can see which temperature and attempt each answer belongs to.
        print(f"[Temperature {temperature} - Attempt {attempt}] {answer}")

    # Print a blank line between the two temperature groups, so they are easy to tell apart.
    print()
