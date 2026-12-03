
// =====================================================
// MEDICARE AI - COMPLETE FRONTEND SCRIPT
// Text + PDF + Image + AI Chatbot + Voice Input
// =====================================================

// -------------------- ELEMENTS --------------------

const medicalText = document.getElementById("medicalText");
const explainBtn = document.getElementById("explainBtn");
const errorMessage = document.getElementById("errorMessage");
const resultSection = document.getElementById("resultSection");
const englishResult = document.getElementById("englishResult");
const hindiResult = document.getElementById("hindiResult");

const reportFile = document.getElementById("reportFile");
const uploadBtn = document.getElementById("uploadBtn");
const uploadMessage = document.getElementById("uploadMessage");
const pdfResultSection = document.getElementById("pdfResultSection");
const extractedResult = document.getElementById("extractedResult");
const pdfEnglishResult = document.getElementById("pdfEnglishResult");
const pdfHindiResult = document.getElementById("pdfHindiResult");

const imageFile = document.getElementById("imageFile");
const imageUploadBtn = document.getElementById("imageUploadBtn");
const imageUploadMessage = document.getElementById("imageUploadMessage");
const imageResultSection = document.getElementById("imageResultSection");
const imageExtractedText = document.getElementById("imageExtractedText");
const imageEnglishResult = document.getElementById("imageEnglishResult");
const imageHindiResult = document.getElementById("imageHindiResult");

// Chatbot elements
const chatMessages = document.getElementById("chatMessages");
const chatStatus = document.getElementById("chatStatus");
const chatInput = document.getElementById("chatInput");
const chatLanguage = document.getElementById("chatLanguage");
const chatVoiceBtn = document.getElementById("chatVoiceBtn");
const chatSendBtn = document.getElementById("chatSendBtn");

// -------------------- CHAT DATA --------------------

let currentReportContext = "";
let chatHistory = [];
let recognition = null;
let isListening = false;

// -------------------- HELPERS --------------------

function showMessage(element, message, isError = false) {
    if (!element) return;

    element.textContent = message;
    element.style.color = isError ? "#dc2626" : "#0f766e";
}

function setLoading(button, loading, originalText) {
    if (!button) return;

    button.disabled = loading;
    button.textContent = loading ? "Please wait..." : originalText;
}

function displayText(element, value) {
    if (!element) return;

    element.textContent =
        typeof value === "string" && value.trim()
            ? value
            : "No explanation available.";
}

function showSection(section) {
    if (!section) return;

    section.hidden = false;
    section.style.display = "block";
}

function getResponseText(data, keys) {
    for (const key of keys) {
        if (typeof data[key] === "string" && data[key].trim()) {
            return data[key];
        }
    }
    return "";
}

// -------------------- REPORT RESULT DISPLAY --------------------

function displayReportResults(data, type) {
    const english = getResponseText(data, [
        "simple_english",
        "english_explanation",
        "analysis"
    ]);

    const hindi = getResponseText(data, [
        "simple_hindi",
        "hindi_explanation"
    ]);

    const extracted = getResponseText(data, [
        "extracted_text",
        "original_text",
        "medical_text",
        "text"
    ]);

    if (type === "text") {
        showSection(resultSection);
        displayText(englishResult, english);
        displayText(hindiResult, hindi);
    }

    if (type === "pdf") {
        showSection(pdfResultSection);
        displayText(extractedResult, extracted || "Report text extracted successfully.");
        displayText(pdfEnglishResult, english);
        displayText(pdfHindiResult, hindi);
    }

    if (type === "image") {
        showSection(imageResultSection);
        displayText(imageExtractedText, extracted || "Report image processed successfully.");
        displayText(imageEnglishResult, english);
        displayText(imageHindiResult, hindi);
    }

    // Save report context for chatbot
    currentReportContext =
        extracted ||
        medicalText?.value?.trim() ||
        english ||
        "";

    if (currentReportContext) {
        updateChatStatus("Your report is ready. You can now ask questions about it.");
    }
}

// -------------------- TEXT EXPLANATION --------------------

if (explainBtn) {
    explainBtn.addEventListener("click", async () => {
        const text = medicalText?.value?.trim();

        if (!text) {
            showMessage(errorMessage, "Please enter your medical report text.", true);
            return;
        }

        setLoading(explainBtn, true, "Explain Medical Text");
        showMessage(errorMessage, "Analyzing your report...");

        try {
            const response = await fetch("/explain", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ text })
            });

            const data = await response.json();

            if (!response.ok || data.success === false) {
                throw new Error(data.error || "Unable to analyze the report.");
            }

            displayReportResults(data, "text");
            currentReportContext = text;

            showMessage(errorMessage, "Report analyzed successfully.");
        } catch (error) {
            showMessage(errorMessage, error.message, true);
        } finally {
            setLoading(explainBtn, false, "Explain Medical Text");
        }
    });
}

// -------------------- PDF UPLOAD --------------------

