# Experiments - 01 First Call

| # | What was changed | What happened | What it showed |
|---|---|---|---|
| 1 | First run of `01_first_call.py`, with the key in `.env` | Error: `Status 401 - Missing or unsupported credentials`. No answer printed. | The API did not accept the key. This was a setup problem, not a code problem. |
| 2 | Ran the script again with no changes | Same 401 error. | Running the same thing again does not change the result. |
| 3 | Updated the key in `.env` and ran again | Error changed to `Status 402 - You need a subscription to access this API` (`billing_no_api_budget_configured`). | The key was accepted now. The account has no API budget or billing set up. |
| 4 | Ran again after billing was set up | Same 402 error. | The billing change had not taken effect yet. |
| 5 | Ran again after the API budget was set up | Worked. Answer: "A **token** is a digital unit of value or utility... within a blockchain..." Input tokens: 24. Output tokens: 31. Estimated cost: $0.00002220. | Token counts come from Mistral's `usage` section. The cost is our estimate: 24 × $0.15/1M + 31 × $0.60/1M. The model read "token" as the blockchain meaning. |
