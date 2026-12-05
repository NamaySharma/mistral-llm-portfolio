# CLAUDE.md

## Project
LLM portfolio: three small Python projects built on the Mistral API. Each project shows one core idea from production AI.

Each project lives in its own folder:
- `01-llm-lab/`: calling Mistral models and running controlled experiments
- `02-rag-from-scratch/`: answering questions over documents with retrieval
- `03-invoice-ocr-workflow/`: turning invoices into validated structured data

## Roles
- Claude Code writes all code. Icarus does not write Python.
- Icarus reviews every file and explains it back in their own words before we move on.
- If Icarus can't explain a file, Claude Code explains it again more simply. The file is not finished until they can.

## Coding rules
- Python only.
- Keep code as simple as possible: short scripts, no classes, no clever tricks or one-liners.
- Every line gets a plain-English comment saying what it does and why. The "why" matters more than the "what".
- When choosing a library or approach, give the reason in a comment or in chat, and name the main alternative that was not picked.
- Print results to the terminal so experiments are visible.

## Mistral API
- Use the official `mistralai` package for all API calls.
- Load the key with `python-dotenv` (`load_dotenv()`).
- Keep token use low: send only the text a call needs, set `max_tokens`, and use the smallest model that does the job.

## API and secrets
- The API key lives in `.env` as `MISTRAL_API_KEY`.
- Never hardcode the key, print it, or commit it.
- `.env.example` is the committed template. It lists every required key with an empty value. Keep it up to date whenever a new key is needed.
- Before any commit, check that `.env` is not staged. It is already listed in `.gitignore`.

## Project notes (portfolio requirement)
Each project folder must contain:
- `README.md`: what the project does and what was learned, written in Icarus's own words.
- `experiments.md`: a table of each experiment: what was changed, what happened, and what it showed.

These two files are part of the deliverable. A project is not finished without them.

## Setup
- Run scripts from VS Code's PowerShell terminal, from inside the project folder: `python script_name.py`
- Install packages with `pip install package_name`, then add the package to `requirements.txt`.

## Structure
```
.env                    # secret, never committed
.env.example            # committed template of required keys
.gitignore
README.md
requirements.txt
01-llm-lab/
    README.md
    experiments.md
02-rag-from-scratch/
    README.md
    experiments.md
03-invoice-ocr-workflow/
    README.md
    experiments.md
```
- Do not create new top-level files or folders without asking first.
