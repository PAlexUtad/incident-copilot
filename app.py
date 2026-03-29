import os
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

app = Flask(__name__)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()

    incident_description = data.get("incident_description", "").strip()
    logs_notes = data.get("logs_notes", "").strip()

    if not incident_description:
        return jsonify({"error": "Please enter an incident description."}), 400

    system_prompt = """
You are an incident management copilot helping support and engineering teams.
Analyze incidents in a concise, practical, and professional way.

Return ONLY valid JSON with this exact structure:
{
  "summary": "short summary",
  "severity": "Low or Medium or High or Critical",
  "suspected_area": "short area or system name",
  "next_steps": ["step 1", "step 2", "step 3"],
  "stakeholder_update": "short professional update"
}

Rules:
- Do not include markdown
- Do not include code fences
- Do not include any extra text before or after the JSON
- Keep next_steps practical and concise
- If information is missing, make a reasonable best effort and say so briefly
"""

    user_prompt = f"""
INCIDENT DESCRIPTION:
{incident_description}

LOGS / NOTES:
{logs_notes if logs_notes else "None provided"}
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.2
        )

        raw_reply = response.choices[0].message.content.strip()
        parsed = json.loads(raw_reply)

        required_keys = [
            "summary",
            "severity",
            "suspected_area",
            "next_steps",
            "stakeholder_update"
        ]

        for key in required_keys:
            if key not in parsed:
                return jsonify({"error": f"Model response missing key: {key}"}), 500

        if not isinstance(parsed["next_steps"], list):
            return jsonify({"error": "Model returned invalid next_steps format."}), 500

        return jsonify(parsed)

    except json.JSONDecodeError:
        return jsonify({"error": "Model returned invalid JSON."}), 500
    except Exception as e:
        print("Server error:", e)
        return jsonify({"error": "AI service unavailable or API request failed."}), 500


if __name__ == "__main__":
    app.run(debug=True)