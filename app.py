
import os
import json
import logging
import time
from io import BytesIO

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pypdf import PdfReader
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pytesseract


# ==================================================
# 1. CONFIGURATION
# ==================================================

load_dotenv(override=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

logging.basicConfig(level=logging.INFO)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = "gemini-3.5-flash-lite"

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# ==================================================
# 2. GEMINI REQUEST WITH RETRY
# ==================================================

def generate_with_retry(contents, config=None):

    if not client:
        raise ValueError("Gemini API key missing. Check your .env file.")

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            return response.text.strip()

        except Exception as error:
            logging.exception(
                "Gemini request failed: attempt %s",
                attempt + 1
            )

            error_text = str(error).upper()

            temporary_error = any(code in error_text for code in [
                "503", "UNAVAILABLE", "429",
                "RESOURCE_EXHAUSTED", "500", "INTERNAL"
            ])

            if temporary_error and attempt < 2:
                time.sleep(2 ** (attempt + 1))
                continue

            raise

    raise RuntimeError("Gemini request failed after retries.")


# ==================================================
# 3. MEDICAL REPORT ANALYSIS
# ==================================================

def explain_with_gemini(medical_text):

    if not medical_text or not medical_text.strip():
        raise ValueError("Medical report text is empty.")

    prompt = f"""
You are MediCare AI, a careful medical report explanation assistant.

Analyze the following medical document.

MEDICAL REPORT:
{medical_text}

TASKS:

1. Identify every clearly readable medical test or measurement.
2. Extract the result/value exactly as written.
3. Extract the unit exactly as written.
4. Extract the reference range exactly as written in the report.
5. Compare the result ONLY with the reference range printed in this report.
6. Assign one status:
   NORMAL = result is within the stated reference range.
   HIGH = result is above the stated reference range.
   LOW = result is below the stated reference range.
   UNKNOWN = range is missing, unclear, or cannot be reliably compared.
7. Do not invent or assume reference ranges.
8. Do not use memorized ranges to fill missing ranges.
9. Consider fasting, random, age or sex only when clearly available.
10. For blood pressure or paired measurements, use UNKNOWN if unclear.
11. Do not treat prescriptions as laboratory reports.
12. Explain results in simple English and Hindi.
13. Do not diagnose a disease.
14. Do not prescribe medicine or treatment.
15. Mention unclear or unreadable information.
16. If there are no readable test results, return an empty tests array.

Return VALID JSON ONLY in this structure:

{{
  "tests": [
    {{
      "test_name": "Hemoglobin",
      "result": "12.5",
      "unit": "g/dL",
      "reference_range": "12-16 g/dL",
      "status": "NORMAL",
      "explanation_english": "The result is within the stated range.",
      "explanation_hindi": "यह परिणाम दी गई सीमा के अंदर है।"
    }}
  ],
  "simple_english": "Explain the report in simple English.",
  "simple_hindi": "रिपोर्ट को सरल हिंदी में समझाएं।",
  "needs_review": false,
  "review_reasons": []
}}

Allowed status values: NORMAL, HIGH, LOW, UNKNOWN.

Use UNKNOWN if the range or result is unclear.
Set needs_review to true if any result is HIGH, LOW or UNKNOWN,
or if the report needs professional review.
Do not create fake tests or fake values.
"""

    response_text = generate_with_retry(
        prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json"
        )
    )

    result = json.loads(response_text)

    if not isinstance(result, dict):
        raise ValueError("Gemini returned an invalid analysis format.")

    tests = result.get("tests", [])

    if not isinstance(tests, list):
        tests = []

    clean_tests = []

    for test in tests:
        if not isinstance(test, dict):
            continue

        status = str(test.get("status", "UNKNOWN")).upper()

        if status not in ["NORMAL", "HIGH", "LOW", "UNKNOWN"]:
            status = "UNKNOWN"

        clean_tests.append({
            "test_name": str(test.get("test_name", "Unknown test")),
            "result": str(test.get("result", "")),
            "unit": str(test.get("unit", "")),
            "reference_range": str(test.get("reference_range", "")),
            "status": status,
            "explanation_english": str(
                test.get("explanation_english", "")
            ),
            "explanation_hindi": str(
                test.get("explanation_hindi", "")
            )
        })

    result["tests"] = clean_tests

    result.setdefault(
        "simple_english",
        "No explanation was returned."
    )

    result.setdefault(
        "simple_hindi",
        "कोई व्याख्या प्राप्त नहीं हुई।"
    )

    result.setdefault("needs_review", True)
    result.setdefault("review_reasons", [])

    if not isinstance(result["review_reasons"], list):
        result["review_reasons"] = [
            str(result["review_reasons"])
        ]

    if any(test["status"] != "NORMAL" for test in clean_tests):
        result["needs_review"] = True

    return result


# ==================================================
# 4. IMAGE PREPROCESSING
# ==================================================

