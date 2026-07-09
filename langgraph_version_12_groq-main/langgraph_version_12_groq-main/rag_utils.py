#from langchain.vectorstores import Chroma
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
#from langchain.embeddings import HuggingFaceEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import OpenAIEmbeddings  # Changed from HuggingFaceEmbeddings
#from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
from llms_utils import get_query_from_llm
import os
import logging
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from langchain_ollama import OllamaEmbeddings
load_dotenv()

# # Load API Keys
# api_key = os.getenv("OPENAI_API_KEY")
# if not api_key:
#     raise ValueError("Missing OpenAI API Key")

# # Initialize OpenAI components
# llm = ChatOpenAI(api_key=api_key, model_name="gpt-4",temperature=0.3)

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("Missing Groq API Key")

llm = ChatGroq(api_key=api_key, model_name="llama-3.3-70b-versatile")


#embed_model = OpenAIEmbeddings(api_key=api_key)  # Using OpenAI embeddings instead of HuggingFace
embed_model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
def initialize_vector_store(state):
    """Initialize Chroma vector store and ensure it's populated."""
    persist_directory = r".\chroma_db_v9"

    # Check if ChromaDB directory exists and is not empty
    if not os.path.exists(persist_directory) or not os.listdir(persist_directory):
        print("ChromaDB is empty. Populating with PDF data...")
        process_pdfs()  # Load PDFs only if DB is empty

    # Initialize the vector store with OpenAI embeddings
    vector_store = Chroma(
        embedding_function=embed_model,
        persist_directory=persist_directory
    )

    # Double-check if vector store has data
    if len(vector_store.get()) == 0:
        print("ChromaDB is still empty after initialization.")
        raise ValueError("Vector store has no data.")

    return {**state, "vector_store": vector_store}

def process_pdfs():
    """Load PDFs from a folder, chunk text, embed, and store in ChromaDB."""
    documents = []
    pdf_folder = r"C:/Users/hp/Documents/Indus"
    
    for file in os.listdir(pdf_folder):
        if file.endswith(".pdf"):
            pdf_path = os.path.join(pdf_folder, file)
            loader = PyPDFLoader(pdf_path)
            docs = loader.load()
            documents.extend(docs)
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=30000,
        chunk_overlap=500
    )
    chunked_docs = text_splitter.split_documents(documents)
    
    # Store embeddings in ChromaDB using OpenAI embeddings
    vector_store = Chroma.from_documents(
        documents=chunked_docs,
        embedding=embed_model,
        persist_directory=r".\chroma_db_v9"
    )
    
    print(f"Successfully stored {len(chunked_docs)} chunks in ChromaDB.")

def retrieve(state):
    """Retrieve relevant documents using vector search."""
    question = state["question"]
    retrieved_docs = state["vector_store"].similarity_search(question, k=6)
    return {"context": retrieved_docs}

def generate(state):
    """Generate an answer based on retrieved context."""
    doc_contents = "\n\n".join([doc.page_content for doc in state["context"]])
    history = "\n".join([f"{chat['role']}: {chat['content']}" for chat in state["history"]])
    
    prompt = f"""
        You are an AI assistant answering questions based **ONLY on the given context**.
        If the answer is not found in the provided context, say: "I don't know."
        
        Context:
        {doc_contents}

        **Instruction**: Answer based on BOTH the context and conversation history. 
        If the question refers to prior answers, use them as context.
        Also if asked about faults consider it as reject reason only.
        Question: {state['question']}
        Answer:
    """
    response = llm.invoke(prompt).content.strip()
    return {"answer": response,"history":history}