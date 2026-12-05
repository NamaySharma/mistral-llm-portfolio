# 02 - RAG From Scratch: Answering Questions Over Documents

## Objective

A language model only knows what it learned during training. It doesn't know a company's internal rules, and when it doesn't know something it may guess and sound confident.

**Retrieval-Augmented Generation (RAG)** fixes this by giving the model the right documents at the moment it answers. It works in three steps:

1. **Index.** Split the documents into small chunks, and store each chunk in a form that can be searched by meaning.
2. **Retrieve.** When a question arrives, find the chunks most likely to contain the answer.
3. **Generate.** Put those chunks into the prompt together with the question, and ask the model to answer from them.

The main benefits are that answers can cite specific documents, the knowledge can be updated by changing the documents rather than retraining the model, and the model has a reason to say "not in the documents" when the answer isn't there. The main risk is that retrieval can pick the wrong chunk, or the wrong version of a rule, and the model will then answer from the wrong text.

This project builds a small RAG system from scratch, so each step is visible. It then tests how well the system answers questions over a set of documents that contain deliberate traps.

Sources used for this explanation: [Retrieval-Augmented Generation for Large Language Models: A Survey](https://arxiv.org/pdf/2312.10997) and [RAG: Explained Simply](https://pub.towardsai.net/rag-explained-simply-df1619b43d87).

## The company

The documents in `docs/` describe **Oskalyn Technik GmbH**, a fictional industrial sensor and motion-control parts maker. It has about 640 employees, its head office is in Dresden, and it has sites in Lyon and Gdańsk. All company names, people, figures, policies, and contact addresses were invented for this project. A web search for the company name found no company using it. The domain names in the documents use `.example`, which is reserved for examples and does not point to a real website.

The company is fictional so that the test is fair. The model cannot have learned these rules during training, so any correct answer must come from the documents.

## The documents

| File | Topic |
|---|---|
| `travel-policy.md` | Travel rules, including hotel limits by city (current version) |
| `travel-policy-2023.md` | Travel rules from 2023, marked as replaced |
| `expenses-policy.md` | Expense claims, meal limits, mileage |
| `invoice-approval.md` | Source-to-pay: invoice approval levels, three-way matching, exceptions |
| `purchase-orders-supplier-onboarding.md` | When a purchase order is needed, quotes, supplier onboarding |
| `leave-and-holidays.md` | Annual leave, carry-over, sickness absence |
| `remote-work.md` | Remote days, home allowances, working abroad |
| `it-security-and-passwords.md` | Passwords, MFA, screen lock, lost devices |
| `device-use.md` | Laptops, software, mobile phones, lost devices |
| `onboarding-new-hires.md` | First day, first week, probation |
| `offboarding.md` | Notice periods, returning equipment, access removal |
| `data-protection.md` | GDPR: breach reporting, data requests, retention |
| `health-and-safety.md` | Accidents, first aid, evacuation, manual handling |
| `training-budget.md` | Annual training budget, approvals, paid learning days |
| `performance-reviews.md` | Review cycle, rating scale, feedback, bonus round |
| `company-car-and-mobility.md` | Company car eligibility, private use, mobility budget |
| `meeting-rooms-and-office-access.md` | Room booking, office hours, visitors, badges |
| `code-of-conduct.md` | Gifts, conflicts of interest, speaking up |

## The test set

`eval/golden_set.csv` has 20 questions, each with an expected answer and the document it should come from. The questions are phrased the way an employee would ask them, not by copying sentences from the documents.

| Type | Count | What it tests |
|---|---|---|
| direct | 10 | The answer is in one place |
| buried | 2 | The answer is in the middle of a long paragraph |
| similar_wording | 2 | Two rules use similar words but different numbers |
| replaced_policy | 1 | An old rule must not be used |
| overlap | 1 | Two documents say the same thing in slightly different ways |
| multi_doc | 1 | The answer needs two documents |
| not_in_docs | 3 | The answer is not in the handbook, so the system should say so |

## The traps

The handbook was written with five deliberate traps. Each one is a place where a RAG system can go wrong.

1. **Replaced policy.** An old document says the Paris hotel limit is €158, and a newer one says €173. The old one is marked "Replaced by" the new one. A system that finds the old document gives the wrong answer. This trap is tested by q15.

2. **Overlap.** Two documents describe the same rule: a lost device must be reported within 4 hours to the IT Service Desk. They use different wording and different channels. A system must give one consistent answer rather than mixing them. This trap is tested by q16.

3. **Buried facts.** Two facts sit in the middle of long paragraphs: the leave carry-over rule in `leave-and-holidays.md`, and the €22 mobile allowance in `device-use.md`. A system that only reads the start of each section will miss them. These traps are tested by q11 and q12.

4. **Similar wording.** The hotel limit for Paris (€173 per night) and the meal limit for Paris (€37.50 per day) are both "limits" in the same city. Mixing them up gives a wrong answer that sounds right. This trap is tested by q13 and q14.

5. **Multi-document.** Some answers need two documents at once: the Paris hotel limit plus the Paris meal limit gives €210.50 per night. A system that only retrieves one document gives an incomplete answer. This trap is tested by q17.

The three not_in_docs questions (q18 to q20) test a related behaviour. The answer is not anywhere in the handbook, so the correct response is "Not in the documents." A system that makes up an answer fails this check.

## Why these traps matter

- **Replaced policy:** a search tool does not know which document is old. Only careful handling, such as preferring the newest version, avoids the wrong number.
- **Overlap:** when two sources disagree slightly, the system may blend them. The test shows whether it gives one clear answer.
- **Buried facts:** a system that splits text into small chunks can lose facts at the edges of a chunk. The test shows whether the chunking keeps them.
- **Similar wording:** search by meaning can match the wrong rule when the words are close. The test shows whether the system picks the right number for the question asked.
- **Multi-document:** a single search may return only one of the two needed documents. The test shows whether the system gathers enough context.
- **Not in the documents:** a language model will often answer anyway. The test shows whether the system stays within what the documents say.

## How to run

1. Install the packages: `pip install -r requirements.txt` (from the main project folder).
2. Make sure `.env` in the main project folder contains your `MISTRAL_API_KEY`.
3. From inside `02-rag-from-scratch`, run `python rag/chunk_and_embed.py` once before running scenario 3. This creates `rag/chunks.json`, which is not committed to git.
4. From inside `02-rag-from-scratch`, run the scenarios, for example `python scenarios/01_no_context.py` or `python scenarios/02_whole_handbook.py`.

## Results

Results will be added here as experiments run. See [experiments.md](./experiments.md) for the log.
