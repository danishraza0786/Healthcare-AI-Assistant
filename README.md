# Healthcare AI Assistant

An AI-powered healthcare report assistant that helps users understand medical reports in simple English and Hindi language.

## Features

- Medical report text analysis
- PDF report upload and text extraction
- Medical report image analysis using Gemini Vision
- **OCR text extraction using Tesseract (Pytesseract) as a fallback**
- AI-powered chatbot for healthcare-related questions
- English and Hindi explanations
- Voice input using browser speech recognition
- Responsive and user-friendly interface

## Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, Flask
- **AI:** Google Gemini API
- **PDF Processing:** PyPDF
- **Image Processing:** Pillow, Pytesseract, Tesseract OCR

## Project Structure

```text
Healthcare-AI-Assistant/
├── app.py
├── backend.py
├── requirements.txt
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

## Installation and Setup

1. Clone the repository:

```bash
git clone https://github.com/danishraza0786/Healthcare-AI-Assistant.git
```

2. Open the project folder:

```bash
cd Healthcare-AI-Assistant
```

3. Create a virtual environment:

```bash
python -m venv venv
```

4. Activate the environment on Windows:

```bash
venv\Scripts\activate
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Create a `.env` file and add your Gemini API key:

```env
GEMINI_API_KEY=your_api_key_here
```

7. Run the application:

```bash
python app.py
```

8. Open `http://127.0.0.1:5000` in your browser.

## Disclaimer

This project is designed for educational and informational purposes only. It does not replace professional medical advice, diagnosis, or treatment.

## Author

**Danish Raza**

GitHub: [https://github.com/danishraza0786](https://github.com/danishraza0786)
