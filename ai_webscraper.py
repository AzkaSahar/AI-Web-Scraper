import requests
from bs4 import BeautifulSoup
import streamlit as st
from langchain_ollama import OllamaLLM
import faiss
import numpy as np
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.text_splitter import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain.schema import Document

llm=OllamaLLM(model="mistral")
embeddings= HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
index= faiss.IndexFlatL2(384)
vector_Store={}
def scrape_Web(url):
    try:
        st.write(f"Scraping website {url}")
        headers={"User-Agent":"Mozilla/5.0"}
        response=requests.get(url,headers=headers)
        if response.status_code != 200:
            return f"▲ Failed to fetch {url}"
        # Extract text content
        soup = BeautifulSoup (response.text, "html.parser") 
        paragraphs = soup.find_all("p")
        text="".join([p.get_text() for p in paragraphs])
        return text[:5000] # Limit characters to avoid overloading AI 
    except Exception as e:
        return f"Error: {str(e)}"

def store(text,url):
    global index,vector_Store
    st.write("Storing in faiss...")
    splitter=CharacterTextSplitter(chunk_size=500,chunk_overlap=100)
    texts=splitter.split_text(text)

    vectors=embeddings.embed_documents(texts)
    vectors=np.array(vectors,dtype=np.float32)

    index.add(vectors)
    vector_Store[len(vector_Store)]=(url,texts)
    return "Data stored successfully"

def retrieve_and_answer(query):
    global index,vector_Store
    query_Vector=np.array(embeddings.embed_query(query),dtype=np.float32).reshape(1,-1)

    D,I=index.search(query_Vector,k=2)
    context=""
    for idx in I[0]:
        if idx in vector_Store:
            context+=" ".join(vector_Store[idx][1])+"\n\n"
    if not context:
        return "No data found"
    return llm.invoke(f"Based on the following context, answer the question:\n\n{context}\n\nQuestion: {query}\nAnswer: ")


# Streamlit Web UI
st.title("AI-Powered Web Scraper")
st.write("Enter a website URL below and get a summarized version!")

url=st.text_input("Enter website url")
if url:
    content= scrape_Web(url)
    if "▲ Failed" in content or "Error" in content:
        st.write(content)
    else:
        store_message=store(content,url)    
        st.write(store_message)
# User input for Q&A

query= st.text_input("? Ask a question based on stored content:") 
if query:
    answer = retrieve_and_answer(query)
    st.subheader(" AI Answer:")
    st.write(answer)