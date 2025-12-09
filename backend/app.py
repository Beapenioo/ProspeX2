from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import os
from dotenv import load_dotenv
import PyPDF2
from openai import OpenAI

# .env dosyasını yükle
load_dotenv()

app = Flask(__name__)
CORS(app)

# Upload klasörü ayarları
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'pdf'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

# OpenAI client
openai_api_key = os.getenv('OPENAI_API_KEY')
client = OpenAI(api_key=openai_api_key) if openai_api_key and openai_api_key != 'your_openai_api_key_here' else None

# Veri dosyasının yolu
DATA_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'ilaclar.txt')

def load_medicines():
    """Text dosyasından ilaç verilerini yükle"""
    medicines = []
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Boş satırları ve yorum satırlarını atla
                if not line or line.startswith('#'):
                    continue
                
                # Veriyi parse et
                parts = line.split('|')
                if len(parts) == 3:
                    medicine = {
                        'name': parts[0].strip(),
                        'active_ingredients': [x.strip() for x in parts[1].split(',')],
                        'interactions': [x.strip() for x in parts[2].split(',')]
                    }
                    medicines.append(medicine)
    except FileNotFoundError:
        print(f"Veri dosyası bulunamadı: {DATA_FILE}")
    except Exception as e:
        print(f"Veri yüklenirken hata: {str(e)}")
    
    return medicines

def allowed_file(filename):
    """Dosya uzantısı kontrolü"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(pdf_path):
    """PDF'den metin çıkar"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
    except Exception as e:
        raise Exception(f"PDF okuma hatası: {str(e)}")

def analyze_with_gpt(prospectus_text):
    """ChatGPT ile prospektüs analizi"""
    if not client:
        return {
            'error': 'OpenAI API key bulunamadı. Lütfen .env dosyasına OPENAI_API_KEY ekleyin.',
            'active_ingredients': [],
            'interactions': [],
            'contraindications': []
        }
    
    try:
        prompt = f"""
Aşağıdaki ilaç prospektüsünü analiz et ve şu bilgileri JSON formatında çıkar:

1. Etken maddeler (active_ingredients): İlacın içerdiği ana etken maddeler
2. İlaç etkileşimleri (drug_interactions): Beraber kullanılmaması gereken ilaçlar
3. Kontrendikasyonlar (contraindications): Kullanılmaması gereken durumlar

Prospektüs:
{prospectus_text[:4000]}

SADECE JSON formatında yanıt ver, başka hiçbir açıklama ekleme:
{{
  "active_ingredients": ["etken1", "etken2"],
  "drug_interactions": ["ilaç1", "ilaç2"],
  "contraindications": ["durum1", "durum2"]
}}
"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Sen bir tıbbi asistansın. İlaç prospektüslerini analiz ederek önemli bilgileri JSON formatında çıkarıyorsun. Yanıtlarını SADECE geçerli JSON formatında ver, başka hiçbir açıklama ekleme."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1000,
            response_format={"type": "json_object"}
        )
        
        # JSON parse et
        import json
        content = response.choices[0].message.content.strip()
        
        # JSON temizleme (ekstra karakterleri kaldır)
        if content.startswith('```json'):
            content = content[7:]
        if content.startswith('```'):
            content = content[3:]
        if content.endswith('```'):
            content = content[:-3]
        content = content.strip()
        
        result = json.loads(content)
        return result
        
    except Exception as e:
        return {
            'error': f'ChatGPT analiz hatası: {str(e)}',
            'active_ingredients': [],
            'drug_interactions': [],
            'contraindications': []
        }

@app.route('/')
def home():
    """Ana sayfa"""
    return jsonify({
        'message': 'İlaç Prospektüs API',
        'endpoints': {
            '/api/medicines': 'Tüm ilaçları listele',
            '/api/medicines/<name>': 'Belirli bir ilacın detaylarını getir',
            '/api/analyze-pdf': 'PDF prospektüs analizi (POST)'
        }
    })

@app.route('/api/medicines')
def get_medicines():
    """Tüm ilaçları listele"""
    medicines = load_medicines()
    return jsonify(medicines)

@app.route('/api/medicines/<name>')
def get_medicine(name):
    """Belirli bir ilacın detaylarını getir"""
    medicines = load_medicines()
    
    # İlacı bul (büyük-küçük harf duyarsız)
    for medicine in medicines:
        if medicine['name'].lower() == name.lower():
            return jsonify(medicine)
    
    return jsonify({'error': 'İlaç bulunamadı'}), 404

@app.route('/api/analyze-pdf', methods=['POST'])
def analyze_pdf():
    """PDF prospektüs yükle ve analiz et"""
    
    # Dosya var mı kontrol et
    if 'file' not in request.files:
        return jsonify({'error': 'Dosya bulunamadı'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'Dosya seçilmedi'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Sadece PDF dosyaları kabul edilir'}), 400
    
    try:
        # Dosyayı kaydet
        filename = 'temp_prospectus.pdf'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # PDF'den metin çıkar
        text = extract_text_from_pdf(filepath)
        
        # ChatGPT ile analiz et
        analysis = analyze_with_gpt(text)
        
        # Geçici dosyayı sil
        try:
            os.remove(filepath)
        except:
            pass
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'extracted_text_preview': text[:500] + '...' if len(text) > 500 else text
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Backend sunucusu başlatılıyor...")
    print(f"Veri dosyası: {DATA_FILE}")
    print(f"Upload klasörü: {UPLOAD_FOLDER}")
    print(f"OpenAI API: {'✓ Yapılandırıldı' if client else '✗ API key bulunamadı'}")
    app.run(debug=True, host='127.0.0.1', port=5000)
