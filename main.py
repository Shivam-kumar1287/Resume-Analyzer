import fitz
import os
from flask import Flask, render_template, request
from dotenv import load_dotenv
from groq import Groq


# Load API key
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key=api_key)

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


# Extract PDF text
def extract_text(pdf_path):

    doc = fitz.open(pdf_path)

    text = ""

    for page in doc:
        text += page.get_text()

    return text


# Analyze resume
def analyze_resume(text):

    prompt = f"""
Analyze this resume and provide:

ATS Score
Strengths
Weaknesses
Suggestions
Suitable job roles

Resume:
{text}
"""

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    return response.choices[0].message.content


# Frontend route
@app.route("/", methods=["GET", "POST"])
def index():

    result = ""

    if request.method == "POST":

        file = request.files["resume"]

        if file:

            filepath = os.path.join(UPLOAD_FOLDER, file.filename)

            file.save(filepath)

            text = extract_text(filepath)

            result = analyze_resume(text)

    return render_template("index.html", result=result)


# Run server
if __name__ == "__main__":
    app.run(debug=True)
