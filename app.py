import json
import os
import firebase_admin
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from firebase_admin import credentials, firestore
from langchain_ollama import OllamaLLM

app = Flask(__name__)
CORS(app)

# --- 1. SETUP FIREBASE ---
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# --- 2. SETUP AI LOKAL ---
llm = OllamaLLM(model="llama3.2:3b")

# --- 3. FUNGSI AMBIL DATA PENGETAHUAN ---
def get_comprehensive_knowledge(face_shape, is_scanned):
    try:
        with open("data/dataset.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        
        # Ambil Tips Umum (Selalu disertakan)
        general = data.get('general_tips', {})
        tips_umum = f"Tips Masalah Rambut: {general['masalah_rambut']}. Tren: {general['tren_2025']}"
        
        if is_scanned:
            # Cari data spesifik wajah
            for item in data['face_shape_data']:
                if item['face_shape'].lower() == face_shape.lower():
                    return f"DATA WAJAH {face_shape}: {item['knowledge_base']}. Saran Pria: {item['gender_data']['male']}. Saran Wanita: {item['gender_data']['female']}. Hijab: {item['hijab_lifestyle']}. + INFO UMUM: {tips_umum}"
        
        return f"Hanya Info Umum: {tips_umum}"
    except:
        return "Berikan saran dasar kesehatan rambut."

# --- 4. ROUTE UTAMA ---
@app.route('/')
def index():
    return render_template('index.html')

# --- 5. ROUTE CHAT (LOGIKA PALING LUAS) ---
@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        user_id = data.get('userId')
        user_msg = data.get('message', '').lower()

        # A. Cek Firestore (Sudah Scan atau Belum?)
        docs = db.collection('style_history')\
                 .where('userId', '==', user_id)\
                 .order_by('timestamp', direction=firestore.Query.DESCENDING)\
                 .limit(1).get()
        
        face_shape = "Unknown"
        is_scanned = False

        if docs:
            face_shape = docs[0].to_dict().get('face_shape', 'Unknown')
            is_scanned = True

        # B. Siapkan Konteks Berdasarkan Status
        knowledge = get_comprehensive_knowledge(face_shape, is_scanned)

        # C. System Prompt yang Sangat Luas
        system_instruction = f"""
        Anda adalah 'MyHeadStyle Global Consultant'. 
        Tugas Anda adalah menjadi pakar kecantikan, rambut, dan fashion.

        REFERENSI DATA: {knowledge}

        STATUS USER: {"SUDAH SCAN (" + face_shape + ")" if is_scanned else "BELUM SCAN"}

        INSTRUKSI JAWABAN:
        1. Jika user menyapa (Hai/Halo), jawab dengan ramah. Sebutkan status scan mereka.
        2. Jika BELUM SCAN: 
           - Tetaplah sangat membantu! Jawab semua pertanyaan tentang kesehatan rambut, tips rontok/ketombe, atau tren umum.
           - Jika ditanya gaya yang cocok, katakan: "Saya belum tahu bentuk wajahmu, yuk scan dulu agar saran saya 100% akurat. Tapi secara umum, gaya {face_shape} lagi ngetren lho!"
        3. Jika SUDAH SCAN:
           - Berikan saran gaya rambut, kacamata, dan outfit yang sangat spesifik untuk wajah {face_shape}.
        4. Jika tanya masalah rambut (rontok/kering), gunakan data 'General Tips'.
        """

        full_prompt = f"{system_instruction}\n\nUser: {user_msg}\nAI:"
        response = llm.invoke(full_prompt)

        return jsonify({
            "reply": response,
            "face_shape": face_shape,
            "is_scanned": is_scanned
        })

    except Exception as e:
        return jsonify({"reply": f"Maaf, ada gangguan teknis: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)