#!/bin/bash -e

# VENV
python3 -m venv .venv
source .venv/bin/activate

# Deps
pip install -U \
  llama-index \
  llama-index-readers-file \
  llama-index-llms-ollama \
  llama-index-embeddings-huggingface \
  transformers

# webui deps
pip install -U \
  fastapi \
  uvicorn

# torch vision to run on cpu, can be used with GPU as well, not tested yet
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Install ollama (ubuntu 24.04 was tested)
sudo snap install ollama
# Pull model
ollama pull llama3
