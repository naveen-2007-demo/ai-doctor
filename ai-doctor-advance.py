# streamlit_app.py
import streamlit as st
import re
from datetime import datetime

# --------------- Config ----------------
MAX_FILES = 15
MAX_TOTAL_MB = 50

st.set_page_config(page_title="AI Health Connect - Demo", layout="wide")

# --------------- Utilities & AI ----------------
def init_state():
    if "doctors" not in st.session_state:
        st.session_state["doctors"] = [
            {"id": 1, "name": "Dr. Meena Sharma", "specialization": "General Physician", "hospital": "Saveetha Health", "type": "Private", "experience": 5},
            {"id": 2, "name": "Dr. Arjun Patel", "specialization": "Cardiologist", "hospital": "SIMATS Medical", "type": "Government", "experience": 8},
        ]
    if "users" not in st.session_state:
        st.session_state["users"] = []
    if "reports" not in st.session_state:
        st.session_state["reports"] = []
    if "next_user_id" not in st.session_state:
        st.session_state["next_user_id"] = 1
    if "next_report_id" not in st.session_state:
        st.session_state["next_report_id"] = 1

def analyze_text(text):
    summary = []
    parsed = {}
    score = 0

    bp = re.search(r"(?:bp|blood pressure)\s*[:=]?\s*(\d{2,3})", text, re.I)
    sugar = re.search(r"(?:glucose|sugar|fbs|rbs)\s*[:=]?\s*(\d{2,3})", text, re.I)
    wbc = re.search(r"(?:wbc)\s*[:=]?\s*([\d\.]+)", text, re.I)

    if bp:
        bpv = int(bp.group(1))
        parsed["BP"] = bpv
        if bpv > 140:
            summary.append(f"High Blood Pressure ({bpv} mmHg)")
            score += 30
        elif bpv < 90:
            summary.append(f"Low Blood Pressure ({bpv} mmHg)")
            score += 20
        else:
            summary.append(f"BP normal ({bpv} mmHg)")

    if sugar:
        sv = int(sugar.group(1))
        parsed["Glucose"] = sv
        if sv > 140:
            summary.append(f"High Glucose ({sv} mg/dL)")
            score += 25
        else:
            summary.append(f"Glucose normal ({sv} mg/dL)")

    if wbc:
        wv = float(wbc.group(1))
        parsed["WBC"] = wv
        if wv > 11:
            summary.append(f"WBC elevated ({wv})")
            score += 20
        else:
            summary.append(f"WBC normal ({wv})")

    if not summary:
        summary.append("No numeric markers found in text. Suggest manual doctor review.")
        score += 10

    if score >= 50:
        risk = "Serious"
        suggestion = "Consult doctor immediately; prioritize for review."
    elif score >= 25:
        risk = "Moderate"
        suggestion = "Monitor and consult doctor when available."
    else:
        risk = "Normal"
        suggestion = "Values appear stable. Maintain healthy habits."

    return {"summary": " | ".join(summary), "risk": risk, "suggestion": suggestion, "parsed": parsed}

def analyze_files(uploaded_files):
    if not uploaded_files:
        return {"overall_risk": "Normal", "summary": "No report uploaded.", "suggestion": "Await doctor review.", "details": []}
    details = []
    overall = "Normal"
    for f in uploaded_files:
        name = f.name.lower()
        if name.endswith(".txt"):
            text = f.getvalue().decode("utf-8", errors="ignore")
            res = analyze_text(text)
        else:
            res = {"summary": f"{f.name} uploaded. (No OCR in demo)", "risk": "Moderate", "suggestion": "Doctor review advised.", "parsed": {}}
        details.append({"filename": f.name, "analysis": res})
        if res["risk"] == "Serious":
            overall = "Serious"
        elif res["risk"] == "Moderate" and overall != "Serious":
            overall = "Moderate"
    merged_summary = "; ".join([d["analysis"]["summary"] for d in details])
    suggestion = "Please consult doctor." if overall != "Normal" else "All markers look fine."
    return {"overall_risk": overall, "summary": merged_summary, "suggestion": suggestion, "details": details}

