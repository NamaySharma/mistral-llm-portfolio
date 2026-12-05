# 03 - Invoice OCR Workflow: From Supplier Invoice to Decision

## Objective

A finance team receives supplier invoices as PDFs and photos. Each one has to be read, checked against a purchase order and against the approval policy, and then approved or sent to a person. Doing this by hand is slow, and mistakes cost money: a duplicate invoice is paid twice, and a wrong price is paid in full.

This project builds the pipeline in four steps: **OCR, extract, check, route**. The model reads and extracts. Plain rules make every decision. Only invoices that pass every rule are approved, and the rest go to a person with the reasons listed.

## Why a workflow, not an agent

An agent would let the model decide what to check and whether to approve. I chose a workflow instead, for one reason: finance needs every decision to be the same, and needs to explain it afterwards. A model can give a different answer to the same invoice on another day, and cannot show the rule it used. So the model only reads and extracts, and fixed rules decide. Each rule comes from the company's policy documents, and each failed rule is written into the decision.

## Key findings

- **The rules caught every planted problem, for the right reason.** On 15 invoices, the pipeline made 15 of 15 correct decisions. All 7 bad invoices were sent to review, for the planted reason each time.
- **No bad invoice was approved.** Zero of 7 were wrongly approved.
- **OCR and extraction were close to perfect on this test set.** The invoices are clean, so the model read and copied every value correctly. This is the weakest part of the evidence (see Limits).
- **The check step does the real work.** Extraction reads what is printed. It is the rules that find the 18% VAT, the duplicate, and the price that is too high.

## Results

| Step | Uses AI | Result on 15 invoices |
|---|---|---|
| 1. OCR | Yes (`mistral-ocr-latest`) | 15 of 15 files read. Every key value (invoice number, date, PO, net, VAT, total) found in the text. |
| 2. Extract | Yes (`mistral-small-latest`, JSON mode) | 15 of 15 on every invoice field, including supplier VAT and currency, and on every line item (description, quantity, unit price, line total). 0 mismatches. |
| 3. Check | No (plain Python) | 7 of 7 bad invoices flagged for the planted reason. |
| 4. Route | No | Decision accuracy 15 of 15. Bad invoices wrongly approved: **0**. Approval band correct for 8 of 8 approved invoices. |

**Cost per invoice:** OCR was an estimated $0.002 per one-page invoice, using the $2 per 1,000 pages price from the OCR 3 model card (not confirmed for the alias). Extraction cost $0.0024 across 15 invoices, about $0.00016 each. Checking and routing cost nothing in AI. The total is about $0.0022 per invoice, or roughly a fifth of a cent.

**Routing summary:**

| Invoice | Supplier | Total (€) | Decision | Reason |
|---|---|---|---|---|
| invoice_01 to 08 (8 invoices) | various | 1,106.70 to 15,589.00 | approve | none; approval band set from the gross total |
| invoice_09 | Hallenberg Schmiedetechnik | 9,810.40 | human review | totals do not add up |
| invoice_10 | Kolbenhof Maschinenbau | 13,098.00 | human review | VAT at 18%, should be 19% |
| invoice_11 | Nordwerk Elektrotechnik | 809.20 | human review | PO-2026-0999 does not exist |
| invoice_12 | Nordwerk Elektrotechnik | 2,261.00 | human review | unit price 0.95 vs PO 0.85 (also above the PO total) |
| invoice_13 | Kessler Verpackung | 1,106.70 | human review | duplicate of invoice_02 |
| invoice_14 | Pelletier Composants | 3,960.00 | human review | no PO number |
| invoice_15 | Tannhof Büroservice | 6,072.57 | human review | 27 chairs billed, PO allows 25 (also above the PO total) |

## Business case

All numbers below are **assumptions** unless marked as measured. Change them to match your own team.

**Measured:**
- Cost per invoice: about $0.0022 (see Results).
- Share of invoices approved without a person: 8 of 15 (53%) on this test set.

