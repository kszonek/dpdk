from llama_index.core import VectorStoreIndex, SimpleDirectoryReader
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
import os

# Adjust to your repo path
REPO_PATH = os.path.dirname(__file__)

# Load files
documents = SimpleDirectoryReader(REPO_PATH, recursive=True).load_data()

# Local LLM via Ollama
llm = Ollama(model="llama3")

# Local embeddings (no OpenAI)
embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")

# Create index
index = VectorStoreIndex.from_documents(documents, embed_model=embed_model)

# Save to disk
index.storage_context.persist(persist_dir="./repo_index")
