
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import os
import fitz
from PIL import Image
import pytesseract
from dotenv import load_dotenv
from google import genai

load_dotenv()

app = Flask(__name__)

app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

os.makedirs("uploads", exist_ok=True)

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

allowed_extensions = {"pdf", "png", "jpg", "jpeg"}


def extract_text(filepath):

    if filepath.lower().endswith(".pdf"):

        doc = fitz.open(filepath)
        text = ""

        for page in doc:
            text += page.get_text()

            if not page.get_text().strip():
                pix = page.get_pixmap()
                import io
                image = Image.open(
                    io.BytesIO(pix.tobytes("png"))
                )
                text += pytesseract.image_to_string(image)

        doc.close()
        return text

    image = Image.open(filepath)
    return pytesseract.image_to_string(image)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():

    if "report" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["report"]

    if not file.filename:
        return jsonify({"error": "Choose a file"}), 400

    extension = file.filename.rsplit(".", 1)[-1].lower()

    if extension not in allowed_extensions:
        return jsonify({"error": "Unsupported file format"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    file.save(filepath)

    try:
        report_text = extract_text(filepath)

        if not report_text.strip():
            return jsonify({"error": "Could not extract report text"}), 422

        prompt = f"""
        Explain this medical laboratory report in simple English.

        Identify test values, units and reference ranges.
        Classify values as normal, high, low or unable to determine.
        Never invent missing values or diagnose a disease.
        Mention that a doctor must interpret the report.

        Medical report:
        {report_text[:15000]}
        """

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        explanation = response.text

        from markupsafe import escape
        safe_explanation = "<br>".join(
            escape(line) for line in explanation.splitlines()
        )

        return jsonify({
            "explanation": safe_explanation
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if os.path.exists(filepath):
            os.remove(filepath)


@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json()
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"error": "Enter a question"}), 400

    try:
        prompt = f"""
        You are an educational medical report assistant.
        Answer in simple English.
        Do not diagnose, prescribe medicines or recommend
        changing medication doses.
        Encourage doctor consultation when appropriate.

        User question: {question}
        """

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        return jsonify({"answer": response.text})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)