def preprocess_image(image_file):

    image = Image.open(image_file)
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")

    width, height = image.size

    image = image.resize(
        (width * 2, height * 2),
        Image.Resampling.LANCZOS
    )

    image = ImageOps.grayscale(image)
    image = ImageOps.autocontrast(image)
    image = image.filter(ImageFilter.SHARPEN)
    image = ImageEnhance.Contrast(image).enhance(1.5)

    return image


# ==================================================
# 5. TESSERACT OCR FALLBACK
# ==================================================

def extract_text_with_tesseract(image_bytes):

    image = preprocess_image(BytesIO(image_bytes))
    extracted_texts = []

    for psm in [6, 4, 11]:
        try:
            text = pytesseract.image_to_string(
                image,
                config=f"--oem 3 --psm {psm}"
            )

            if text.strip():
                extracted_texts.append(text.strip())

        except Exception:
            logging.exception("Tesseract OCR failed")

    if not extracted_texts:
        return ""

    return max(extracted_texts, key=len)


# ==================================================
# 6. GEMINI VISION IMAGE EXTRACTION
# ==================================================

def extract_text_from_image(image_file):

    if not client:
        raise ValueError("Gemini API key missing.")

    image_bytes = image_file.read()

    if not image_bytes:
        raise ValueError("Uploaded image is empty.")

    try:
        image = Image.open(BytesIO(image_bytes))
        image_format = image.format
        image.verify()

    except Exception:
        raise ValueError(
            "Invalid or damaged image. Please upload a clear JPG or PNG."
        )

    if image_format == "PNG":
        mime_type = "image/png"
    elif image_format in ["JPEG", "JPG"]:
        mime_type = "image/jpeg"
    else:
        raise ValueError("Only JPG, JPEG and PNG images are supported.")

    image_prompt = """
Read this medical document image and extract all visible text accurately.

Preserve:
- Test names and headings
- Numerical values and decimal points
- Units
- Reference ranges
- Table rows and columns
- Dates and important labels

Do not invent missing values.
Do not guess unreadable handwriting.
Mark unreadable content as [UNCLEAR].
Do not summarize or explain the report.
Return only the extracted text.

If it is a prescription or clinic letter,
extract its visible text without inventing laboratory results.
"""

    try:
        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type=mime_type
        )

        extracted_text = generate_with_retry(
            [image_prompt, image_part],
            config=types.GenerateContentConfig(
                temperature=0.1
            )
        )

        if extracted_text.strip():
            return extracted_text

    except Exception:
        logging.exception(
            "Gemini Vision failed. Trying Tesseract fallback."
        )

    extracted_text = extract_text_with_tesseract(image_bytes)

    if not extracted_text.strip():
        raise ValueError(
            "Could not extract readable text. Please upload a clearer image."
        )

    return extracted_text


# ==================================================
# 7. PDF TEXT EXTRACTION
# ==================================================

def extract_text_from_pdf(pdf_file):

    pdf_bytes = pdf_file.read()

    if not pdf_bytes:
        raise ValueError("Uploaded PDF is empty.")

    pdf = PdfReader(BytesIO(pdf_bytes))
    extracted_text = []

    for page_number, page in enumerate(pdf.pages, start=1):

        page_text = page.extract_text()

        if page_text and page_text.strip():
            extracted_text.append(
                f"Page {page_number}:\n{page_text.strip()}"
            )

    return "\n\n".join(extracted_text)


# ==================================================
# 8. HOME PAGE
# ==================================================

@app.route("/")
def home():
    return render_template("index.html")


# ==================================================
# 9. EXPLAIN MEDICAL TEXT
# ==================================================

@app.route("/explain", methods=["POST"])
def explain_text():

    try:
        data = request.get_json(silent=True) or {}

        medical_text = data.get("text", "").strip()

        if not medical_text:
            return jsonify({
                "success": False,
                "error": "Please enter medical report text."
            }), 400

        result = explain_with_gemini(medical_text)

        return jsonify({
            "success": True,
            "original_text": medical_text,
            **result
        })

    except Exception:
        logging.exception("Text explanation error")

        return jsonify({
            "success": False,
            "error": "Unable to explain the text. Please try again."
        }), 500


# ==================================================
# 10. UPLOAD MEDICAL PDF
# ==================================================

@app.route("/upload-report", methods=["POST"])
def upload_pdf():

    try:
        if "file" not in request.files:
            return jsonify({
                "success": False,
                "error": "Please select a PDF file."
            }), 400

        pdf_file = request.files["file"]

        if not pdf_file.filename:
            return jsonify({
                "success": False,
                "error": "No PDF file selected."
            }), 400

        if not pdf_file.filename.lower().endswith(".pdf"):
            return jsonify({
                "success": False,
                "error": "Only PDF files are supported."
            }), 400

        extracted_text = extract_text_from_pdf(pdf_file)

        if not extracted_text.strip():
            return jsonify({
                "success": False,
                "error": (
                    "No readable text found in PDF. "
                    "Please upload a text-based PDF."
                )
            }), 400

        result = explain_with_gemini(extracted_text)

        return jsonify({
            "success": True,
            "original_text": extracted_text,
            "extracted_text": extracted_text,
            "analysis": result,
            **result
        })

    except Exception:
        logging.exception("PDF upload error")

        return jsonify({
            "success": False,
            "error": "Unable to process the PDF. Please try again."
        }), 500


