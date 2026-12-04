# 01_first_call.py
# Goal: send one question to a Mistral model, then print the answer,
# how many tokens were used, and roughly what the call cost.

# Load the tool that reads secret values from the .env file.
# Why: keeps the API key out of the code, so it is never committed.
# Alternative not picked: os.environ set by hand in the terminal (easy to forget, not saved).
from dotenv import load_dotenv

# Load the official Mistral client library.
# Why: CLAUDE.md requires the official mistralai package.
# Alternative not picked: calling the HTTP API with the requests library (more code to write by hand).
# Note: mistralai 3.x keeps its client under the mistralai.client path.
from mistralai.client import Mistral

# Read MISTRAL_API_KEY from the .env file into the environment.
# Why: this is the step that makes the key available to the code below.
load_dotenv()

# Name of the model we are calling. "-latest" means Mistral's current small model.
# Why small: CLAUDE.md asks for the smallest model that does the job.
MODEL_NAME = "mistral-small-latest"

# The question we send to the model.
QUESTION = "Explain what a token is in one sentence"

# Price per 1 million INPUT tokens, in US dollars.
# Source: Mistral's official pricing page, https://docs.mistral.ai/inference/pricing
# (row "Mistral Small 4": $0.15 input, $0.60 output, Standard tier, USD view).
# Caveat: the page did not name "mistral-small-latest" explicitly; this is the
# closest match we found. Check the page again if the price changes.
INPUT_PRICE_PER_MILLION = 0.15

# Price per 1 million OUTPUT tokens, in US dollars. Same source as above.
OUTPUT_PRICE_PER_MILLION = 0.60

# Create the client. It reads the key from the environment that load_dotenv() filled.
# Why: one client object is reused for every call the script makes.
client = Mistral()

# Send the question to the model.
# messages: a list of chat messages; here, one message from the "user".
# max_tokens=100: a ceiling on the answer length, so a single call cannot run up cost.
response = client.chat.complete(
    model=MODEL_NAME,
    messages=[{"role": "user", "content": QUESTION}],
    max_tokens=100,
)

# Pull the answer text out of the response.
# Why: the reply is nested inside choices -> message -> content.
answer = response.choices[0].message.content

# Read how many tokens were sent in (input) and produced back (output).
# Why: these counts are what the cost is based on.
input_tokens = response.usage.prompt_tokens
output_tokens = response.usage.completion_tokens

# Work out the cost of this call.
# Why: tokens divided by 1,000,000 gives "millions of tokens", then multiply by the price.
input_cost = input_tokens / 1_000_000 * INPUT_PRICE_PER_MILLION
output_cost = output_tokens / 1_000_000 * OUTPUT_PRICE_PER_MILLION
total_cost = input_cost + output_cost

# Print everything so the experiment is visible in the terminal.
print("Question:", QUESTION)
print("Answer:", answer)
print("Input tokens:", input_tokens)
print("Output tokens:", output_tokens)
# Cost is tiny, so show 8 decimal places in dollars.
print(f"Estimated cost: ${total_cost:.8f}")