**Assumptions:**
- A1. The company receives **1,000 invoices per month**.
- A2. A person spends **10 minutes per invoice** on the checks this pipeline replaces (matching the PO, adding up totals, checking VAT and price, looking for duplicates).
- A3. Finance staff cost **€40 per hour**, fully loaded.
- A4. The approval share from the test set (53%) holds in real life.
- A5. Approvers still act on every invoice, as the policy requires. The pipeline saves checking time, not approval time, so approver time is not counted.
- A6. Every invoice sent to human review still takes the full 10 minutes.
- A7. Building, hosting and maintaining the pipeline costs nothing in this estimate. In reality it would be a large cost.

**Worked example:**

| | Before | With pipeline |
|---|---|---|
| Invoices per month (A1) | 1,000 | 1,000 |
| Invoices approved with no checking (A4: 53%) | 0 | 530 |
| Invoices needing a human check (47%) | 1,000 | 470 |
| Person time per month (A2, A6) | 167 hours | 78 hours |
| Staff cost per month (A3) | €6,667 | €3,133 |
| **Time saved per month** | | **88 hours** |
| **Cost saved per month** | | **€3,533** |
| AI cost per month (measured, $0.0022 × 1,000) | | about $2.20 |

About 470 invoices a month still need a person, and that is the human-in-the-loop part of the design. The result depends mostly on A2 and A4. If the approval share were 30% (300 approved, 700 reviewed), the saving would drop to about 50 hours a month: 167 hours before, 117 after.

## The pipeline

| Step | File | What it does | Uses AI? |
|---|---|---|---|
| 1. OCR | `pipeline/01_ocr.py` | Sends each invoice (PDF or photo) to `mistral-ocr-latest` and saves the text it reads | Yes |
| 2. Extract | `pipeline/02_extract.py` | Asks `mistral-small-latest`, in JSON mode, to pull out the named fields and line items, copying values exactly | Yes |
| 3. Check | `pipeline/03_check_and_route.py`, `check_invoice()` | Runs each rule from the policy: totals, line totals, VAT rate, PO present and exists, supplier match, quantity, price tolerance, PO total, duplicate | No |
| 4. Route | `pipeline/03_check_and_route.py`, decision | Approves only if every check passes, and sets the approval band from the gross amount. Otherwise sends to review and lists every failed check | No |

## Setup

- The API key lives in `.env` in the main project folder and is loaded with `python-dotenv`.
- The steps use the official `mistralai` package. Install with `pip install -r requirements.txt`.
- The test data is generated by `data/generate_test_data.py`. It needs `reportlab`, `pillow` and `pypdf`, which are in `requirements.txt`.

## How to run

From inside `03-invoice-ocr-workflow`, run each step in order:

1. `python data/generate_test_data.py` makes the test purchase orders, invoices and answer keys.
2. `python pipeline/01_ocr.py` reads every invoice, into `output/ocr/`.
3. `python pipeline/02_extract.py` extracts the fields and scores them, into `output/extracted/`.
4. `python pipeline/03_check_and_route.py` runs the rules, writes `output/decisions.csv`, and grades the decisions.

Step 1 only needs to run once. Steps 2 and 3 call the API. Step 4 does not.

## What we did

| Step | File | What it does |
|---|---|---|
| Test data | `data/generate_test_data.py` | Makes 13 purchase orders, 15 invoices, and the answer keys |
| Test data output | `data/purchase_orders.csv`, `data/invoices/`, `data/ground_truth.csv`, `data/ground_truth_lines.csv` | The inputs and the answers |
| OCR | `pipeline/01_ocr.py` | Step 1 above |
| Extract | `pipeline/02_extract.py` | Step 2 above |
| Check and route | `pipeline/03_check_and_route.py` | Steps 3 and 4 above, plus grading |
| Outputs | `output/ocr/`, `output/extracted/`, `output/decisions.csv` | What each step produced |
| Log | `experiments.md` | Every run, with what changed and what it showed |

## Decisions and trade-offs

