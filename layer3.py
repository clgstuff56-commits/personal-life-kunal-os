# ============================================================
# LAYER 3 — Fixed for Streamlit Cloud
# ============================================================
import os
from dotenv import load_dotenv
from tavily import TavilyClient
from layer1 import load_graph, get_context
from layer2 import enrich_question

load_dotenv()

def get_secret(key):
    try:
        import streamlit as st
        return st.secrets.get(key) or os.getenv(key)
    except:
        return os.getenv(key)

client = TavilyClient(api_key=get_secret("TAVILY_API_KEY"))

def search_question(question):
    try:
        result = client.search(query=question, search_depth="basic", max_results=3)
        return [{"title": r.get("title",""), "url": r.get("url",""), "content": r.get("content","")[:300]}
                for r in result.get("results", [])]
    except:
        return []

def research(questions):
    all_results = {}
    for question in questions:
        all_results[question] = search_question(question)
    return all_results
