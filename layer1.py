# ============================================================
# LAYER 1 — Fixed for Streamlit Cloud
# Reads secrets from st.secrets (cloud) or .env (local)
# ============================================================

import os
import re
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ─── Read keys — works on both local and Streamlit Cloud ─────
def get_secret(key):
    try:
        import streamlit as st
        return st.secrets.get(key) or os.getenv(key)
    except:
        return os.getenv(key)

NEO4J_URI      = get_secret("NEO4J_URI")
NEO4J_USERNAME = get_secret("NEO4J_USERNAME")
NEO4J_PASSWORD = get_secret("NEO4J_PASSWORD")

LOCAL_GRAPH_FILE = "personal_graph.json"
USE_NEO4J = True
driver = None

def get_driver():
    global driver, USE_NEO4J
    if not USE_NEO4J:
        return None
    if driver is None:
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(
                NEO4J_URI,
                auth=(NEO4J_USERNAME, NEO4J_PASSWORD),
                max_connection_lifetime=200
            )
            with driver.session() as session:
                session.run("RETURN 1")
        except Exception as e:
            USE_NEO4J = False
            driver = None
            return None
    return driver

def close_driver():
    global driver
    if driver:
        driver.close()
        driver = None

def test_connection():
    d = get_driver()
    return d is not None

def save_to_json(graph):
    try:
        graph["meta"]["updated_at"] = datetime.now().isoformat()
        with open(LOCAL_GRAPH_FILE, 'w') as f:
            json.dump(graph, f, indent=2)
        return True
    except:
        return False

def load_from_json():
    try:
        if os.path.exists(LOCAL_GRAPH_FILE):
            with open(LOCAL_GRAPH_FILE, 'r') as f:
                return json.load(f)
    except:
        pass
    return empty_graph()

def save_to_neo4j(graph):
    try:
        d = get_driver()
        if not d:
            return save_to_json(graph)
        with d.session() as session:
            name = graph["person"].get("name", "User")
            session.run("""
                MERGE (p:Person {id: 'main_user'})
                SET p.name=$name, p.age=$age, p.gender=$gender, p.updated_at=$updated_at
            """, name=name, age=graph["person"].get("age"),
                 gender=graph["person"].get("gender"),
                 updated_at=datetime.now().isoformat())

            if graph["location"].get("city"):
                session.run("""
                    MERGE (p:Person {id: 'main_user'})
                    MERGE (c:City {name: $city})
                    MERGE (p)-[:LOCATED_IN]->(c)
                """, city=graph["location"]["city"])

            if graph["work"].get("company"):
                session.run("""
                    MERGE (p:Person {id: 'main_user'})
                    MERGE (co:Company {name: $company})
                    MERGE (p)-[:WORKS_AT]->(co)
                """, company=graph["work"]["company"])

            for field in ["role", "salary", "experience"]:
                if graph["work"].get(field):
                    session.run(f"""
                        MERGE (p:Person {{id: 'main_user'}})
                        SET p.{field} = $val
                    """, val=graph["work"][field])

            if graph["education"].get("degree"):
                session.run("""
                    MERGE (p:Person {id: 'main_user'})
                    MERGE (d:Degree {name: $degree})
                    MERGE (p)-[:HAS_DEGREE]->(d)
                """, degree=graph["education"]["degree"])

            for skill in graph["skills"]:
                session.run("""
                    MERGE (p:Person {id: 'main_user'})
                    MERGE (s:Skill {name: $skill})
                    MERGE (p)-[:HAS_SKILL]->(s)
                """, skill=skill)

            for goal in graph["goals"]:
                session.run("""
                    MERGE (p:Person {id: 'main_user'})
                    MERGE (g:Goal {text: $goal})
                    MERGE (p)-[:HAS_GOAL]->(g)
                """, goal=goal)

        save_to_json(graph)
        return True
    except Exception as e:
        return save_to_json(graph)