- **Rules decide, AI reads.** Finance needs the same answer every time and an explanation for each. Rules give both. The cost is that the rules must be written out, and a new kind of problem needs a new rule.
- **Every failed check is listed.** An invoice can fail more than one check, for example invoice 12 fails both the price and the PO total. Listing all of them helps the reviewer, at the cost of a longer reason.
- **Quantity check added.** The check list in the brief covered the price and the total, but three-way matching in the policy also requires quantities to match exactly. Without it, invoice 15 would be caught only by its total. The quantity check was added from the policy, not invented.
- **VAT rate is an assumption.** The policy does not give VAT rates. The rate is picked from the supplier's VAT number prefix: 19% for DE and 20% for FR. Without a rate check, invoice 10 (18%) would have been approved, so the rate matters. Finance should confirm these rates.
- **Price tolerance per unit.** The policy says "2 percent or €25, whichever is lower". This is applied to each unit price: the allowed difference is the lower of 2% of the PO price or €25. For these invoices, the 2% limit is always the lower one.
- **Duplicates: the second copy is flagged.** When two invoices share a supplier and invoice number, the first one in file-name order is kept and the second is sent to review. This follows the policy's rule that duplicates are rejected when a record already exists.
- **Approval band uses the gross amount.** The policy says approval depends on the gross amount including VAT, so the band comes from the total, not the net.
- **Grading compares the amount range, not the wording.** The answer key and the script word the approvers differently for invoice 05. Both are in the same range, so only the range is compared.
- **Deployment: Mistral's API or your own servers.** I used the Mistral API. It needs no servers and is cheap at this volume. Running the model on the company's own servers in the EU makes sense when the invoices contain data that must not leave the company, when the volume is high enough that a fixed server cost is cheaper than per-page fees, and when the IT team can run and secure the servers. For a small team with a few hundred invoices a month, the API is the simpler choice. Check Mistral's data processing terms before sending real invoices; I did not check them for this project.

## What I learned

- I learned that the model is the easy part here. Reading and copying the invoice fields was almost perfect, so the value comes from the rules that check them.
- I learned that a workflow is the right design when the answer must be the same every time. An agent would have been less predictable, and I could not have shown finance why a decision was made.
- I learned that the policy often leaves out a number the checks need. The VAT rate was missing, so I had to choose one and say so, instead of pretending the policy covered it.
- I learned that a test set with one planted problem per bad invoice makes the results easy to read: a wrong decision points straight at a rule.
- I learned that the quantity check, which I added after reading the policy's three-way matching rule, is the one that catches the most realistic problem: a bill for more than was ordered.
- I learned to read a test score for what it does not show. 15 of 15 on invoices I designed to fail the rules does not prove the rules work on real invoices.

## Limits

- **Synthetic invoices.** All 15 invoices, and all 13 purchase orders, were generated for this project, with invented suppliers and numbers. Real invoices are messier, with more layouts and more line items.
- **One run.** Every step was run once. The model's answers at temperature 0 may change slightly between runs.
- **Clean enough that OCR made no errors.** The phone-style photos are blurred and grey, but still easy to read. Harder photos would test OCR, and the rules would then see the wrong numbers.
- **One line item per invoice.** Every invoice has a single line. Line-by-line matching, with several items per invoice, is not tested. The line-item checks compare lines by position.
- **Goods receipts not checked.** Three-way matching in the policy also compares a goods receipt. There is no goods receipt data here, so only the PO and the invoice are compared.
- **VAT rates are assumed.** The rates come from outside the handbook, not from the policy.
- **OCR price not fully confirmed.** The $2 per 1,000 pages figure is from the OCR 3 model card. The pricing page could not be read, so the price for `mistral-ocr-latest` is not confirmed.
- **Rules written with the test set in view.** The checks were written knowing the test invoices. The 15 of 15 result shows the rules work on this set, not that they will work on other invoices.

## What I'd do next

- Add invoices with several line items, and check line-by-line matching.
- Add harder scans: a crooked, low-light phone photo, and a page with a stamp across the total.
- Add goods receipt data, so the three-way match is complete.
- Get Finance to confirm the VAT rates and the price tolerance rule, and move the rates into a table they own.
- Run each step several times, to see how stable the extracted values are.
- Test on invoices from real suppliers, with permission and with personal data removed, to see how the rules hold up.
