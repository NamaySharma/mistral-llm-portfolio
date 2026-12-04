# 01 - First Call to a Mistral Model

## What this does
`01_first_call.py` sends one question to a Mistral model, `mistral-small-latest`, and prints:
- the answer,
- how many input tokens we sent,
- how many output tokens the model sent back,
- an estimated cost in dollars.

## How it works
- The API key is read from the `.env` file, so it never goes into the code.
- The script sends the question text through the `mistralai` package.
- Mistral counts the tokens itself and sends the counts back with the answer. The script reads those counts. It does not count the words itself.
- The cost is calculated by the script. Mistral does not send a dollar amount. The script multiplies each token count by a price per million tokens, which I typed in from Mistral's pricing page.

## What I learned
- The API only charges by tokens, not by words. A token is a small piece of text, and Mistral's count can be a little higher than the words I typed.
- Prices are per million tokens, so the script divides by 1,000,000 before multiplying. That is why the cost is a tiny number of dollars.
- The cost needs 8 decimal places to show, because the amount is so small.
- The word "token" meant something different to the model. It answered with the blockchain meaning, not the language-model meaning. The question has to be clear about what the word means.
- Errors come from different places. A 401 means the key was not accepted. A 402 means the key worked but the account had no API budget set up. Neither one is a bug in the code.

## What I would do next
- Try longer questions and watch how the output token count changes.
- Check whether the prices in the script still match Mistral's current price list.
- Confirm that `mistral-small-latest` is the model I think it is.
