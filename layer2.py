# ============================================================
# LAYER 2 — Fixed for Streamlit Cloud
# ============================================================
import os, json, requests
from dotenv import load_dotenv
from layer1 import load_graph, get_context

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
        "max_tokens": 500
    }
    response = requests.post(url, headers=headers, json=payload, timeout=30)
    return response.json()["choices"][0]["message"]["content"]

def detect_gaps(user_question, context):
    q_lower = user_question.lower()
    ctx_lower = context.lower()
    gaps = []
    if "name:" not in ctx_lower: gaps.append("name")
    if "city:" not in ctx_lower: gaps.append("city")
    if "current role:" not in ctx_lower: gaps.append("current role")
    if any(w in q_lower for w in ["mba", "college", "study", "course", "degree"]):
        if "experience:" not in ctx_lower: gaps.append("years of experience")
        if "salary:" not in ctx_lower: gaps.append("current salary")
        if "budget" not in ctx_lower: gaps.append("education budget")
    elif any(w in q_lower for w in ["invest", "stock", "sip", "fd", "save", "mutual"]):
        if "salary:" not in ctx_lower: gaps.append("current salary/income")
    elif any(w in q_lower for w in ["job", "switch", "company", "career", "hire"]):
        if "experience:" not in ctx_lower: gaps.append("years of experience")
        if "salary:" not in ctx_lower: gaps.append("current salary")
    return gaps

def generate_questions(user_question, context):
    prompt = f"""You are a personal advisor that breaks down complex life questions.

User Profile:
{context}

User Question: {user_question}

Generate exactly 4 specific sub-questions that need web research to answer this question FOR THIS SPECIFIC USER.
Rules:
- Use the user's ACTUAL details in sub-questions
- Make sub-questions specific enough to get useful search results
- Include the current year 2026 where relevant
- NEVER include the user's actual name in sub-questions

Return ONLY a numbered list:
1. [specific sub-question]
2. [specific sub-question]
3. [specific sub-question]
4. [specific sub-question]"""

    try:
        response = call_hf(prompt)
        questions = []
        for line in response.strip().split('\n'):
            line = line.strip()
            if line and line[0].isdigit() and '.' in line:
                q = line.split('.', 1)[1].strip().strip('"').strip("'")
                if q and len(q) > 10:
                    questions.append(q)
        if len(questions) >= 2:
            return questions[:4]
        return fallback_questions(user_question, context)
    except:
        return fallback_questions(user_question, context)

def fallback_questions(user_question, context):
    ctx = {}
    for line in context.split('\n'):
        if ':' in line:
            k, v = line.split(':', 1)
            ctx[k.strip().lower()] = v.strip()
    q      = user_question.lower()
    role   = ctx.get('current role', 'professional')
    salary = ctx.get('salary', '')
    city   = ctx.get('city', 'India')
    exp    = ctx.get('experience', '')
    skills = ctx.get('skills', '')
    goal   = ctx.get('goals', '')

    travel_places = ["manali","goa","shimla","leh","ladakh","kerala","rajasthan",
        "ooty","darjeeling","rishikesh","jaipur","mumbai","bangalore","delhi",
        "andaman","spiti","coorg","munnar","udaipur","agra","kashmir",
        "thailand","bali","dubai","singapore","maldives","europe","japan"]
    destination = next((d for d in travel_places if d in q), None)

    if destination or any(w in q for w in ["go to","visit","travel","trip","vacation","holiday","tour","trek"]):
        dest = destination or "the destination"
        return [
            f"Best time to visit {dest} in 2026",
            f"Total trip cost to {dest} from {city} for 3-5 days",
            f"Top things to do in {dest}",
            f"Is {dest} safe to visit right now?"
        ]
    if any(w in q for w in ['mba','college','university','study','masters']):
        return [
            f"Is MBA worth it for a {role} with {exp} experience earning {salary} in 2026?",
            f"Best MBA programs in India for {goal or 'career growth'} under budget",
            f"MBA vs direct job switch ROI for {role} in India 2026?",
            f"Alternatives to MBA for {role} in 2026"
        ]
    if any(w in q for w in ['job','switch','company','career change','resign']):
        return [
            f"Average salary for {role} with {exp} experience in {city} 2026",
            f"Best companies hiring {role} in {city} 2026",
            f"Skills needed for {role} to get 50% salary hike",
            f"How to switch from {role} to {goal or 'better role'}"
        ]
    if any(w in q for w in ['salary','hike','raise','pay','compensation','ctc']):
        return [
            f"Market salary for {role} with {exp} in {city} 2026",
            f"Salary hike when switching jobs as {role}",
            f"Top paying companies for {role} in India 2026",
            f"How to negotiate salary as {role}"
        ]
    if any(w in q for w in ['invest','stock','mutual fund','sip','fd','save','insurance']):
        return [
            f"Best investment options for {salary} salary in India 2026",
            f"SIP vs FD vs stocks for {salary} salary 2026",
            f"How much should {role} earning {salary} invest monthly?",
            f"Tax saving investments for salaried person India 2026"
        ]
    return [
        f"Key considerations for: {user_question}",
        f"Best approach for {role} in {city}: {user_question}",
        f"Pros and cons of: {user_question} for someone earning {salary}",
        f"Step by step guide: {user_question} India 2026"
    ]

def enrich_question(user_question):
    graph   = load_graph()
    context = get_context(graph)
    if not context.strip():
        return []
    gaps = detect_gaps(user_question, context)
    return generate_questions(user_question, context)
