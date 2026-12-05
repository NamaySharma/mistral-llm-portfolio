# 02 - RAG From Scratch: Answering Questions Over Documents

## Objective

A language model only knows what it learned during training. It doesn't know a company's internal rules. When it doesn't know something, it may guess and sound confident.

**Retrieval-Augmented Generation (RAG)** fixes this by finding the relevant documents first, then giving only those to the model when it answers. In three steps:

1. **Index.** Split the documents into small chunks, and turn each chunk into a vector, a list of numbers that stands for its meaning.
2. **Retrieve.** When a question arrives, turn it into a vector too, and find the chunks whose vectors are closest to it.
3. **Generate.** Put those chunks into the prompt with the question, and ask the model to answer from them.

The obvious alternative is to paste every document into the prompt. That works for a small handbook, but it gets expensive as the handbook grows, and it can't work once the documents stop fitting in one prompt. RAG is worth building because it keeps each question's prompt small, so the cost and the size of the document set stop being linked. It also lets the model cite the chunk it used, and lets it say "not in the documents" when no chunk matches.

This project builds RAG from scratch, so every step is visible. It then compares three ways of answering the same questions: no documents, the whole handbook, and retrieval of the top 3 chunks.

Sources used for the explanation: [Retrieval-Augmented Generation for Large Language Models: A Survey](https://arxiv.org/pdf/2312.10997) and [RAG: Explained Simply](https://pub.towardsai.net/rag-explained-simply-df1619b43d87).

## Key findings

| Scenario | Accuracy (main set, 20 questions) | Tokens per question | Total cost |
|---|---|---|---|
| 1. No documents | 1 / 20 | 83 | $0.00065 |
| 2. Whole handbook in the prompt | 20 / 20 | 9,760 | $0.02963 |
| 3. RAG, top 3 chunks | 20 / 20 | 877 | $0.00308 |

On the hard set (10 reworded questions):

| Scenario | Accuracy | Right document retrieved | Tokens per question | Total cost |
|---|---|---|---|---|
| 2. Whole handbook | 9 / 10 | n/a | 9,767 | $0.01483 |
| 3. RAG, top 3 chunks | 10 / 10 | 8 / 8 | 893 | $0.00156 |

One question separated the two approaches. On the hard set, the whole handbook answered question h03 (the approval levels for an €8,400 bill) with the wrong band and three approvers. The correct answer is the €1,501 to €12,000 band with two approvers. RAG answered the same question correctly, with the same handbook available. This is one question in one run, so it is a single observation, not a result.

## The company

The documents describe **Oskalyn Technik GmbH**, a fictional industrial sensor and motion-control parts maker with about 640 employees, its head office in Dresden, and sites in Lyon and Gdańsk. Every name, figure, policy, and contact address was invented for this project. A web search for the company name found no company using it. The email domains use `.example`, which is reserved for examples and does not point to a real website.

The company is fictional so the test is fair. The model cannot have learned these rules during training, so any correct answer has to come from the documents.

## The documents

`docs/` holds 18 Markdown files, one per topic: travel, expenses, invoice approval, purchase orders and supplier onboarding, leave, remote work, IT security, device use, onboarding, offboarding, data protection, health and safety, training budget, performance reviews, company car and mobility, meeting rooms and office access, and code of conduct. One extra file, `travel-policy-2023.md`, is an older travel policy marked as replaced.

## The test sets

- `eval/golden_set.csv`: 20 questions, the main set. Types: 10 direct, 2 buried, 2 similar wording, 1 replaced policy, 1 overlap, 1 multi-document, 3 not in the documents.
- `eval/golden_set_hard.csv`: 10 questions in everyday language, with no handbook keywords such as "hotel limit". Types: 5 direct, 1 buried, 1 similar wording, 1 multi-document, 2 not in the documents.

## The traps

The handbook has five deliberate traps, each a place a RAG system can go wrong:

1. **Replaced policy.** `travel-policy-2023.md` gives a Paris hotel limit of €158. The current policy gives €173. The old document is marked as replaced, and a system that finds it gives the wrong number.
2. **Overlap.** `device-use.md` and `it-security-and-passwords.md` both say a lost device must be reported within 4 hours to the IT Service Desk, in slightly different words.
3. **Buried facts.** The leave carry-over rule (up to 6 days, used by 31 March) and the €22 mobile allowance both sit in the middle of long paragraphs.
4. **Similar wording.** The Paris hotel limit (€173 per night) and the Paris meal limit (€37.50 per day) are both "limits" in the same city.
5. **Multi-document.** The total for one night in Paris, hotel plus food, is €210.50. The answer needs both documents.

Questions that the handbook doesn't answer, such as parental leave or pets, test a sixth behaviour: saying "not in the documents" instead of guessing.

## Setup

- The API key lives in `.env` in the main project folder, and is loaded with `python-dotenv`.
- Calls go through the official `mistralai` package. The embedding model is `mistral-embed`, and the chat model is `mistral-small-latest`.
- The chunks are saved to `rag/chunks.json`. This file is generated, and it is listed in `.gitignore`, so it is not committed.

## How to run

1. Install the packages: `pip install -r requirements.txt` (from the main project folder).
2. Make sure `.env` in the main project folder contains your `MISTRAL_API_KEY`.
3. From inside `02-rag-from-scratch`, run `python rag/chunk_and_embed.py` once before running scenario 3. This creates `rag/chunks.json`, which is not committed to git.
4. From inside `02-rag-from-scratch`, run the scenarios, for example `python scenarios/01_no_context.py` or `python scenarios/02_whole_handbook.py`.
5. To use the hard set, pass its file name: `python scenarios/03_rag.py eval/golden_set_hard.csv`. Results are saved next to the question file, with a name that matches it.

## What we did

| Step | File | What it does |
|---|---|---|
| Documents | `docs/*.md` | The 18 handbook files and the traps |
| Question sets | `eval/golden_set.csv`, `eval/golden_set_hard.csv` | The questions and expected answers |
| Chunking and embedding | `rag/chunk_and_embed.py` | Splits the documents into chunks and makes a vector for each chunk |
| Scenario 1 | `scenarios/01_no_context.py` | Questions with no documents |
| Scenario 2 | `scenarios/02_whole_handbook.py` | Questions with the whole handbook in the prompt |
| Scenario 3 | `scenarios/03_rag.py` | Questions with the top 3 chunks in the prompt |

## Decisions and trade-offs

- **Chunk size, about 200 words, broken at paragraph breaks.** Smaller chunks match one topic more precisely. Larger chunks keep more context for each rule. A paragraph is kept whole where possible, and only a very long one is split, at a sentence end, so no sentence is cut in half. The trade-off is that a 200-word target does not fit every rule exactly.
- **No overlap between chunks.** Overlap would keep a fact that falls on a chunk boundary, but it stores more copies and costs more to embed. With 43 chunks, we accepted the risk instead.
- **`mistral-embed`.** Mistral's own embedding model, used for both the chunks and the questions, so the two sets of vectors are comparable. The alternative was a free open-source model run locally, which avoids the API cost but adds set-up work.
- **A JSON file instead of a vector database.** A database such as Chroma or pgvector would scale to large document sets with fast search. For 43 chunks, a JSON file is enough, is easy to read, and needs no extra software. The trade-off is that every search compares the question with every chunk, which will not scale.
- **Cosine similarity, written by hand.** It measures the angle between two vectors, so only their direction matters. The alternative was a library function, which is shorter but hides the calculation.
- **Top 3 chunks.** Three is enough to cover a question that needs two documents, and small enough to keep the prompt short. Top 1 might miss the second document, and top 5 adds cost.

## What I learned

- **Sending everything works, but it gets expensive.** Putting all 18 documents in every prompt answered all 20 questions correctly. It also cost about ten times as much as retrieving three chunks. That gap grows as the handbook grows.
- **Retrieval is the step that decides the answer.** If the right chunk is not in the top 3, the model cannot answer correctly, however well it reads.
- **A model can misread a long document even when it has it.** The whole-handbook run got the approval table wrong on the hard set. The same document, split into smaller chunks, was read correctly.
- **Saying "I don't know" is a separate skill.** Both retrieval runs said "not in the documents" when the answer wasn't there. The no-documents run didn't, and it invented answers.
- **Small test sets can make everything look good.** The main set was easy for retrieval, so 20 of 20 proves less than it seems. I learned to ask what a test does not check.
- **Keep a record of every run.** Logging each run in `experiments.md` made it possible to compare runs later, including the one that cut answers off.

## Results

The full log of every run, with exact settings and output, is in [experiments.md](./experiments.md). The graded answers are in `eval/`.

## Limits

- **One run per scenario.** The results could change with another run, or with a different model version.
- **Self-graded.** I graded every answer myself, using the rules set out in the experiment log. A second grader could disagree on the partial cases.
- **A small handbook.** 18 documents and 43 chunks is small. The cost and retrieval behaviour could be different with thousands of documents.
- **Retrieval was never really tested hard.** Even the reworded questions shared enough words with the handbook for the search to find the right document, so the retrieval result is weaker evidence than the accuracy numbers suggest.

## What I'd do next

- Write questions that share almost no words with the handbook, and see whether retrieval still finds the right chunk.
- Compare top 1, top 3, and top 5 chunks on the same questions, to see the trade-off between cost and accuracy.
- Compare chunk sizes of 100 and 400 words, not only 200.
- Test a larger handbook, to see when sending everything stops being practical and when the search gets slower or less accurate.