# --------------- App UI ----------------
def main():
    init_state()
    st.title("🩺 AI Health Connect — Demo (Streamlit)")
    st.write("Demo flow: Patient sends message (optional report) → AI analyzes (if files) → Doctor reviews & replies (Session data).")

    role = st.sidebar.selectbox("Choose Role", ["Home", "Patient", "Doctor", "Admin"])
    st.sidebar.markdown("**Demo tip:** Use 'Admin' to view stored reports.")

    if role == "Home":
        st.header("Welcome")
        st.write("Select Patient or Doctor from the left. For hackathon demo, two team members can use the app in different tabs or switch roles.")

    # ---------------- Patient Flow ----------------
    if role == "Patient":
        st.header("Patient - Send Message (Report Optional)")
        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input("Your name")
            age = st.number_input("Age", min_value=1, max_value=120, value=25)
            city = st.text_input("City (optional)")
        with col2:
            q = st.text_input("Search doctor/hospital (name or hospital)")
            dtype = st.selectbox("Hospital Type", ["Any", "Private", "Government"])
            docs = st.session_state["doctors"]
            if q:
                docs = [d for d in docs if q.lower() in d["name"].lower() or q.lower() in d["hospital"].lower()]
            if dtype != "Any":
                docs = [d for d in docs if d["type"] == dtype]
            st.write("Select a doctor from results:")
            for d in docs:
                st.markdown(f"**{d['id']}. {d['name']}** — {d['specialization']} | {d['hospital']} ({d['type']})")
            doctor_id = st.number_input("Enter Doctor ID to send message to", min_value=1, value=1, step=1)

        st.subheader("Message to Doctor (required)")
        message = st.text_area("Type your message (describe symptoms / questions)")

        st.subheader("Optional: Upload Reports")
        uploaded = st.file_uploader(f"Upload up to {MAX_FILES} files (images/pdf/txt). Total ≤ {MAX_TOTAL_MB} MB", accept_multiple_files=True)

        if st.button("Send to Doctor"):
            if not message or not message.strip():
                st.error("Please enter a message before sending.")
            else:
                # check file counts and sizes if uploaded
                if uploaded:
                    if len(uploaded) > MAX_FILES:
                        st.error(f"Too many files. Max {MAX_FILES} allowed.")
                    else:
                        total_bytes = sum([f.getbuffer().nbytes for f in uploaded])
                        total_mb = total_bytes / (1024*1024)
                        if total_mb > MAX_TOTAL_MB:
                            st.error(f"Total uploads exceed {MAX_TOTAL_MB} MB limit.")
                            return

                # register or find user
                uid = None
                for u in st.session_state["users"]:
                    if u.get("name") == name and u.get("age") == age:
                        uid = u["id"]
                        break
                if not uid:
                    uid = st.session_state["next_user_id"]
                    st.session_state["users"].append({"id": uid, "name": name, "age": age, "city": city})
                    st.session_state["next_user_id"] += 1

                # AI analysis only if files present
                ai = analyze_files(uploaded) if uploaded else {"overall_risk": "Normal", "summary": "No report uploaded.", "suggestion": "Await doctor review.", "details": []}

                rid = st.session_state["next_report_id"]
                st.session_state["next_report_id"] += 1

                st.session_state["reports"].append({
                    "id": rid,
                    "user": {"id": uid, "name": name, "age": age, "city": city},
                    "doctor_id": int(doctor_id),
                    "files": [{"name": f.name, "size": f.getbuffer().nbytes} for f in uploaded] if uploaded else [],
                    "ai_summary": ai,
                    "note": message,
                    "status": "pending",
                    "messages": [{"sender": "patient", "text": message, "created_at": datetime.utcnow().isoformat()}],
                    "created_at": datetime.utcnow().isoformat()
                })
                st.success(f"Message sent to Doctor ID {doctor_id} ✅ (Report ID: {rid})")
                st.info("Doctor will review in their dashboard. (Switch role to Doctor)")

        st.write("---")
        st.subheader("My Conversations (session)")
        my_reports = [r for r in st.session_state["reports"] if r["user"]["name"] == name]
        if my_reports:
            for r in my_reports:
                st.markdown(f"**Conversation with Doctor ID {r['doctor_id']}** | Status: {r['status']}")
                st.write("AI Summary:", r["ai_summary"]["summary"])
                st.write("Messages:")
                for m in r["messages"]:
                    sender = m.get("sender", "system").capitalize()
                    st.write(f"- {m['created_at']}: {sender}: {m['text']}")
        else:
            st.info("No conversations yet. Send a message above!")

    # ---------------- Doctor Flow ----------------
    if role == "Doctor":
        st.header("Doctor - Dashboard")
        doctor_ids = [d["id"] for d in st.session_state["doctors"]]
        did = st.selectbox("Select your Doctor ID", doctor_ids)
        doc = next((d for d in st.session_state["doctors"] if d["id"]==did), None)
        if doc:
            st.markdown(f"**Logged in as {doc['name']}** — {doc['specialization']} | {doc['hospital']} ({doc['type']})")
            st.write("---")
            pending = [r for r in st.session_state["reports"] if r["doctor_id"]==did]
            if not pending:
                st.info("No reports/messages assigned yet.")
            else:
                for r in pending:
                    st.markdown(f"### Report ID: {r['id']} — From: {r['user']['name']} (Age {r['user']['age']}) | Status: {r['status']}")
                    if r["files"]:
                        st.write("Uploaded files:", ", ".join([f['name'] for f in r["files"]]))
                    else:
                        st.write("No files uploaded.")
                    st.write("Initial Patient Message:", r.get("note",""))
                    ai = r["ai_summary"]
                    st.write("**AI Summary:**", ai.get("summary", ""))
                    st.write("**Overall Risk:**", ai.get("overall_risk", ""))
                    st.write("**Suggestion:**", ai.get("suggestion", ""))
                    st.write("Conversation:")
                    for m in r["messages"]:
                        sender = m.get("sender", "system").capitalize()
                        st.write(f"- {m['created_at']}: {sender}: {m['text']}")
                    reply = st.text_area(f"Reply to report {r['id']}", key=f"reply_{r['id']}")
                    if st.button(f"Send Reply to Report {r['id']}", key=f"btn_{r['id']}"):
                        if not reply or not reply.strip():
                            st.error("Please type a reply before sending.")
                        else:
                            r["messages"].append({"sender":"doctor","text":reply,"created_at":datetime.utcnow().isoformat()})
                            r["status"] = "reviewed"
                            st.success("Reply sent and status set to reviewed.")

    # ---------------- Admin Flow ----------------
    if role == "Admin":
        st.subheader("Session Data (for demo)")
        st.write("Doctors:")
        st.json(st.session_state["doctors"])
        st.write("Users:")
        st.json(st.session_state["users"])
        st.write("Reports:")
        st.json(st.session_state["reports"])
        if st.button("Reset Session Data"):
            for k in ["users","reports","next_user_id","next_report_id"]:
                if k in st.session_state:
                    del st.session_state[k]
            init_state()
            st.experimental_rerun()

if __name__ == "__main__":
    main()
