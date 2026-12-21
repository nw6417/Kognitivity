
import sqlite3
import json
from io import BytesIO
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from flask import Flask, render_template, request, jsonify
from pypdf import PdfReader

app = Flask(__name__)

DATABASE = "kognitivity.db"

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5:9b"


STUDY_MODES = {
    "summary": """
Create a study guide ONLY.

Include:
- A short overview of the material.
- Important concepts and definitions.
- The author's main arguments.
- Important details supported by the source.

Do not create practice questions or flashcards.
Do not invent numbered lists or recommendations.
""",

    "quiz": """
Create a PRACTICE QUIZ ONLY.

Requirements:
- Generate exactly 10 multiple-choice questions.
- Give each question four options: A, B, C, and D.
- Make every question answerable using ONLY the supplied material.
- Make incorrect options believable but clearly incorrect.
- Do not include the correct answer beside each question.
- After all 10 questions, provide a separate ANSWER KEY.
- Briefly explain why each correct answer is correct.

Do not create a study guide, concept summary, or flashcards.
Do not add recommendations or facts that are absent from the source.
Do not stop before completing all 10 questions and the answer key.
""",

    "flashcards": """
Create FLASHCARDS ONLY.

Requirements:
- Create exactly 12 flashcards.
- Each card must have a question or term on the front.
- Each card must have a concise answer on the back.
- Focus on important information from the supplied material.

Do not create a study guide or practice quiz.
Do not invent facts or definitions.
"""
}


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


initialize_database()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/extract-pdf", methods=["POST"])
def extract_pdf():
    if "file" not in request.files:
        return jsonify({"error": "No PDF was uploaded."}), 400

    file = request.files["file"]

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file."}), 400

    try:
        reader = PdfReader(BytesIO(file.read()))

        if len(reader.pages) > 50:
            return jsonify({"error": "PDFs are limited to 50 pages."}), 400

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

        if not text.strip():
            return jsonify({"error": "No readable text found in this PDF."}), 400

        return jsonify({"text": text[:12000]})

    except Exception:
        return jsonify({"error": "Could not read this PDF."}), 400


@app.route("/api/materials", methods=["GET"])
def get_materials():
    with get_db() as db:
        materials = db.execute("""
            SELECT id, title, created_at
            FROM materials
            ORDER BY id DESC
        """).fetchall()

    return jsonify([dict(item) for item in materials])


@app.route("/api/materials", methods=["POST"])
def save_material():
    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    content = data.get("content", "").strip()

    if not title or not content:
        return jsonify({
            "error": "A title and study material are required."
        }), 400

    if len(title) > 100 or len(content) > 12000:
        return jsonify({
            "error": "The title or study material is too long."
        }), 400

    with get_db() as db:
        cursor = db.execute(
            "INSERT INTO materials (title, content) VALUES (?, ?)",
            (title, content)
        )

    return jsonify({"id": cursor.lastrowid}), 201


@app.route("/api/materials/<int:material_id>", methods=["GET"])
def load_material(material_id):
    with get_db() as db:
        material = db.execute(
            "SELECT * FROM materials WHERE id = ?",
            (material_id,)
        ).fetchone()

    if material is None:
        return jsonify({"error": "Material not found."}), 404

    return jsonify(dict(material))


@app.route("/api/materials/<int:material_id>", methods=["DELETE"])
def delete_material(material_id):
    with get_db() as db:
        cursor = db.execute(
            "DELETE FROM materials WHERE id = ?",
            (material_id,)
        )

    if cursor.rowcount == 0:
        return jsonify({"error": "Material not found."}), 404

    return jsonify({"message": "Material deleted."})


@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json(silent=True) or {}

    notes = data.get("notes", "").strip()
    mode = data.get("mode", "")

    if not notes:
        return jsonify({"error": "Please enter study material."}), 400

    if len(notes) > 12000:
        return jsonify({"error": "Study material is too long."}), 400

    if mode not in STUDY_MODES:
        return jsonify({"error": "Invalid study mode."}), 400

    system_prompt = """
You are Kognitivity, a careful educational study assistant.

The supplied study material is your primary source.

IMPORTANT ACCURACY RULES:
- Never invent facts, quotations, arguments, examples, or recommendations.
- Never present an inference as something the author explicitly states.
- If information is missing, say that the supplied material does not provide it.
- Do not invent extra steps to complete a numbered list.
- Preserve the author's actual meaning and terminology.
- Do not use outside information unless explicitly requested.

Follow the selected study mode exactly.
Do not combine different study modes.
"""

    system_prompt += "\n" + STUDY_MODES[mode]

    payload = {
        "model": MODEL,
        "stream": False,
        "think": False,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": notes
            }
        ],
        "options": {
            "num_predict": 3000,
            "temperature": 0.2
        }
    }

    try:
        req = Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(req, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))

        generated_text = result.get("message", {}).get("content", "").strip()

        if not generated_text:
            return jsonify({
                "error": "The AI model returned an empty response."
            }), 500

        if result.get("done") is False:
            return jsonify({
                "error": "The AI response was cut off. Try generating it again."
            }), 500

        return jsonify({"result": generated_text})

    except HTTPError as error:
        app.logger.exception("Ollama HTTP error")
        return jsonify({
            "error": f"Ollama returned an HTTP error: {error.code}"
        }), 502

    except URLError:
        app.logger.exception("Ollama connection error")
        return jsonify({
            "error": "Could not connect to Ollama. Make sure Ollama is running."
        }), 503

    except Exception:
        app.logger.exception("Ollama generation error")
        return jsonify({
            "error": "AI generation failed. Check the VS Code terminal."
        }), 500


if __name__ == "__main__":
    app.run(debug=True)
