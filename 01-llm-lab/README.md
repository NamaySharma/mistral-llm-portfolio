# 01 - LLM Lab: Calling Mistral Models and Running Controlled Experiments

## Objective
Learn how to call a Mistral model from Python, understand what the API charges for, and find out how the way we ask affects the answer. Each script changes one thing, so every result can be traced back to that change.

## Key findings

| Experiment | Finding |
|---|---|
| Small vs large model (02) | The same 2-sentence answer cost about 12× more on the large model, because its hidden reasoning is billed |
| Temperature (03) | At 0, three runs gave identical answers. At 1.2 they varied, and one suggested something unsafe |
| System prompt (04) | Changed the advice, but the model's own caution overrode a "risky investor" persona |
| Structured output (05) | Plain text wrapped the JSON in extra formatting. JSON mode returned clean data a program can read |
| Function calling (06) | The model used the weather tool only when the question needed it |
| Hallucination (07) | Invented side effects for a fake drug. One instruction stopped that, but not completely |

## Setup
- The API key lives in `.env` and is loaded with `python-dotenv`, so it never goes into the code.
- Calls go through the official `mistralai` package (version 3.11.0). In this version the client is imported from `mistralai.client`.
- Every script prints its results to the terminal, so each experiment can be seen directly.

## How to run
1. Install the packages: `pip install -r requirements.txt`
2. Copy `.env.example` to `.env` and add your Mistral API key
3. From inside this folder, run a script: `python 01_first_call.py`

## What we did, in order

| Script | Question it answers | What we changed |
|---|---|---|
| `01_first_call.py` | How do I make a call and measure its cost? | One question, one model. Read the token counts and work out the cost |
| `02_model_comparison.py` | How does a small model compare with a large one? | Same question to `mistral-small-latest` and `mistral-large-latest` |
| `03_temperature.py` | How does temperature change the answer? | Same question at temperature 0 and 1.2, three times each |
| `04_system_prompt.py` | How does a system prompt change the advice? | Same question with three different system prompts |
| `05_structured_output.py` | Can I get clean JSON out of the model? | Same request as plain text, then with JSON mode |
| `06_function_calling.py` | How does the model decide to use a tool? | A fake weather tool, with one question that needs it and one that doesn't |
| `07_hallucination.py` | Does the model invent answers, and can an instruction stop it? | A made-up drug, with and without an "admit uncertainty" instruction |

The full log of every run, with exact settings and output, is in [experiments.md](./experiments.md).

## Results

**Cost and tokens (01, 02).** The API charges per token, not per word, and prices are per million tokens, so one call costs a fraction of a cent. The first call cost about $0.00002.

The large model cost about 12× more for the same 2-sentence answer. Two things multiplied together:
- **Price per token:** large output tokens cost $2.10 per million, against $0.60 for small (3.5× more)
- **Number of tokens:** large used 232 output tokens, against 62 for small (3.7× more), because it reasons before answering and that reasoning is billed as output

3.5 × 3.7 ≈ 13× on output. Total cost (input + output): $0.00050540 vs $0.00004110, about 12×.

**Vague questions (01).** Asked "Explain what a token is in one sentence", the model answered about crypto tokens, not AI tokens. A short, vague question gets read however the model guesses.

**Token limits (02, 04, 07).** Three runs were cut off mid-sentence by the `max_tokens` limit. The first comparison ran out of room at 100 tokens while the large model was still reasoning. The system prompt and hallucination runs were also cut off at 300. A cut-off answer is incomplete, so the limit has to fit the expected answer length.

**Temperature (03).** At temperature 0, three runs gave the same answer. At 1.2 the answers differed, and one suggested resetting a circuit breaker with a paperclip, which is unsafe. Higher temperature gives more variety, and the answers need checking before use.

**System prompts (04).** The system prompt changed the style and the advice. The cautious advisor clearly recommended against investing. The "enthusiastic crypto investor" prompt still warned heavily about risk, so the model's own caution limited how far the persona went.

**Structured output (05).** Plain text asked for JSON came back wrapped in a markdown code block, which a program can't read directly. JSON mode returned the bare JSON object. The data was the same in both, only the wrapping differed. Mistral's docs say JSON mode guarantees valid JSON, but not that the field names are the ones we asked for.

**Function calling (06).** The model asked for the weather tool on the Paris weather question and answered the capital question directly. It decides from the tool's description and the question, so a vague description leads to wrong choices. Our Python function ran the tool, not the model.

**Hallucination (07).** With no instruction, the model confidently described a drug that doesn't exist. With the "admit uncertainty" instruction, it didn't invent side effects, but it didn't say "I don't know" either. It linked the name to Flexinol, a real wire brand, which is still an unsupported guess.

## What I learned
- Tokens, not words, drive the cost. My short question was 24 tokens, because Mistral wraps every message in hidden formatting that also counts.
- Set `max_tokens` high enough that answers finish, and count the reasoning tokens of models that think before answering.
- Temperature and system prompts change answers in predictable ways, but they don't make the model reliable. Check answers before using them.
- JSON mode is the right tool when a program must read the output. Plain text is fine for people.
- The model chooses tools and invents answers from text patterns, not from rules in the code. Test the behaviour you need.
- Errors have different causes. A 401 means the key wasn't accepted. A 402 means the account has no API budget. Neither is a code bug.

## Limits of these results
- Most results come from one run each. The temperature and system prompt results show a pattern, not a guarantee.
- The system prompt (04) and hallucination (07) answers were cut off at 300 tokens. The findings come from the part of each answer that was printed.
- Prices in the scripts come from Mistral's pricing page. I couldn't confirm that `mistral-small-latest` and `mistral-large-latest` point to the exact models I matched them with, so cost figures are estimates.

## What I'd do next
- Run each experiment several times to see how consistent the results are.
- Add a check that reads the JSON reply and reports whether the field names match.
- Check prices and model names against Mistral's current list before trusting the cost figures.
