# ============================================================
# LAYER 5 — Fixed for Streamlit Cloud
# ============================================================
import os, re, requests
from dotenv import load_dotenv
from layer1 import load_graph, get_context
from layer2 import enrich_question
from layer3 import research
from layer4 import filter_results

load_dotenv()

def get_secret(key):
    try:
        import streamlit as st
        return st.secrets.get(key) or os.getenv(key)
    except:
        return os.getenv(key)

HF_API_KEY = get_secret("HF_API_KEY")

def call_hf(prompt):
    url = "https://router.huggingface.co/v1/chat/completions"
    headers = {"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "meta-llama/Llama-3.1-8B-Instruct:cerebras",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 800
    }
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    return response.json()["choices"][0]["message"]["content"]

def compile_with_ai(user_question, context, filtered_results):
    research_text = ""
    for i, r in enumerate(filtered_results[:6], 1):
        research_text += f"\nSource {i} [{r['score']}/10]: {r['title']}\n{r['content'][:200]}\n"

    q_lower = user_question.lower()
    if any(w in q_lower for w in ["go to","visit","travel","trip","vacation","manali","goa","trek","tour"]):
        focus = "This is a TRAVEL question. Give travel advice — cost, timing, what to do. No career advice."
    elif any(w in q_lower for w in ["invest","stock","mutual fund","sip","fd","loan"]):
        focus = "This is a FINANCE question. Give financial advice based on user's salary."
    elif any(w in q_lower for w in ["gym","diet","workout","health","weight","fitness"]):
        focus = "This is a HEALTH question. Give practical health advice."
    else:
        focus = "This is a CAREER/LIFE question. Give career advice specific to user's profile."

    prompt = f"""You are a personal life advisor.

User Profile:
{context}

User Question: {user_question}

{focus}

Research:
{research_text}

Give a specific recommendation. Format exactly like this:

RECOMMENDATION: [Yes/No/Maybe + one line summary]

REASONS:
1. [Reason specific to user]
2. [Reason specific to user]
3. [Reason specific to user]

BEST PATH FOR YOU:
1. [Specific step]
2. [Specific step]
3. [Specific step]

RISKS TO CONSIDER:
- [Risk]
- [Risk]

Use the user's actual details throughout."""

    try:
        response = call_hf(prompt)
        if response and len(response) > 100:
            return response
    except:
        pass
    return None

def compile_decision(user_question, filtered_results, context):
    answer = compile_with_ai(user_question, context, filtered_results)
    if not answer:
        ctx = {}
        for line in context.split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                ctx[k.strip().lower()] = v.strip()
        name   = ctx.get('name', 'You')
        role   = ctx.get('current role', 'professional')
        salary = ctx.get('salary', '')
        city   = ctx.get('city', '')
        answer = f"RECOMMENDATION: Based on your profile as {role} in {city} earning {salary}\n\n"
        for i, r in enumerate(filtered_results[:5], 1):
            answer += f"{i}. {r['title']} [{r['score']}/10]\n   {r['content'][:150]}...\n   {r['url']}\n\n"
    return answer

def run_pipeline(user_question):
    graph   = load_graph()
    context = get_context(graph)
    if not context.strip():
        return "Please complete your profile first."
    questions   = enrich_question(user_question)
    all_results = research(questions)
    filtered    = filter_results(all_results, context)
    return compile_decision(user_question, filtered, context)
