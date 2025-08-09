from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import json, os

from chroma_handler import ChromaHandler
from tts_handler import TTSHandler

# ===== Path setup =====
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
DATA_DIR   = os.path.join(BASE_DIR, "data")
STATIC_DIR = os.path.join(BASE_DIR, "static")
AUDIO_DIR  = os.path.join(STATIC_DIR, "audios")
LOGS_DIR   = os.path.join(BASE_DIR, "logs")

os.makedirs(DATA_DIR,   exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR,  exist_ok=True)
os.makedirs(LOGS_DIR,   exist_ok=True)

# ===== Flask =====
app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")
CORS(app, resources={r"/*": {"origins": "*"}})

# ===== Init ChromaDB + load KB =====
kb_path = os.path.join(DATA_DIR, "knowledge_base.json")
if not os.path.exists(kb_path):
    with open(kb_path, "w", encoding="utf-8") as f:
        json.dump([], f)

with open(kb_path, "r", encoding="utf-8") as f:
    kb_data = json.load(f)

chroma = ChromaHandler(persist_dir=os.path.join(DATA_DIR, "chroma_db"))
try:
    if not chroma.collection.count():
        chroma.add_documents(kb_data)
except Exception:
    chroma.add_documents(kb_data)

# ===== Init TTS =====
tts = TTSHandler(out_dir=AUDIO_DIR)

# ===== Logs =====
log_file = os.path.join(LOGS_DIR, "conversation_log.json")
if not os.path.exists(log_file):
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump([], f, ensure_ascii=False, indent=2)

def append_log(entry: dict):
    with open(log_file, "r+", encoding="utf-8") as f:
        try:
            logs = json.load(f)
            if not isinstance(logs, list):
                logs = []
        except Exception:
            logs = []
        logs.append(entry)
        f.seek(0)
        json.dump(logs, f, ensure_ascii=False, indent=2)
        f.truncate()

# ===== Routes =====
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200

@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(force=True, silent=True) or {}
        question = (data.get("message") or "").strip()
        if not question:
            return jsonify({"error": "message is required"}), 400

        answer = chroma.query(question) or "Sorry, I don't know the answer."
        audio_id = tts.synthesize(answer)

        append_log({"question": question, "answer": answer, "audio": audio_id})
        return jsonify({"answer": answer, "audio_url": f"/audio/{audio_id}"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/audio/<path:filename>", methods=["GET"])
def get_audio(filename):
    path = os.path.join(AUDIO_DIR, filename)
    if not os.path.exists(path):
        return jsonify({"error": "audio not found"}), 404
    return send_file(path, mimetype="audio/wav", as_attachment=False)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
