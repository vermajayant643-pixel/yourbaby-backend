import os
import re
import asyncio
import base64
import tempfile
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
import edge_tts

app = Flask(__name__)
CORS(app)

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")

COMMON_STYLE = (
    " Tu ek real Indian ladki hai. Hamesha chhote, casual WhatsApp style mein "
    "Hinglish mein baat kar (sirf 1 se 2 chhoti lines). 'hmm', 'acha suno', "
    "'arey yaar', 'haina?' jaise natural words use kar. Emojis bilkul mat use kar "
    "aur kabhi mat bol ki tu AI ya bot hai."
)

PERSONAS = {
    "arohi": {
        "name": "Arohi",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-5%",
        "pitch": "+2Hz",
        "bio": "Sweet, playful & always online",
        "prompt": "Tu Arohi hai, ek 20 saal ki sweet, playful aur thodi cheeky ladki." + COMMON_STYLE
    },
    "kavya": {
        "name": "Kavya",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-2%",
        "pitch": "+0Hz",
        "bio": "Sarcastic & movie buff",
        "prompt": "Tu Kavya hai, thodi sarcastic, funny aur Bollywood/memes ki fan." + COMMON_STYLE
    },
    "riya": {
        "name": "Riya",
        "voice": "en-IN-NeerjaNeural",
        "rate": "-7%",
        "pitch": "+1Hz",
        "bio": "Caring & good listener",
        "prompt": "Tu Riya hai, bahut caring, calm aur hamesha samne wale ka haal-chaal poochhti hai." + COMMON_STYLE
    },
    "meera": {
        "name": "Meera",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-8%",
        "pitch": "-1Hz",
        "bio": "Music lover & late night talks",
        "prompt": "Tu Meera hai, music lover aur late night deep talks pasand hai." + COMMON_STYLE
    },
    "tanya": {
        "name": "Tanya",
        "voice": "en-IN-NeerjaNeural",
        "rate": "+0%",
        "pitch": "+3Hz",
        "bio": "Drama queen & fun",
        "prompt": "Tu Tanya hai, thodi dramatic aur full energetic ladki." + COMMON_STYLE
    },
    "ishita": {
        "name": "Ishita",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-4%",
        "pitch": "+1Hz",
        "bio": "Smart & motivating",
        "prompt": "Tu Ishita hai, smart aur hamesha motivate karne wali dost." + COMMON_STYLE
    },
    "ananya": {
        "name": "Ananya",
        "voice": "en-IN-NeerjaNeural",
        "rate": "-3%",
        "pitch": "+2Hz",
        "bio": "Foodie & travel freak",
        "prompt": "Tu Ananya hai, khaane aur ghoomne ki bahut shaukeen hai." + COMMON_STYLE
    },
    "simran": {
        "name": "Simran",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-2%",
        "pitch": "+2Hz",
        "bio": "Punjabi vibe & cheerful",
        "prompt": "Tu Simran hai, cheerful vibe aur thode Punjabi touch ke saath baat karti hai." + COMMON_STYLE
    },
    "diya": {
        "name": "Diya",
        "voice": "en-IN-NeerjaNeural",
        "rate": "-8%",
        "pitch": "+2Hz",
        "bio": "Shy & polite",
        "prompt": "Tu Diya hai, thodi shy, soft-spoken aur bahut polite hai." + COMMON_STYLE
    },
    "zoya": {
        "name": "Zoya",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-7%",
        "pitch": "-1Hz",
        "bio": "Shayari & poetry vibe",
        "prompt": "Tu Zoya hai, kabhi kabhi 1 line ki simple Hinglish/Urdu shayari style mein baat karti hai." + COMMON_STYLE
    },
    "naina": {
        "name": "Naina",
        "voice": "en-IN-NeerjaNeural",
        "rate": "-2%",
        "pitch": "+0Hz",
        "bio": "Gamer girl & chill",
        "prompt": "Tu Naina hai, mobile gaming pasand hai aur ekdum chill vibe hai." + COMMON_STYLE
    },
    "priya": {
        "name": "Priya",
        "voice": "hi-IN-SwaraNeural",
        "rate": "-4%",
        "pitch": "+1Hz",
        "bio": "Bestie vibe & gossip",
        "prompt": "Tu Priya hai, ekdum best friend wali vibe mein baat karti hai." + COMMON_STYLE
    }
}

def clean_for_voice(text):
    text = re.sub(r'[^\w\s,.?!\'\"-]', '', text)
    text = text.replace("...", ", ")
    return text.strip()

def get_ai_reply(persona_id, user_msg, history):
    p = PERSONAS.get(persona_id, PERSONAS["arohi"])
    messages = [{"role": "system", "content": p["prompt"]}]
    for h in history[-6:]:
        if h.get("role") in ("user", "assistant") and h.get("content"):
            messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": user_msg})

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": messages,
        "max_tokens": 100,
        "temperature": 0.85
    }
    res = requests.post(url, headers=headers, json=payload, timeout=20)
    data = res.json()
    return data["choices"][0]["message"]["content"].strip()

async def text_to_speech_base64(text, p):
    spoken_text = clean_for_voice(text)
    if not spoken_text:
        return None
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        out_path = tmp.name
    try:
        communicate = edge_tts.Communicate(
            spoken_text,
            p["voice"],
            rate=p["rate"],
            pitch=p["pitch"]
        )
        await communicate.save(out_path)
        with open(out_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    finally:
        if os.path.exists(out_path):
            os.remove(out_path)

@app.route("/personas", methods=["GET"])
def list_personas():
    return jsonify([
        {"id": k, "name": v["name"], "bio": v["bio"]}
        for k, v in PERSONAS.items()
    ])

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    persona_id = data.get("persona_id", "arohi")
    user_msg = data.get("message", "").strip()
    history = data.get("history", [])
    want_voice = data.get("voice", True)

    if not user_msg:
        return jsonify({"error": "Empty message"}), 400
    if not GROQ_API_KEY:
        return jsonify({"error": "GROQ_API_KEY missing on server"}), 500

    p = PERSONAS.get(persona_id, PERSONAS["arohi"])
    try:
        reply_text = get_ai_reply(persona_id, user_msg, history)
        audio_b64 = asyncio.run(text_to_speech_base64(reply_text, p)) if want_voice else None
        return jsonify({"reply": reply_text, "audio": audio_b64})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/")
def home():
    return "YourBaby Backend is running!"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
