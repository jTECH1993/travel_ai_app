import os
from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import CharacterTextSplitter
from .config import RAG_DATA_PATH

def initialize_rag():
    os.makedirs(os.path.dirname(RAG_DATA_PATH), exist_ok=True)
    
    if not os.path.exists(RAG_DATA_PATH):
        return lambda query: "Safety guide not initialized yet."
        
    loader = TextLoader(RAG_DATA_PATH)
    documents = loader.load()
    
    text_splitter = CharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = text_splitter.split_documents(documents)
    
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    vectorstore = FAISS.from_documents(docs, embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 2})
    
    return retriever

_retriever = None

def travel_safety_rag_tool(query: str) -> str:
    """
    Answer travel safety, packing, airport, document, and emergency checklist questions 
    from local document travel_safety_guide.txt.
    """
    global _retriever
    if _retriever is None:
        _retriever = initialize_rag()
        
    try:
        if callable(_retriever) and not hasattr(_retriever, 'invoke'):
            return _retriever(query)
            
        results = _retriever.invoke(query)
        context = "\n\n".join([doc.page_content for doc in results])
        
        return f"Found the following safety information:\n{context}"
    except Exception as e:
        return f"Error accessing safety guide: {str(e)}"
