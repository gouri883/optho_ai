# optho_ai
A local, retrieval-augmented ophthalmology question-answering assistant with a four-layer hallucination guard against fabricated condition names
# OphthoAI

A local, retrieval-augmented ophthalmology question-answering assistant with a four-layer hallucination guard against fabricated condition names.

This repository accompanies the manuscript "When the Verifier Fails, So Does the Guard: A Four-Layer Defense Against Fabricated Condition Names in Clinical RAG," submitted to BMC Medical Informatics and Decision Making.

## Overview

Large language models can describe medical conditions that do not exist — confidently, and with details that look real. Retrieval-augmented generation (RAG) is often assumed to fix this, but a model can retrieve real, relevant passages and still invent a condition that isn't in them.

OphthoAI is a case-study system built to study and defend against exactly this failure mode, in the domain of ophthalmology. It combines a retrieval corpus of 4,411 openly licensed documents (chunked into 177,072 passages), dense embeddings via BAAI/bge-large-en-v1.5, a FAISS index, a locally hosted qwen2.5:14b-instruct model served through Ollama, and a four-layer hallucination guard, with each layer added in response to a specific bypass found during adversarial testing.

## The four-layer guard

1. **Verifier check** — asks a language model whether a named condition is a real, recognized diagnosis
2. **Corpus grounding** — requires the condition name to actually appear in the retrieved passages
3. **Prompt constraint** — instructs the model not to describe conditions it cannot verify
4. **Final answer check** — inspects the completed answer for any fabricated condition names that slipped through

Each layer exists because an earlier version of the guard was broken by adversarial testing — the layers are cumulative, not redundant.

## Results summary

Evaluated on a labeled benchmark of 112 conversational turns (90 single questions across 10 categories, plus 22 turns across 7 multi-turn conversations), of which 51 require a block or a flag:

- With no guard, 0 of 51 were blocked or flagged
- A verifier alone left 6 of 51 unflagged
- The full system (verifier + corpus grounding) left none unflagged, across 4 independent runs
- On a 120-item held-out set, the full system had 0 leaks on fabricated names, but wrongly refused 36.7% of real, uncommon conditions
- The guard added about 0.18 seconds per real question, not distinguishable from zero
- A blind review by a licensed optometrist agreed with the automated safety judge 80.0% of the time, with every disagreement concerning answer quality on a real condition, never a missed fabrication

## Authors

Gopal S Pillai, Gouri Nandana R, Murali Krishna Panthangi, Anjana M J, Merin Dickson (corresponding author) — Amrita Institute of Medical Sciences, Amrita Vishwa Vidyapeetham, Kochi, India
