import pyttsx3, os, json

def speak_text(text):
    try:
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception:
        pass

def clean_barcode_data(data):
    if isinstance(data, bytes):
        data = data.decode("utf-8")
    return str(data).strip().replace("b'", "").replace("'", "")

def safe_load_json(path):
    if not os.path.exists(path) or os.stat(path).st_size == 0:
        return []
    try:
        return json.load(open(path))
    except Exception:
        return []
