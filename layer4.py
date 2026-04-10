# ============================================================
# LAYER 4 — Fixed for Streamlit Cloud
# ============================================================
import os, re
from dotenv import load_dotenv
from layer1 import load_graph, get_context
from layer2 import enrich_question
from layer3 import research

load_dotenv()

def score_result(result, context):
    score = 5
    content = (result["title"] + " " + result["content"]).lower()
    ctx = {}
    for line in context.split('\n'):
        if ':' in line:
            k, v = line.split(':', 1)
            ctx[k.strip().lower()] = v.strip().lower()

    city   = ctx.get('city', '')
    goal   = ctx.get('goals', '')
    role   = ctx.get('current role', '')
    constraints = ctx.get('constraints', '')

    if city and city.lower() in content: score += 2
    if 'india' in content or 'indian' in content: score += 1
    if '2024' in content or '2025' in content or '2026' in content: score += 1
    if goal:
        for word in goal.lower().split():
            if len(word) > 4 and word in content:
                score += 1
                break
    if role and role.lower() in content: score += 1

    budget_match = re.search(r'budget[:\s]+(\d+)', constraints)
    if budget_match:
        budget = int(budget_match.group(1))
        for price in re.findall(r'(\d+)\s*lakh', content):
            if int(price) > budget * 2:
                score -= 3
                break

    if any(y in content for y in ['2019','2018','2017']): score -= 1
    if any(w in content for w in ["generally","typically","usually","it depends"]): score -= 1

    return max(0, min(10, score))

def filter_results(all_results, context):
    scored = []
    for question, results in all_results.items():
        for result in results:
            score = score_result(result, context)
            scored.append({
                "question": question,
                "title":    result["title"],
                "url":      result["url"],
                "content":  result["content"],
                "score":    score
            })
    scored.sort(key=lambda x: x["score"], reverse=True)
    return [r for r in scored if r["score"] >= 4]
