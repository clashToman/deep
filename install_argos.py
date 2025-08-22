import os
import cv2
import pyaudio
import json
import threading
from vosk import Model, KaldiRecognizer
from google.cloud import translate_v2 as translate

# ========= SETUP GOOGLE API KEY =========
# Make sure you set this environment variable first:
# export GOOGLE_APPLICATION_CREDENTIALS="path/to/your-service-account.json"
translate_client = translate.Client()

# ======== Language selection menu =========
languages = [
    ("English", "en"),
    ("Tamil", "ta"),
    ("Hindi", "hi"),
    ("Telugu", "te"),
    ("Kannada", "kn"),
    ("Malayalam", "ml")
]

print("Choose caption language:")
for i, (name, code) in enumerate(languages, start=1):
    print(f"{i}. {name}")

try:
    choice = int(input("Enter choice number: ").strip())
    if 1 <= choice <= len(languages):
        selected_language_name, TARGET_LANGUAGE = languages[choice - 1]
        print(f"Selected language: {selected_language_name}")
    else:
        print("Invalid choice. Defaulting to English.")
        TARGET_LANGUAGE = "en"
except Exception as e:
    print(f"Invalid input. Defaulting to English. Error: {e}")
    TARGET_LANGUAGE = "en"

# ======== Setup Vosk model ============
model_path = r"E:\Deep\vosk-model-small-en-us-0.15"
if not os.path.exists(model_path) or not os.listdir(model_path):
    raise Exception(f"Vosk model folder not found or empty at: {model_path}")

print("Loading Vosk model (this may take a few seconds)...")
model = Model(model_path)
recognizer = KaldiRecognizer(model, 16000)

# ======== Microphone setup ============
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8000)
stream.start_stream()

caption_text = ""
lock = threading.Lock()

def translate_text(text, target_lang):
    if target_lang == "en":  # No translation needed
        return text
    try:
        result = translate_client.translate(text, target_language=target_lang)
        return result["translatedText"]
    except Exception as e:
        print(f"Translation error: {e}")
        return text

def recognize_audio():
    global caption_text
    while True:
        data = stream.read(4000, exception_on_overflow=False)
        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            text = result.get("text", "")
            if text.strip():
                translated = translate_text(text, TARGET_LANGUAGE)
                with lock:
                    caption_text = translated
        else:
            partial_result = json.loads(recognizer.PartialResult())
            partial_text = partial_result.get("partial", "")
            if partial_text:
                with lock:
                    caption_text = partial_text

threading.Thread(target=recognize_audio, daemon=True).start()

# ======== Webcam with captions =========
cap = cv2.VideoCapture(0)
print("Starting webcam feed. Press 'q' to quit.")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    with lock:
        text = caption_text

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 1
    thickness = 2
    text_size, _ = cv2.getTextSize(text, font, scale, thickness)
    text_w, text_h = text_size
    pos_x = int((frame.shape[1] - text_w) / 2)
    pos_y = frame.shape[0] - 30

    cv2.rectangle(frame, (pos_x - 10, pos_y - text_h - 10),
                  (pos_x + text_w + 10, pos_y + 10), (0, 0, 0), -1)
    cv2.putText(frame, text, (pos_x, pos_y), font, scale, (255, 255, 255), thickness)

    cv2.imshow("Live Captioning Webcam", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
stream.stop_stream()
stream.close()
p.terminate()
