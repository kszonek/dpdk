#!/bin/bash

# VENV
python3 -m venv .venv
source .venv/bin/activate

# Deps
pip install llama-index llama-index-readers-file llama-index-llms-ollama
pip install -U \
  llama-index \
  llama-index-llms-ollama \
  llama-index-embeddings-huggingface \
  transformers
pip install transformers torch

# Install ollama (ubunut 24.04 was tested)
sudo snap install ollama

# Pull model
ollama pull llama3
