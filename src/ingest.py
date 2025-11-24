from config import settings
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
import shutil
import os



def create_vector_db() -> int:
    if not os.path.exists(settings.DATA_DIR):
        os.makedirs(settings.DATA_DIR)
        print(f"{settings.DATA_DIR} created")
        return

    print("Loading Documents....")
    loader = DirectoryLoader(settings.DATA_DIR, glob="*.txt", loader_cls=TextLoader)
    documents = loader.load()
    if not documents:
        print("No documents found")
        return

    print(f"Splitting {len(documents)} documents...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n", "\n\n", " ", ""]
    )
    chunks = splitter.split_documents(documents)

    print(f"created {len(chunks)} text chunks.")

    print(f"initializing embedding model{settings.EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL)

    if os.path.exists(settings.DB_DIR):
        shutil.rmtree(settings.DB_DIR)

    print("Creating VectorDataBase....")

    Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=settings.DB_DIR
    )

    print(f"Created {len(chunks)} vector documents.")
    return len(documents)


if __name__ == "__main__":
    create_vector_db()