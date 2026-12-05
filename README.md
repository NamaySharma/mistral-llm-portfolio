# Mistral LLM Portfolio

## Overview
LLM-based projects highlighting core concepts in production AI —> built on the Mistral API (LLM basics, RAG, OCR workflows). Each project includes an experiments log and plain-language write-ups of what I learned, built step by step with Claude Code.

## Projects
| # | Project | What it does | Concepts |
|---|---------|---------------|----------|
| 01 | [LLM Lab](./01-llm-lab) | A small lab that calls Mistral models and runs controlled experiments — comparing models, temperatures, prompts, structured outputs and tool use | tokens, sampling, system prompts, structured outputs, function calling, hallucination |
| 02 | [RAG from Scratch](./02-rag-from-scratch) | An assistant that answers questions over a fictional company's employee handbook, with citations. It compares no documents, the whole handbook, and retrieval of the top 3 chunks, and finds retrieval matches the whole handbook at about a tenth of the cost | embeddings, chunking, retrieval, grounding, evals |
| 03 | [Invoice OCR Workflow](./03-invoice-ocr-workflow) | A pipeline that reads supplier invoices with OCR, extracts the fields with a small model, and checks them with plain rules from the company's policies. On 15 test invoices it made 15 of 15 correct decisions and approved none of the 7 bad ones. Rules, not AI, make the decision | OCR, structured extraction, guardrails, human-in-the-loop, business case |

## Tools
- Python 
- Mistral API (Studio) 
- Claude Code