def load_from_neo4j():
    graph = empty_graph()
    try:
        d = get_driver()
        if not d:
            return load_from_json()
        with d.session() as session:
            result = session.run("MATCH (p:Person {id: 'main_user'}) RETURN p LIMIT 1")
            record = result.single()
            if not record:
                return load_from_json()
            p = record["p"]
            if p.get("name"):       graph["person"]["name"]     = p["name"]
            if p.get("age"):        graph["person"]["age"]      = p["age"]
            if p.get("gender"):     graph["person"]["gender"]   = p["gender"]
            if p.get("role"):       graph["work"]["role"]       = p["role"]
            if p.get("salary"):     graph["work"]["salary"]     = p["salary"]
            if p.get("experience"): graph["work"]["experience"] = p["experience"]

            r = session.run("MATCH (p:Person {id:'main_user'})-[:LOCATED_IN]->(c:City) RETURN c.name AS city LIMIT 1").single()
            if r: graph["location"]["city"] = r["city"]

            r = session.run("MATCH (p:Person {id:'main_user'})-[:WORKS_AT]->(co:Company) RETURN co.name AS company LIMIT 1").single()
            if r: graph["work"]["company"] = r["company"]

            r = session.run("MATCH (p:Person {id:'main_user'})-[:HAS_DEGREE]->(d:Degree) RETURN d.name AS degree LIMIT 1").single()
            if r: graph["education"]["degree"] = r["degree"]

            skills = session.run("MATCH (p:Person {id:'main_user'})-[:HAS_SKILL]->(s:Skill) RETURN s.name AS skill")
            graph["skills"] = [r["skill"] for r in skills]

            goals = session.run("MATCH (p:Person {id:'main_user'})-[:HAS_GOAL]->(g:Goal) RETURN g.text AS goal")
            graph["goals"] = [r["goal"] for r in goals]

        save_to_json(graph)
        return graph
    except:
        return load_from_json()

def empty_graph():
    return {
        "meta":         {"created_at": datetime.now().isoformat(), "updated_at": datetime.now().isoformat()},
        "person":       {},
        "work":         {},
        "location":     {},
        "education":    {},
        "skills":       [],
        "goals":        [],
        "constraints":  [],
        "decisions":    [],
        "interactions": []
    }

def save_graph(graph):
    return save_to_neo4j(graph)

def load_graph():
    return load_from_neo4j()

def get_context(graph):
    context = []
    p, w, l, e = graph["person"], graph["work"], graph["location"], graph["education"]
    if p.get("name"):        context.append(f"Name: {p['name']}")
    if p.get("age"):         context.append(f"Age: {p['age']}")
    if l.get("city"):        context.append(f"City: {l['city']}")
    if w.get("company"):     context.append(f"Company: {w['company']}")
    if w.get("role"):        context.append(f"Current Role: {w['role']}")
    if w.get("salary"):      context.append(f"Salary: {w['salary']}")
    if w.get("experience"):  context.append(f"Experience: {w['experience']}")
    if e.get("degree"):      context.append(f"Degree: {e['degree']}")
    if graph["skills"]:      context.append(f"Skills: {', '.join(graph['skills'])}")
    if graph["goals"]:       context.append(f"Goals: {'; '.join(graph['goals'])}")
    if graph["constraints"]: context.append(f"Constraints: {'; '.join(graph['constraints'])}")
    return "\n".join(context)

def get_summary(graph):
    parts = []
    if graph["person"].get("name"):   parts.append(graph["person"]["name"])
    if graph["person"].get("age"):    parts.append(f"{graph['person']['age']} years old")
    if graph["location"].get("city"): parts.append(f"based in {graph['location']['city']}")
    if graph["work"].get("role"):     parts.append(f"works as {graph['work']['role']}")
    if graph["work"].get("salary"):   parts.append(f"earning {graph['work']['salary']}")
    if graph["goals"]:                parts.append(f"goal: {graph['goals'][0]}")
    return " | ".join(parts) if parts else "No profile yet"

def show_graph(graph):
    import streamlit as st
    st.write("**👤 Personal:**", graph["person"])
    st.write("**📍 Location:**", graph["location"])
    st.write("**💼 Work:**", graph["work"])
    if graph["skills"]: st.write("**🛠️ Skills:**", ", ".join(graph["skills"]))
    if graph["goals"]:  st.write("**🎯 Goals:**", graph["goals"])

