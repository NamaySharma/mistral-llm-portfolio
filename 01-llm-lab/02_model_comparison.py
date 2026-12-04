# 02_model_comparison.py
# Goal: send the same question to a small and a large Mistral model,
# then print each model's answer, token counts, and cost, plus the total.

# Load the tool that reads secret values from the .env file.
# Why: keeps the API key out of the code, same as script 1.
from dotenv import load_dotenv

# Load the official Mistral client library.
# Why: same library as script 1, so both scripts behave the same way.
from mistralai.client import Mistral

# Read MISTRAL_API_KEY from the .env file into the environment.
# Why: the client below needs the key before it can make any call.
load_dotenv()

# Create the client. It reads the key from the environment that load_dotenv() filled.
# Why: one client is enough for both calls.
client = Mistral()

# Pull only the final answer text out of a model reply.
# Why: a large model can send its "thinking" as a list of chunks, and we only want the text it writes for us.
# Plain text replies come back as a simple string, so we return that unchanged.
def get_answer_text(content):
    # If the reply is already a plain string, it is the answer.
    if isinstance(content, str):
        return content
    # Otherwise it is a list of chunks. Start with an empty string to collect the answer.
    answer_parts = ""
    # Look at each chunk in the list.
    for chunk in content:
        # Keep only the chunks marked as "text", and skip the "thinking" ones.
        if getattr(chunk, "type", "") == "text":
            # Add this text chunk to the answer.
            answer_parts = answer_parts + chunk.text
    # Give back the joined answer text.
    return answer_parts

# The question. Both models get exactly this same text.
# Why: the comparison only means something if the question is identical.
QUESTION = "Explain what a neural network is in 2 sentences"

# Name of the small model. "-latest" means Mistral's current small model.
SMALL_MODEL = "mistral-small-latest"

# Name of the large model. "-latest" means Mistral's current large model.
LARGE_MODEL = "mistral-large-latest"

# Prices per 1 million tokens, in US dollars.
# Source: Mistral's pricing page, https://docs.mistral.ai/inference/pricing (USD, Standard tier).
# Small row: "Mistral Small 4" at $0.15 input, $0.60 output.
# Large row: "Mistral Large 4" at $0.70 input, $2.10 output.
# Caveat: the page does not name either alias, so these rows are our best match.
SMALL_INPUT_PRICE = 0.15
SMALL_OUTPUT_PRICE = 0.60
LARGE_INPUT_PRICE = 0.70
LARGE_OUTPUT_PRICE = 2.10

# Send the question to the small model and wait for the reply.
# max_tokens=500: a ceiling on the reply length. 100 was too small: the large model ran out
# of room while still thinking. Both calls use the same limit so the comparison is fair.
small_response = client.chat.complete(
    model=SMALL_MODEL,
    messages=[{"role": "user", "content": QUESTION}],
    max_tokens=500,
)

# Pull the answer text out of the small model's reply.
small_answer = get_answer_text(small_response.choices[0].message.content)

# Read how many tokens the small model received (input) and produced (output).
small_input_tokens = small_response.usage.prompt_tokens
small_output_tokens = small_response.usage.completion_tokens

# Work out the cost of the small call: tokens / 1,000,000 times the price, for each side.
small_input_cost = small_input_tokens / 1_000_000 * SMALL_INPUT_PRICE
small_output_cost = small_output_tokens / 1_000_000 * SMALL_OUTPUT_PRICE
small_total_cost = small_input_cost + small_output_cost

# Print the small model's results so they are visible in the terminal.
print("=== Small model ===")
print("Model:", SMALL_MODEL)
print("Answer:", small_answer)
print("Input tokens:", small_input_tokens)
print("Output tokens:", small_output_tokens)
print(f"Cost: ${small_total_cost:.8f}")
print()

# Send the exact same question to the large model and wait for the reply.
# Same settings as the small call, so the two results are a fair comparison.
large_response = client.chat.complete(
    model=LARGE_MODEL,
    messages=[{"role": "user", "content": QUESTION}],
    max_tokens=500,
)

# Pull the answer text out of the large model's reply, skipping its thinking chunks.
large_answer = get_answer_text(large_response.choices[0].message.content)

# Read the large model's input and output token counts.
large_input_tokens = large_response.usage.prompt_tokens
large_output_tokens = large_response.usage.completion_tokens

# Work out the cost of the large call with the large model's prices.
large_input_cost = large_input_tokens / 1_000_000 * LARGE_INPUT_PRICE
large_output_cost = large_output_tokens / 1_000_000 * LARGE_OUTPUT_PRICE
large_total_cost = large_input_cost + large_output_cost

# Print the large model's results.
print("=== Large model ===")
print("Model:", LARGE_MODEL)
print("Answer:", large_answer)
print("Input tokens:", large_input_tokens)
print("Output tokens:", large_output_tokens)
print(f"Cost: ${large_total_cost:.8f}")
print()

# Add the two costs together to get the cost of the whole comparison.
# Why: shows what running both models on this question cost in total.
total_cost = small_total_cost + large_total_cost

# Print the combined cost.
print(f"Total cost of both calls: ${total_cost:.8f}")