if (uploadBtn) {
    uploadBtn.addEventListener("click", async () => {
        const file = reportFile?.files?.[0];

        if (!file) {
            showMessage(uploadMessage, "Please select a PDF report.", true);
            return;
        }

        if (!file.name.toLowerCase().endsWith(".pdf")) {
            showMessage(uploadMessage, "Please upload a PDF file only.", true);
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        setLoading(uploadBtn, true, "Upload PDF Report");
        showMessage(uploadMessage, "Extracting and analyzing your PDF...");

        try {
            const response = await fetch("/upload-report", {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (!response.ok || data.success === false) {
                throw new Error(data.error || "PDF processing failed.");
            }

            displayReportResults(data, "pdf");
            showMessage(uploadMessage, "PDF analyzed successfully.");
            openChatbotAfterReport();
        } catch (error) {
            showMessage(uploadMessage, error.message, true);
        } finally {
            setLoading(uploadBtn, false, "Upload PDF Report");
        }
    });
}

// -------------------- IMAGE UPLOAD --------------------

if (imageUploadBtn) {
    imageUploadBtn.addEventListener("click", async () => {
        const file = imageFile?.files?.[0];

        if (!file) {
            showMessage(imageUploadMessage, "Please select a report image.", true);
            return;
        }

        if (!file.type.startsWith("image/")) {
            showMessage(imageUploadMessage, "Please select a valid image.", true);
            return;
        }

        const formData = new FormData();
        formData.append("file", file);

        setLoading(imageUploadBtn, true, "Upload Image");
        showMessage(imageUploadMessage, "Gemini Vision is reading your report image...");

        try {
            const response = await fetch("/upload-image", {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (!response.ok || data.success === false) {
                throw new Error(data.error || "Image processing failed.");
            }

            displayReportResults(data, "image");
            showMessage(imageUploadMessage, "Image analyzed successfully.");
            openChatbotAfterReport();
        } catch (error) {
            showMessage(imageUploadMessage, error.message, true);
        } finally {
            setLoading(imageUploadBtn, false, "Upload Image");
        }
    });
}

// -------------------- CHATBOT HELPERS --------------------

function updateChatStatus(message) {
    if (chatStatus) {
        chatStatus.textContent = message;
    }
}

function addChatMessage(role, message) {
    if (!chatMessages) return;

    const messageElement = document.createElement("div");
    messageElement.className =
        role === "user" ? "chat-message user-message" : "chat-message bot-message";

    const label = document.createElement("strong");
    label.textContent = role === "user" ? "You" : "MediCare AI";

    const content = document.createElement("p");
    content.textContent = message;

    messageElement.appendChild(label);
    messageElement.appendChild(content);
    chatMessages.appendChild(messageElement);

    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function openChatbotAfterReport() {
    const chatbot = document.getElementById("chatbot");

    if (chatbot) {
        chatbot.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }
}

// -------------------- SEND CHAT MESSAGE --------------------

async function sendChatMessage() {
    const message = chatInput?.value?.trim();

    if (!message) {
        updateChatStatus("Please type or speak your question.");
        return;
    }

    addChatMessage("user", message);

    chatInput.value = "";
    chatInput.disabled = true;

    setLoading(chatSendBtn, true, "Send");
    updateChatStatus("MediCare AI is thinking...");

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                history: chatHistory,
                report_context: currentReportContext,
                language: chatLanguage?.value || "auto"
            })
        });

        const data = await response.json();

        if (!response.ok || data.success === false) {
            throw new Error(data.error || "Chatbot response failed.");
        }

        const reply = data.reply || "Sorry, I could not generate a response.";

        addChatMessage("assistant", reply);

        chatHistory.push(
            { role: "user", content: message },
            { role: "assistant", content: reply }
        );

        // Keep recent conversation only
        chatHistory = chatHistory.slice(-10);

        updateChatStatus("You can ask another question.");
    } catch (error) {
        addChatMessage("assistant", "Sorry, something went wrong: " + error.message);
        updateChatStatus("Please try again.");
    } finally {
        chatInput.disabled = false;
        chatInput.focus();
        setLoading(chatSendBtn, false, "Send");
    }
}

if (chatSendBtn) {
    chatSendBtn.addEventListener("click", sendChatMessage);
}

if (chatInput) {
    chatInput.addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendChatMessage();
        }
    });
}

// -------------------- VOICE INPUT --------------------

function setupVoiceInput() {
    const SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        if (chatVoiceBtn) {
            chatVoiceBtn.disabled = true;
            chatVoiceBtn.title = "Voice input is not supported in this browser.";
        }

        updateChatStatus("Voice input is not supported in this browser. Please use Chrome or Edge.");
        return;
    }

    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;

    recognition.onstart = () => {
        isListening = true;
        chatVoiceBtn.textContent = "Listening...";
        updateChatStatus("Listening. Please speak your question.");
    };

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;

        if (chatInput) {
            chatInput.value = transcript;
            chatInput.focus();
        }

        updateChatStatus("Voice captured. Press Send to ask your question.");
    };

    recognition.onerror = (event) => {
        updateChatStatus("Voice input error: " + event.error);
    };

    recognition.onend = () => {
        isListening = false;
        chatVoiceBtn.textContent = "🎤 Voice";
    };

    if (chatVoiceBtn) {
        chatVoiceBtn.addEventListener("click", () => {
            if (isListening) {
                recognition.stop();
                return;
            }

            const language = chatLanguage?.value || "auto";

            recognition.lang =
                language === "Hindi" ? "hi-IN" : "en-IN";

            try {
                recognition.start();
            } catch (error) {
                updateChatStatus("Please try clicking the microphone again.");
            }
        });
    }
}

// -------------------- INITIALIZATION --------------------

setupVoiceInput();

updateChatStatus(
    "Hello! I am MediCare AI. Ask me general health questions or upload a report first."
);