SKIP_WORDS = {
    "i", "my", "me", "am", "is", "was", "the", "a", "an", "in", "at",
    "from", "with", "and", "or", "but", "not", "be", "to", "of", "for",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "need", "want", "like",
    "currently", "working", "living", "staying", "based", "located",
    "yes", "no", "ok", "okay", "sure", "right", "just", "also",
    "looking", "trying", "planning", "thinking", "considering",
    "ai", "ml", "ok", "interested", "confused", "good", "tired",
    "sick", "busy", "free", "new", "old", "hi", "hello", "hey",
    "please", "thanks", "thank", "help", "know", "think", "feel",
    "get", "got", "getting", "make", "made", "go", "going", "gone",
    "come", "came", "see", "saw", "seen", "tell", "told", "said",
    "data", "science", "engineer", "developer", "manager", "analyst"
}

def extract(message, graph):
    found = []
    text = message.lower().strip()

    # ── Role (before name so "i am ai engineer" → role not name) ──
    role_patterns = [
        r"(?:i am|i'm|i work as|working as|my role is|i am a|i'm a)\s+(?:a\s+|an\s+)?([a-zA-Z\s]+(?:engineer|developer|manager|analyst|designer|scientist|researcher|consultant|intern|fresher|student|founder|ceo|cto|architect|lead|head|officer|specialist)[a-zA-Z\s]*)",
        r"(?:i am|i'm)\s+(?:an?\s+)?([a-zA-Z]+\s+(?:engineer|developer|manager|analyst|researcher))",
    ]
    for pattern in role_patterns:
        match = re.search(pattern, text)
        if match:
            role = match.group(1).strip().title()
            if len(role) > 3:
                graph["work"]["role"] = role
                found.append(f"Role: {role}")
                break

    # ── Name ─────────────────────────────────────────────────
    name_patterns = [
        r"(?:my name is|i am|i'm|call me|name's)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
        r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)$",
    ]
    for pattern in name_patterns:
        match = re.search(pattern, message)
        if match:
            name = match.group(1).strip()
            words = name.split()
            if all(w.lower() not in SKIP_WORDS for w in words) and len(name) > 2:
                if not graph["work"].get("role") or name.lower() not in graph["work"].get("role", "").lower():
                    graph["person"]["name"] = name
                    found.append(f"Name: {name}")
                    break

    # ── Age ──────────────────────────────────────────────────
    age_patterns = [
        r"(?:i am|i'm|age is|aged?)\s+(\d{2})\s*(?:years?\s*old)?",
        r"(\d{2})\s*(?:years?\s*old|yr)",
        r"^(\d{2})$"
    ]
    for pattern in age_patterns:
        match = re.search(pattern, text)
        if match:
            age = int(match.group(1))
            if 15 <= age <= 65:
                graph["person"]["age"] = age
                found.append(f"Age: {age}")
                break

    # ── City ─────────────────────────────────────────────────
    cities = [
        "jaipur", "mumbai", "delhi", "bangalore", "bengaluru", "hyderabad",
        "pune", "chennai", "kolkata", "ahmedabad", "surat", "lucknow",
        "kanpur", "nagpur", "indore", "bhopal", "patna", "noida",
        "gurgaon", "gurugram", "chandigarh", "coimbatore", "kochi",
        "visakhapatnam", "vadodara", "agra", "varanasi", "rajkot",
        "meerut", "nashik", "jodhpur", "udaipur", "dehradun",
        "mysore", "mysuru", "mangalore", "aurangabad", "ranchi",
        "new york", "london", "dubai", "singapore", "toronto",
        "berlin", "amsterdam", "sydney", "melbourne"
    ]
    city_pattern = r"(?:in|from|at|based in|living in|located in|staying in)\s+([a-z\s]+?)(?:\s*,|\s*\.|$)"
    match = re.search(city_pattern, text)
    if match:
        city_candidate = match.group(1).strip()
        if city_candidate in cities:
            graph["location"]["city"] = city_candidate.title()
            found.append(f"City: {city_candidate.title()}")
    if not graph["location"].get("city"):
        for city in cities:
            if city in text:
                graph["location"]["city"] = city.title()
                found.append(f"City: {city.title()}")
                break

    # ── Salary ───────────────────────────────────────────────
    salary_patterns = [
        r"(\d+(?:\.\d+)?)\s*(?:lpa|l\.p\.a|lakhs?\s*per\s*annum|lakhs?\s*p\.a)",
        r"salary\s*(?:is\s*)?(?:rs\.?\s*)?(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?|k)",
        r"earning\s*(?:rs\.?\s*)?(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?)",
        r"ctc\s*(?:is\s*)?(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?)",
        r"package\s*(?:is\s*)?(\d+(?:\.\d+)?)\s*(?:lpa|lakhs?)",
    ]
    for pattern in salary_patterns:
        match = re.search(pattern, text)
        if match:
            salary = match.group(1)
            graph["work"]["salary"] = f"{salary} LPA"
            found.append(f"Salary: {salary} LPA")
            break

    # ── Experience ───────────────────────────────────────────
    exp_patterns = [
        r"(\d+(?:\.\d+)?)\s*(?:\+\s*)?years?\s*(?:of\s*)?(?:experience|exp|work)",
        r"experience\s*(?:of\s*)?(\d+(?:\.\d+)?)\s*years?",
        r"working\s*(?:for\s*)?(\d+(?:\.\d+)?)\s*years?",
        r"(\d+)\s*years?\s*(?:in\s*(?:the\s*)?(?:industry|field|tech|it))",
    ]
    for pattern in exp_patterns:
        match = re.search(pattern, text)
        if match:
            exp = match.group(1)
            graph["work"]["experience"] = f"{exp} years"
            found.append(f"Experience: {exp} years")
            break

    # ── Skills ───────────────────────────────────────────────
    skill_keywords = [
        "python", "java", "javascript", "typescript", "react", "angular", "vue",
        "node", "nodejs", "django", "flask", "fastapi", "spring", "sql", "mysql",
        "postgresql", "mongodb", "redis", "docker", "kubernetes", "aws", "azure",
        "gcp", "git", "machine learning", "deep learning", "nlp", "computer vision",
        "data science", "data analysis", "power bi", "tableau", "excel", "r",
        "tensorflow", "pytorch", "sklearn", "pandas", "numpy", "html", "css",
        "c++", "c#", "golang", "rust", "swift", "kotlin", "flutter", "dart",
        "figma", "photoshop", "illustrator", "ui/ux", "product management",
        "agile", "scrum", "devops", "linux", "bash", "spark", "hadoop",
    ]
    for skill in skill_keywords:
        if skill in text and skill.title() not in graph["skills"]:
            graph["skills"].append(skill.title())
            found.append(f"Skill: {skill.title()}")

    # ── Goals ────────────────────────────────────────────────
    goal_triggers = ["want to", "goal is", "aim to", "aspire to", "dream of",
                     "planning to", "looking to", "trying to", "hoping to",
                     "wish to", "my goal", "my aim", "my dream", "become"]
    for trigger in goal_triggers:
        if trigger in text:
            for sentence in message.split('.'):
                sentence = re.sub(r'^\s*you\s*:\s*', '', sentence.strip(), flags=re.IGNORECASE)
                if trigger in sentence.lower():
                    goal = sentence.strip()
                    already = any(
                        goal.lower().replace(" ", "") in g.lower().replace(" ", "")
                        for g in graph["goals"]
                    )
                    if goal and not already:
                        graph["goals"].append(goal)
                        found.append(f"Goal: {goal}")

    # ── Budget ───────────────────────────────────────────────
    budget_patterns = [
        r'budget\s*(?:is\s*)?(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|l)',
        r'(\d+(?:\.\d+)?)\s*lakh\s*budget',
        r'can\s*spend\s*(\d+(?:\.\d+)?)\s*lakh',
    ]
    for pattern in budget_patterns:
        match = re.search(pattern, text)
        if match:
            budget = match.group(1)
            constraint = f"Budget: {budget} lakh"
            if constraint not in graph["constraints"]:
                graph["constraints"].append(constraint)
                found.append(f"Budget: {budget} lakh")
            break

    return found
