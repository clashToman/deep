import os
import pyaudio
import json
import threading
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from vosk import Model, KaldiRecognizer
import argostranslate.package
import argostranslate.translate

# ================= FastAPI Setup =================
app = FastAPI()

# Allow frontend (HTML) to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # allow all origins (or restrict to your frontend domain)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ================= Language Setup =================
TARGET_LANGUAGE = "en"  # default
caption_text = ""
lock = threading.Lock()

def setup_translator(target_lang="en"):
    global translator

    print("🔍 Checking translation packages...")
    argostranslate.package.update_package_index()
    installed_langs = argostranslate.translate.get_installed_languages()

    from_lang = next((l for l in installed_langs if l.code == "en"), None)
    to_lang = next((l for l in installed_langs if l.code == target_lang), None)

    if not from_lang or not to_lang:
        available_packages = argostranslate.package.get_available_packages()
        for pkg in available_packages:
            if pkg.from_code == "en" and pkg.to_code == target_lang:
                print(f"⬇️ Downloading en → {target_lang} package...")
                filename = pkg.download()
                argostranslate.package.install_from_path(filename)
                print("✅ Installed.")
                break

    installed_langs = argostranslate.translate.get_installed_languages()
    from_lang = next((l for l in installed_langs if l.code == "en"), None)
    to_lang = next((l for l in installed_langs if l.code == target_lang), None)
    if not to_lang:
        to_lang = from_lang

    translator = from_lang.get_translation(to_lang)


# ================= Vosk Setup =================
model_path = r"E:\Deep\vosk-model-small-en-us-0.15"  # update to your path
if not os.path.exists(model_path) or not os.listdir(model_path):
    raise Exception(f"❌ Vosk model not found at: {model_path}")

print("⏳ Loading Vosk model...")
model = Model(model_path)
recognizer = KaldiRecognizer(model, 16000)

# ================= Microphone =================
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8000)
stream.start_stream()

# ================= Audio Recognition Thread =================
def recognize_audio():
    global caption_text
    while True:
        data = stream.read(4000, exception_on_overflow=False)
        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            text = result.get("text", "")
            if text.strip():
                translated = translator.translate(text)
                with lock:
                    caption_text = translated
        else:
            partial_result = json.loads(recognizer.PartialResult())
            partial_text = partial_result.get("partial", "")
            if partial_text:
                with lock:
                    caption_text = partial_text

# Start audio recognition in background
setup_translator("en")  # default English
threading.Thread(target=recognize_audio, daemon=True).start()


# ================= FastAPI Routes =================

@app.get("/")
async def root():
    return {"message": "Real-Time Multilingual Captioning API Running 🚀"}

@app.post("/set_language/{lang_code}")
async def set_language(lang_code: str):
    """Change target translation language (e.g., hi, ta, te)."""
    global TARGET_LANGUAGE
    TARGET_LANGUAGE = lang_code
    setup_translator(lang_code)
    return {"status": "ok", "target_language": TARGET_LANGUAGE}

@app.websocket("/ws/captions")
async def captions_ws(websocket: WebSocket):
    """WebSocket endpoint to stream live captions."""
    await websocket.accept()
    while True:
        with lock:
            text = caption_text
        await websocket.send_text(text)
