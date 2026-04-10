# ============================================================
# APP.PY — Personal Life OS (Streamlit Cloud Version)
# Works on both local and Streamlit Cloud
# ============================================================

import streamlit as st
import time
from layer1 import load_graph, get_context, extract, save_graph, get_summary, empty_graph
from layer2 import enrich_question
from layer3 import research
from layer4 import filter_results
from layer5 import compile_decision

# ─── Page Config ─────────────────────────────────────────────
st.set_page_config(
    page_title="Personal Life OS",
    page_icon="🚀",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');
html, body, [class*="st-"] { font-family: 'DM Sans', sans-serif; }
.main-title {
    font-size: 2.4rem; font-weight: 700;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.fun-fact {
    background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    color: white; border-radius: 12px; padding: 12px 16px;
    margin: 8px 0; font-size: 0.9rem;
}
.insight-box {
    background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    color: white; border-radius: 12px; padding: 16px;
    margin: 12px 0;
}
.contradiction-box {
    background: linear-gradient(135deg, #f7971e 0%, #ffd200 100%);
    color: #333; border-radius: 12px; padding: 16px; margin: 12px 0;
}
.answer-box {
    background: #f8f9ff; border-left: 4px solid #667eea;
    border-radius: 0 12px 12px 0; padding: 20px; margin: 12px 0;
}
</style>
""", unsafe_allow_html=True)

# ─── Session State ────────────────────────────────────────────
if "graph" not in st.session_state:
    st.session_state.graph = load_graph()
if "interview_done" not in st.session_state:
    st.session_state.interview_done = False
if "interview_step" not in st.session_state:
    st.session_state.interview_step = 0
if "interview_answers" not in st.session_state:
    st.session_state.interview_answers = {}
if "answer" not in st.session_state:
    st.session_state.answer = None
if "show_funfact" not in st.session_state:
    st.session_state.show_funfact = None

# ─── Question Banks ───────────────────────────────────────────
QUESTIONS = [
    {
        "id": "monday",
        "text": "⏰ Monday morning. Alarm rings. What's the FIRST feeling?",
        "type": "choice",
        "options": [
            "😴 Ugh. 5 more minutes. Every single day.",
            "😐 Fine I guess. Nothing special.",
            "⚡ Actually kinda ready to go.",
            "😰 Anxiety before the day even starts."
        ],
        "fun_fact": "💡 Studies show your Monday morning feeling predicts job satisfaction more accurately than any HR survey. If it's been 'ugh' for 3+ months — your gut already made the decision your mind hasn't."
    },
    {
        "id": "money_vs_meaning",
        "text": "💰 Real talk — ₹25 LPA boring job vs ₹8 LPA work you believe in. No 'it depends'.",
        "type": "choice",
        "options": [
            "₹25L — money first, sort rest later",
            "₹8L — meaning first, money will follow",
            "₹25L but I'd feel guilty about it",
            "I'd negotiate to make the ₹8L job pay more"
        ],
        "fun_fact": "💡 Harvard research found people who chose meaning over money reported 2x higher life satisfaction after 5 years. Both paths work — the problem is choosing neither."
    },
    {
        "id": "flow",
        "text": "🌊 What's something you do where you look up and 3 hours just disappeared?",
        "type": "open",
        "fun_fact": "💡 Psychologist Csikszentmihalyi studied 'flow' for 30 years. People in flow states are 5x more productive and report it as their happiest moments — more than vacations or parties. Your flow activity IS your superpower."
    },
    {
        "id": "five_year",
        "text": "🔮 5 years from now — best life. What does your Tuesday afternoon look like? (Not job title — what are you DOING?)",
        "type": "open",
        "fun_fact": "💡 People who describe their future in terms of daily activities (not job titles) are 3x more likely to actually achieve it. The brain needs scenes, not labels."
    },
    {
        "id": "fear",
        "text": "😶 The decision sitting in the back of your head at 2am — what is it?",
        "type": "open",
        "fun_fact": "💡 Jeff Bezos calls this the 'Regret Minimization Framework' — at 80, looking back. The things we regret most are almost never the risks we took. They're the ones we didn't."
    },
    {
        "id": "role_model",
        "text": "🌟 One person — real or fictional — whose career/life you secretly want. Who?",
        "type": "open",
        "fun_fact": "💡 Your role model reveals your values more accurately than any personality test. We admire what we secretly want to become — not what we've been told to become."
    },
    {
        "id": "superpower",
        "text": "⚡ One skill you have that most people around you lack — what is it?",
        "type": "open",
        "fun_fact": "💡 People consistently underestimate themselves in everything EXCEPT their top skill — which they see clearly. What you said just now? That's real."
    },
    {
        "id": "basics",
        "text": "📋 Last one! Ground me in reality — your name, age, city, current role, salary (rough), years working. Just dump it all.",
        "type": "open",
        "fun_fact": "💡 Done! You just completed a psychological profile that most career coaches take 2 hours to build. Now I actually know you."
    }
]

# ─── Analyze answers ──────────────────────────────────────────
def analyze(answers):
    insights = {
        "job_satisfaction": "neutral",
        "risk_appetite": "unknown",
        "core_driver": "impact",
        "true_goal": "growth",
        "contradiction": None
    }
    monday = (answers.get("monday") or "").lower()
    if any(w in monday for w in ["ugh","5 more","anxiety","😴","😰"]):
        insights["job_satisfaction"] = "unhappy"
    elif any(w in monday for w in ["ready","going","⚡"]):
        insights["job_satisfaction"] = "happy"

    money = (answers.get("money_vs_meaning") or "").lower()
    if "25l" in money or "money first" in money:
        insights["risk_appetite"] = "security-first"
    elif "8l" in money or "meaning first" in money:
        insights["risk_appetite"] = "purpose-driven"
    elif "guilty" in money or "negotiate" in money:
        insights["risk_appetite"] = "calculated-risk"

    future = (answers.get("five_year") or "").lower()
    if any(w in future for w in ["startup","company","founder","business","entrepreneur"]):
        insights["true_goal"] = "entrepreneurship"
    elif any(w in future for w in ["freelance","remote","travel","freedom","balance"]):
        insights["true_goal"] = "freedom"
    elif any(w in future for w in ["lead","team","manager","director","ceo"]):
        insights["true_goal"] = "leadership"
    elif any(w in future for w in ["build","create","product","code","ship"]):
        insights["true_goal"] = "building"
    elif any(w in future for w in ["impact","matter","teach","mentor","help"]):
        insights["true_goal"] = "impact"

    if insights["risk_appetite"] == "security-first" and insights["true_goal"] == "entrepreneurship":
        insights["contradiction"] = "You want to build your own thing — but chose stability when pushed. That tension is real. The question is: which fear is bigger — failing at your own thing, or never trying?"
    elif insights["job_satisfaction"] == "unhappy" and insights["risk_appetite"] == "security-first":
        insights["contradiction"] = "You're unhappy at work but chose stability over meaning. You're paying for security with your happiness. At some point that math stops making sense."

    return insights

# ─── Save interview to graph ──────────────────────────────────
def save_interview(answers, insights):
    graph = st.session_state.graph
    graph.setdefault("personality", {})
    for k, v in insights.items():
        if v and v not in ("unknown", "neutral"):
            graph["personality"][k] = v

    # Extract profile from basics answer
    if answers.get("basics"):
        extract(answers["basics"], graph)

    from datetime import datetime
    prev = graph.get("interview", {}).get("session_count", 0)
    graph["interview"] = {
        "completed_at":  datetime.now().isoformat(),
        "session_count": prev + 1,
        "answers":       answers
    }
    save_graph(graph)
    st.session_state.graph = load_graph()

# ─── Header ──────────────────────────────────────────────────
st.markdown('<p class="main-title">🚀 Personal Life OS</p>', unsafe_allow_html=True)
st.markdown("**Your AI advisor — real web research + your personal context**")
st.divider()

# ─── INTERVIEW PHASE ─────────────────────────────────────────
if not st.session_state.interview_done:
    step = st.session_state.interview_step

    if step == 0:
        st.markdown("## 🎯 Before we start — 8 quick questions")
        st.markdown("Not boring ones. These will actually tell you something about yourself.")
        st.markdown("Honest answers only. No right or wrong.")
        st.markdown("")
        if st.button("Let's go →", type="primary", use_container_width=True):
            st.session_state.interview_step = 1
            st.rerun()

    elif 1 <= step <= len(QUESTIONS):
        q = QUESTIONS[step - 1]

        # Progress bar
        progress = (step - 1) / len(QUESTIONS)
        st.progress(progress)
        st.markdown(f"**Question {step} of {len(QUESTIONS)}**")
        st.markdown("")

        # Show fun fact from previous answer
        if st.session_state.show_funfact:
            st.markdown(f'<div class="fun-fact">{st.session_state.show_funfact}</div>',
                        unsafe_allow_html=True)
            st.markdown("")

        st.markdown(f"### {q['text']}")
        st.markdown("")

        if q["type"] == "choice":
            answer = st.radio("Choose one:", q["options"], index=None, key=f"q_{step}")
            if answer and st.button("Next →", type="primary", key=f"btn_{step}"):
                st.session_state.interview_answers[q["id"]] = answer
                st.session_state.show_funfact = q["fun_fact"]
                st.session_state.interview_step = step + 1
                st.rerun()
        else:
            answer = st.text_area("Your answer:", key=f"q_{step}", height=100,
                                  placeholder="Be honest — no one's judging here")
            if st.button("Next →", type="primary", key=f"btn_{step}"):
                if answer.strip():
                    st.session_state.interview_answers[q["id"]] = answer.strip()
                    st.session_state.show_funfact = q["fun_fact"]
                    st.session_state.interview_step = step + 1
                    st.rerun()
                else:
                    st.warning("Give me something to work with!")

    else:
        # Analysis screen
        st.progress(1.0)
        st.markdown("## 🔍 Reading your pattern...")

        with st.spinner("Connecting the dots..."):
            time.sleep(1)
            answers  = st.session_state.interview_answers
            insights = analyze(answers)
            save_interview(answers, insights)

        st.markdown("## 🎯 Here's what your answers say about you")
        st.markdown("")

        col1, col2 = st.columns(2)
        with col1:
            labels = {
                "job_satisfaction": "Current happiness",
                "risk_appetite":    "Risk style",
                "true_goal":        "Where you're heading"
            }
            for key, label in labels.items():
                val = insights.get(key, "")
                if val and val not in ("unknown",):
                    st.metric(label, val)
        with col2:
            flow = answers.get("flow", "")
            superpower = answers.get("superpower", "")
            if flow:
                st.info(f"🌊 **Flow state:** {flow[:100]}")
            if superpower:
                st.info(f"⚡ **Your superpower:** {superpower[:100]}")

        if insights.get("contradiction"):
            st.markdown(
                f'<div class="contradiction-box">⚡ <b>The contradiction I see:</b><br>{insights["contradiction"]}</div>',
                unsafe_allow_html=True
            )

        # Show last fun fact
        if st.session_state.show_funfact:
            st.markdown(f'<div class="fun-fact">{st.session_state.show_funfact}</div>',
                        unsafe_allow_html=True)

        st.markdown("")
        graph = st.session_state.graph
        summary = get_summary(graph)
        if summary != "No profile yet":
            st.success(f"✅ Profile saved: {summary}")
        else:
            st.info("Profile partially saved — you can update details in the sidebar")

        st.markdown("")
        if st.button("🚀 Start asking questions →", type="primary", use_container_width=True):
            st.session_state.interview_done = True
            st.session_state.show_funfact = None
            st.rerun()

# ─── MAIN APP PHASE ──────────────────────────────────────────
else:
    graph = st.session_state.graph

    # Sidebar profile
    with st.sidebar:
        st.markdown("## 👤 Your profile")
        summary = get_summary(graph)
        st.markdown(f"**{summary}**")
        st.divider()

        # Quick update
        st.markdown("**Update info:**")
        update_text = st.text_input("Type anything to update", placeholder="e.g. I got promoted to Senior Engineer")
        if st.button("Update", use_container_width=True):
            if update_text.strip():
                found = extract(update_text, graph)
                if found:
                    save_graph(graph)
                    st.session_state.graph = load_graph()
                    st.success(f"Updated: {', '.join(found)}")
                else:
                    st.warning("Nothing specific found to extract")

        st.divider()
        if st.button("🔄 Redo interview", use_container_width=True):
            st.session_state.interview_done  = False
            st.session_state.interview_step  = 0
            st.session_state.interview_answers = {}
            st.session_state.show_funfact    = None
            st.rerun()

        if st.button("🗑️ Clear all data", use_container_width=True):
            st.session_state.graph = empty_graph()
            save_graph(st.session_state.graph)
            st.session_state.interview_done  = False
            st.session_state.interview_step  = 0
            st.session_state.interview_answers = {}
            st.rerun()

    # Show personality insights
    personality = graph.get("personality", {})
    if personality:
        cols = st.columns(3)
        items = [(k.replace("_", " ").title(), v) for k, v in personality.items()
                 if v and v not in ("unknown", "not shared") and k != "contradiction"]
        for i, (k, v) in enumerate(items[:3]):
            with cols[i % 3]:
                st.metric(k, v)
        st.markdown("")

    # Question input
    st.markdown("### 💬 Ask me anything")
    question = st.text_input(
        "",
        placeholder="e.g. Should I do MBA? / Should I switch jobs? / Best investment for my salary?",
        key="main_q"
    )

    if st.button("🚀 Get my personalized answer", type="primary", use_container_width=True):
        if question.strip():
            context = get_context(graph)

            with st.status("🧠 Breaking down your question...", expanded=True) as status:
                questions = enrich_question(question)
                for i, q in enumerate(questions, 1):
                    st.write(f"{i}. {q}")
                status.update(label=f"✅ {len(questions)} sub-questions generated", state="complete")

            with st.status("🔍 Searching the web...", expanded=True) as status:
                all_results = research(questions)
                total = sum(len(v) for v in all_results.values())
                for q, results in all_results.items():
                    st.write(f"**{q[:60]}...** → {len(results)} results")
                status.update(label=f"✅ {total} results found", state="complete")

            with st.status("🎯 Filtering for you...", expanded=True) as status:
                filtered = filter_results(all_results, context)
                for r in filtered[:5]:
                    score = r["score"]
                    color = "🟢" if score >= 7 else "🟡" if score >= 5 else "🔴"
                    st.write(f"{color} [{score}/10] {r['title'][:70]}")
                status.update(label=f"✅ {len(filtered)} relevant results", state="complete")

            with st.status("⚡ Writing your answer...", expanded=False) as status:
                answer = compile_decision(question, filtered, context)
                status.update(label="✅ Answer ready!", state="complete")

            st.session_state.answer = answer
        else:
            st.warning("Type a question first!")

    # Display answer
    if st.session_state.answer:
        st.divider()
        st.markdown("### 🎯 Your personalized answer")
        st.markdown(
            f'<div class="answer-box">{st.session_state.answer.replace(chr(10), "<br>")}</div>',
            unsafe_allow_html=True
        )

# Footer
st.divider()
st.markdown(
    "<div style='text-align:center;color:#888;font-size:0.8rem'>"
    "Personal Life OS — Powered by Neo4j + Llama AI + Tavily Web Search"
    "</div>", unsafe_allow_html=True
)