# ==================================================
# 11. UPLOAD MEDICAL IMAGE
# ==================================================

@app.route("/upload-image", methods=["POST"])
def upload_image():

    try:
        if "file" not in request.files:
            return jsonify({
                "success": False,
                "error": "Please select an image."
            }), 400

        image_file = request.files["file"]

        if not image_file.filename:
            return jsonify({
                "success": False,
                "error": "No image selected."
            }), 400

        allowed_extensions = (".jpg", ".jpeg", ".png")

        if not image_file.filename.lower().endswith(
            allowed_extensions
        ):
            return jsonify({
                "success": False,
                "error": "Only JPG, JPEG and PNG images are supported."
            }), 400

        extracted_text = extract_text_from_image(image_file)

        if not extracted_text.strip():
            return jsonify({
                "success": False,
                "error": "No readable text found in the image."
            }), 400

        result = explain_with_gemini(extracted_text)

        return jsonify({
            "success": True,
            "original_text": extracted_text,
            "extracted_text": extracted_text,
            "analysis": result,
            **result
        })

    except Exception:
        logging.exception("Image upload error")

        return jsonify({
            "success": False,
            "error": "Unable to process the image. Please try again."
        }), 500


# ==================================================
# 12. AI CHATBOT
# ==================================================

@app.route("/chat", methods=["POST"])
def chat():

    try:
        data = request.get_json(silent=True) or {}

        message = data.get("message", "")
        history = data.get("history", [])
        report_context = data.get("report_context", "")
        language = data.get("language", "auto")

        if not isinstance(message, str):
            return jsonify({
                "success": False,
                "error": "Invalid message."
            }), 400

        message = message.strip()

        if not message:
            return jsonify({
                "success": False,
                "error": "Please enter a message."
            }), 400

        if len(message) > 4000:
            return jsonify({
                "success": False,
                "error": "Message is too long. Maximum 4000 characters."
            }), 400

        if not isinstance(history, list):
            history = []

        if not isinstance(report_context, str):
            report_context = ""

        if not isinstance(language, str):
            language = "auto"

        # Keep only the most recent 10 messages.
        history = history[-10:]

        # Limit report context size.
        report_context = report_context[:15000]

        prompt_parts = [
            """
You are MediCare AI, a friendly healthcare information chatbot.

Your job is to help users understand medical information
and provide safe, general health guidance.

IMPORTANT MEDICAL SAFETY RULES:

1. You are not a doctor.
2. Never claim to diagnose a disease.
3. Never prescribe medicines or dosages.
4. Do not tell users to stop prescribed medicines.
5. Explain medical terms in simple language.
6. Do not invent medical report values.
7. Use the provided report context only when relevant.
8. Clearly mention when information is missing or unclear.
9. Encourage users to consult a qualified healthcare professional.
10. If the user describes emergency symptoms such as severe
    breathing difficulty, chest pain, unconsciousness, or stroke
    symptoms, advise immediate emergency medical attention.
11. Do not provide false reassurance.
12. Be friendly, clear and concise.

LANGUAGE:
Reply in the language requested by the user.
If language is auto, follow the language used in the question.
Hindi questions should receive Hindi responses.
English questions should receive English responses.
Hinglish questions may receive simple Hinglish responses.
"""
        ]

        if report_context.strip():
            prompt_parts.append(
                "\nUPLOADED MEDICAL REPORT CONTEXT:\n"
                + report_context
            )
        else:
            prompt_parts.append(
                "\nNo medical report has been uploaded in this chat."
            )

        prompt_parts.append("\nRECENT CONVERSATION:")

        for item in history:

            if not isinstance(item, dict):
                continue

            role = item.get("role")
            content = item.get("content", "")

            if role not in ["user", "assistant"]:
                continue

            if not isinstance(content, str):
                continue

            content = content.strip()[:2000]

            if content:
                prompt_parts.append(
                    f"{role.upper()}: {content}"
                )

        prompt_parts.append(
            f"\nCURRENT USER QUESTION:\n{message}"
        )

        prompt_parts.append(
            f"\nREQUESTED LANGUAGE: {language}"
        )

        prompt = "\n".join(prompt_parts)

        reply = generate_with_retry(
            prompt,
            config=types.GenerateContentConfig(
                temperature=0.4
            )
        )

        return jsonify({
            "success": True,
            "reply": reply
        })

    except Exception:
        logging.exception("Chatbot error")

        return jsonify({
            "success": False,
            "error": (
                "Chatbot is temporarily unavailable. "
                "Please try again."
            )
        }), 500


# ==================================================
# 13. FILE SIZE ERROR
# ==================================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "success": False,
        "error": "File size is too large. Maximum size is 10 MB."
    }), 413


# ==================================================
# 14. RUN FLASK APPLICATION
# ==================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
