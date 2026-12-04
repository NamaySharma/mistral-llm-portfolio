# 01 - LLM Lab: Calling Mistral Models and Running Controlled Experiments

## Objective
Learn how to call a Mistral model from Python, understand what the API charges for, and find out how the way we ask affects the answer. Each script changes one thing, so the result can be traced back to that change.

## Setup
- The API key lives in `.env` and is loaded with `python-dotenv`, so it never goes into the code.
- Calls go through the official `mistralai` package (version 3.11.0). In this version the client is imported from `mistralai.client`.
- Scripts run from inside this folder with `python script_name.py`.
- Every script prints its results to the terminal, so each experiment can be seen directly.

## What we did, in order

| Script | Question it answers | What we changed |
|---|---|---|
| `01_first_call.py` | How do I make a call and measure its cost? | One question, one model. Read the token counts and work out the cost. |
| `02_model_comparison.py` | How does a small model compare with a large one? | Same question to `mistral-small-latest` and `mistral-large-latest`. |
| `03_temperature.py` | How does temperature change the answer? | Same question at temperature 0 and 1.2, three times each. |
| `04_system_prompt.py` | How does a system prompt change the advice? | Same question with three different system prompts. |
| `05_structured_output.py` | Can I get clean JSON out of the model? | Same request as plain text, then with JSON mode. |
| `06_function_calling.py` | How does the model decide to use a tool? | A fake weather tool, with one question that needs it and one that does not. |
| `07_hallucination.py` | Does the model invent answers, and can an instruction stop it? | A made-up drug, with and without an "admit uncertainty" instruction. |

The full log of every run, with the exact settings and output, is in `experiments.md`.

## Results

**Cost and tokens (01, 02).** The API charges per token, not per word. Prices are per million tokens, so a single call costs a fraction of a cent. The first call cost about $0.00002. Mistral reports the token counts, and the script works out the cost from prices we typed in from its pricing page. The large model answered the same two-sentence question with 232 output tokens, against 62 for the small model, and cost about 12 times as much. Its reasoning counts as output and is billed.

**Token limits (02, 04, 07).** Three runs were cut off mid-sentence by the `max_tokens` limit. The first comparison ran out of room at 100 tokens, while the large model was still reasoning. The system prompt and hallucination runs were cut off at 300. Each answer that is cut short is incomplete, so the limit must be set with the answer length in mind.

**Temperature (03).** At temperature 0, three identical runs gave the same answer. At 1.2 the answers differed, and one suggested resetting a circuit breaker with a paperclip, which is unsafe. Higher temperature gives more variety, and it needs checking before any answer is used.

**System prompts (04).** The system prompt changed the style and the advice. The cautious advisor clearly recommended against investing. The "enthusiastic crypto investor" prompt still warned heavily about risk, so the model's own caution limited how far the persona went.

**Structured output (05).** Plain text asked for JSON came back wrapped in a markdown code block, which a program cannot parse directly. JSON mode returned the bare JSON object. The data was the same in both, only the wrapping differed. Mistral's docs say JSON mode guarantees valid JSON, but not that the field names are the ones we asked for.

**Function calling (06).** The model asked for the weather tool for the Paris question and answered the capital question directly. It decides from the tool's description and the question, so a vague description leads to wrong choices. Our Python function ran the tool, not the model.

**Hallucination (07).** With no instruction, the model confidently described a drug that does not exist. With the "admit uncertainty" instruction, it did not invent side effects, but it did not say "I don't know" either. It gave a specific but unsupported description of the name.

## What I learned
- Tokens, not words, drive the cost. The number of tokens can be higher than the words you typed, because of formatting the API adds.
- Set `max_tokens` high enough that answers finish, and count the reasoning tokens of models that think before answering.
- Temperature and system prompts change answers in predictable ways, but they do not make the model reliable. Check answers before using them.
- JSON mode is the right tool when a program must read the output. Plain text is fine for people to read.
- The model chooses tools and invents answers from text patterns, not from rules in the code. Test the behavior you need.
- Errors have different causes. A 401 means the key was not accepted. A 402 means the account has no API budget. Neither is a code bug.

## Limits of these results
- Most results are from one run each. The temperature and system prompt results show a pattern, not a guarantee.
- The prices in the scripts come from Mistral's pricing page. I could not confirm that `mistral-small-latest` and `mistral-large-latest` point to the exact models I matched them with, so cost figures are estimates.

## What I would do next
- Run each experiment several times to see how consistent the results are.
- Add a check that parses the JSON reply and reports whether the field names match.
- Check the prices and model aliases against Mistral's current list before trusting the cost figures.
