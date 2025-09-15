from llama_index.core import StorageContext, load_index_from_storage, Settings
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

# Ensure runtime uses local models too
Settings.llm = Ollama(model="llama3")
Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")

storage = StorageContext.from_defaults(persist_dir="./repo_index")
index = load_index_from_storage(storage)
qe = index.as_query_engine(streaming=False)

print("Ask about your repo. Type 'exit' to quit.")
while True:
    q = input("> ").strip()
    if q.lower() in {"exit", "quit"}:
        break
    try:
        resp = qe.query(q)
        print(str(resp))
    except Exception as e:
        print(f"Error: {e}")
