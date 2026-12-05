# Mistral LLM Portfolio

## Overview
LLM-based projects highlighting core concepts in production AI —> built on the Mistral API (LLM basics, RAG, Document AI). Each project includes an experiments log and plain-language write-ups of what I learned, built step by step with Claude Code.

## Projects
| # | Project | What it does | Concepts |
|---|---------|---------------|----------|
| 01 | [LLM Lab](./01-llm-lab) | A small lab that calls Mistral models and runs controlled experiments — comparing models, temperatures, prompts, structured outputs and tool use | tokens, sampling, system prompts, structured outputs, function calling, hallucination |
| 02 | [RAG from Scratch](./02-rag-from-scratch) | An assistant that answers questions over a fictional company's employee handbook, with citations. It compares no documents, the whole handbook, and retrieval of the top 3 chunks, and finds retrieval matches the whole handbook at about a tenth of the cost | embeddings, chunking, retrieval, grounding, evals |
| 03 | [Invoice Document AI](./03-invoice-document-ai) | A proof-of-value pipeline that turns supplier invoices into validated structured data, routing only uncertain ones to a human | OCR, structured extraction, guardrails, human-in-the-loop, business case |

## Tools
- Python 
- Mistral API (Studio) 
- Claude Code