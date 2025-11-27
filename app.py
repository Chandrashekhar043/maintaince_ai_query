from flask import Flask, render_template, request, jsonify
import json
import os
from difflib import get_close_matches
from openai import OpenAI

# -----------------------------
# 1. CONFIGURE OPENAI
# -----------------------------
OPENAI_API_KEY = "add_your_key"
client = OpenAI(api_key=OPENAI_API_KEY)

# -----------------------------
# 2. FLASK APP
# -----------------------------
app = Flask(__name__)

# -----------------------------
# 3. LOAD OFFLINE KNOWLEDGE BASE
# -----------------------------
with open("maintenance_data.json", encoding="utf-8") as f:
    kb = json.load(f)

offline_issues = [item["issue"].lower() for item in kb]


def find_offline_match(query: str):
    """Look for offline match using fuzzy search."""
    match = get_close_matches(query.lower(), offline_issues, n=1, cutoff=0.6)
    if match:
        issue_text = match[0]
        for item in kb:
            if item["issue"].lower() == issue_text:
                return {
                    "issue": item["issue"],
                    "cause": item["cause"],
                    "solution": item["solution"],
                    "source": "Offline Database"
                }
    return None


def ask_openai(query):
    """Ask OpenAI for maintenance reasoning."""
    prompt = f"""
You are a factory maintenance expert.

The user issue is:
"{query}"

Give a short structured response:

Issue: <summary>
Likely Causes:
- cause 1
- cause 2

Fix Steps:
1. step
2. step
3. step

Safety Warning:
- short warning
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/query", methods=["POST"])
def query():
    body = request.get_json() or {}
    user_query = (body.get("query") or "").strip()

    if not user_query:
        return jsonify({"error": "Query is empty."}), 400

    # 🔍 First check offline
    offline_result = find_offline_match(user_query)
    if offline_result:
        return jsonify(offline_result)

    # 🌍 Then ask OpenAI
    try:
        ai_answer = ask_openai(user_query)
        return jsonify({
            "issue": user_query,
            "cause": "AI analyzed based on technical knowledge.",
            "solution": ai_answer,
            "source": "OpenAI Online"
        })
    except Exception as e:
        return jsonify({
            "error": "Online AI failed.",
            "detail": str(e)
        }), 500


if __name__ == "__main__":
    app.run(debug=True)
