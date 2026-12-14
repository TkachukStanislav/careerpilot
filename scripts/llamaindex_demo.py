from llama_index.core import Document, VectorStoreIndex
from llama_index.embeddings.text_embeddings_inference import TextEmbeddingsInference

# той самий наш TEI-контейнер рахує вектори
embed_model = TextEmbeddingsInference(model_name="local-tei", base_url="http://localhost:8080")

documents = [
    Document(text="John знає PostgreSQL і FastAPI."),
    Document(text="Mary малює інтерфейси у Figma."),
    Document(text="Помилка E1047: закінчився термін дії токена."),
]

index = VectorStoreIndex.from_documents(documents, embed_model=embed_model)   # нарізав і порахував
retriever = index.as_retriever(similarity_top_k=1)                            # шукач, топ-1

for result in retriever.retrieve("Хто працює з базами даних?"):
    print(result.score, result.node.text)
