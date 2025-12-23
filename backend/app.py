from flask import Flask, jsonify, request
from flask_cors import CORS
import os
from dotenv import load_dotenv
import PyPDF2
from openai import OpenAI
import json
import traceback

load_dotenv()

app = Flask(__name__)
CORS(app)

# OpenAI client
openai_api_key = os.getenv('OPENAI_API_KEY')
client = OpenAI(api_key=openai_api_key) if openai_api_key and openai_api_key != 'your_openai_api_key_here' else None

# JSON dosyası yolu
JSON_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'titck_medicines.json')

ILACLAR_DIR = os.path.join(os.path.dirname(__file__), '..', 'İlaçlar')

def resolve_pdf_path(stored_path: str):
    """Verilen kaydedilmiş PDF yolu geçersizse, mevcut proje yapısına göre düzelt.
    1) Yol geçerliyse olduğu gibi döndür
    2) Değilse, sadece dosya adını al ve İlaçlar/ klasöründe ara
    3) Bulamazsak None döndür
    """
    try:
        if stored_path and os.path.exists(stored_path):
            return stored_path
    except Exception:
        pass
    try:
        basename = os.path.basename(stored_path) if stored_path else None
        if basename:
            candidate = os.path.join(ILACLAR_DIR, basename)
            if os.path.exists(candidate):
                return candidate
    except Exception:
        pass
    return None

def load_medicines():
    """JSON dosyasından TİTCK ilaç verilerini yükle"""
    try:
        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            medicines_data = json.load(f)
        
        # Frontend formatına dönüştür
        medicines = []
        for med in medicines_data:
            medicines.append({
                'name': med['ilac_adi'],
                'active_ingredient': med['etken_madde'],
                'company': med['firma'],
                'kub_pdf': med.get('kub_path'),
                'kt_pdf': med.get('kt_path'),
                'kub_downloaded': med.get('kub_downloaded', False),
                'kt_downloaded': med.get('kt_downloaded', False)
            })
        
        return medicines
    except FileNotFoundError:
        print(f"❌ JSON dosyası bulunamadı: {JSON_FILE}")
        return []
    except Exception as e:
        print(f"❌ Veri yüklenirken hata: {str(e)}")
        return []

def extract_text_from_pdf(pdf_path):
    """PDF'den metin çıkar"""
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                # PyPDF2 extract_text() bazı sayfalarda None döndürebilir
                extracted = page.extract_text()
                text += (extracted or "") + "\n"
            return text
    except Exception as e:
        raise Exception(f"PDF okuma hatası: {str(e)}")

def analyze_drug_interactions(medicine1_name, medicine1_text, medicine2_name, medicine2_text):
    """
    İki ilacın prospektüsünü analiz ederek etkileşim riskini belirle
    """
    if not client:
        return {
            'error': 'OpenAI API key bulunamadı',
            'risk_level': 'unknown',
            'mechanism': '',
            'clinical_outcome': '',
            'action': ''
        }
    
    try:
        prompt = f"""
Sen bir klinik farmakoloji uzmanısın. Aşağıdaki iki ilacın prospektüslerini analiz et ve etkileşim riskini belirle.

İLAÇ 1: {medicine1_name}
PROSPEKTÜsÜ:
{medicine1_text[:3000]}

İLAÇ 2: {medicine2_name}
PROSPEKTÜSÜ:
{medicine2_text[:3000]}

GÖREV:
1. Bu iki FARKLI ilaç arasında etkileşim var mı? (İlaç adlarını kontrol et - eğer aynısıysa kontradikasyon!)
2. Risk seviyesi nedir? (minor/moderate/major/contraindicated)
3. Etkileşim mekanizması nedir? (varsa)
4. Klinik sonuç nedir?
5. Önerilen aksiyon nedir?

SADECE JSON formatında yanıt ver:
{{
  "interaction_exists": true/false,
  "same_drug": false,
  "risk_level": "minor" veya "moderate" veya "major" veya "contraindicated",
  "mechanism": "Etkileşim mekanizması açıklaması veya 'Etkileşim yok'",
  "clinical_outcome": "Klinik sonuç veya 'Uygun kombinasyon'",
  "action": "Önerilen aksiyon",
  "references": ["İlaç etkileşeni bölümden alınan bilgiler"]
}}

ÖNEMLİ: 
- risk_level sadece şu değerlerden biri olabilir: "minor", "moderate", "major", "contraindicated"
- Eğer aynı ilacsa same_drug: true olmalı
- İlaçlar farklıysa ama etkileşim yoksa interaction_exists: false, risk_level: "minor"
"""
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Sen bir klinik farmakoloji uzmanısın. İlaç prospektüslerini analiz ederek ilaç etkileşimlerini değerlendiriyorsun. Yanıtlarını SADECE geçerli JSON formatında ver. Eğer iki ilaç AYNIYSA ve sadece dozları farklıysa, bu kontradikasyon olarak işaretle."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=1500,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content.strip()
        result = json.loads(content)
        return result
        
    except Exception as e:
        return {
            'error': f'Analiz hatası: {str(e)}',
            'risk_level': 'unknown',
            'mechanism': '',
            'clinical_outcome': '',
            'action': ''
        }

@app.route('/')
def home():
    return jsonify({
        'message': 'İlaç Etkileşim Analiz API',
        'endpoints': {
            '/api/medicines': 'Tüm ilaçları listele',
            '/api/check-interaction': 'İki ilaç arasında etkileşim kontrol et (POST)',
            '/api/demo-interactions': 'Demo: Bilinen etkileşim örnekleri'
        }
    })

@app.route('/api/demo-interactions')
def demo_interactions():
    """Demo: Bilinen ilaç etkileşim örnekleri"""
    return jsonify({
        'success': True,
        'demo_examples': [
            {
                'risk_level': 'major',
                'color': 'red',
                'medicine1': 'Warfarin (Kan Sulandırıcı)',
                'medicine2': 'Aspirin (NSAID)',
                'mechanism': 'Her ikisi de trombosit agregasyonu inhibe eder',
                'clinical_outcome': 'Kanama riski artar',
                'action': 'Kaçınılmalı veya yakından izlenmelidir',
                'test_note': 'Türkiye\'deki veride bu ilaçlar yok. Verideki benzer kombinasyonları deneyin.'
            },
            {
                'risk_level': 'moderate',
                'color': 'yellow',
                'medicine1': 'Metoprolol (Beta Blokeri)',
                'medicine2': 'Verapamil (Kalsiyum Antagonisti)',
                'mechanism': 'Her ikisi AV iletişim hızını azaltır',
                'clinical_outcome': 'Bradikardi, hipotansiyon riski',
                'action': 'Doza göre ayarlama gerekebilir',
                'test_note': 'Verideki ilaçlardan birini seçip test edin'
            },
            {
                'risk_level': 'minor',
                'color': 'green',
                'medicine1': 'Paracetamol (Ateş Düşürücü)',
                'medicine2': 'Vitamin C (Takviye)',
                'mechanism': 'Önemli etkileşim yok',
                'clinical_outcome': 'Güvenli kombinasyon',
                'action': 'Birlikte kullanılabilir',
                'test_note': 'Verideki kombinasyonlar genellikle bu seviye çıkıyor'
            }
        ],
        'note': 'Frontend\'den test etmek için: ABİLİFY 10 MG TABLET + ABİZOL 10 MG TABLET gibi aynı ilacın farklı formlarını deneyin.'
    })

@app.route('/api/medicines')
def get_medicines():
    """TİTCK'dan çekilen ilaçları listele"""
    medicines = load_medicines()
    return jsonify({
        'success': True,
        'count': len(medicines),
        'medicines': medicines
    })

@app.route('/api/check-interaction', methods=['POST'])
def check_interaction():
    """
    İki ilaç arasında etkileşim kontrol et
    Body: { "medicine1": "İlaç Adı 1", "medicine2": "İlaç Adı 2" }
    """
    try:
        data = request.get_json()
        medicine1_name = data.get('medicine1')
        medicine2_name = data.get('medicine2')
        
        if not medicine1_name or not medicine2_name:
            return jsonify({'error': 'İki ilaç adı gerekli'}), 400
        
        # İlaçları bul
        medicines = load_medicines()
        med1 = next((m for m in medicines if m['name'].lower() == medicine1_name.lower()), None)
        med2 = next((m for m in medicines if m['name'].lower() == medicine2_name.lower()), None)
        
        if not med1 or not med2:
            return jsonify({'error': 'İlaçlar bulunamadı'}), 404
        
        # ⚠️ KONTROL: Aynı etken madde veya türevi ise kontrendike!
        def normalize_ingredient(ingredient):
            """Etken madde adını normalize et (tuz formlarını kaldır)"""
            ing = ingredient.upper().strip()
            # Tuz formlarını temizle
            suffixes = [' SİTRAT', ' SITRAT', ' HİDROKLORÜR', ' HIDROKLORUR', ' SODYUM', 
                       ' POTASYUM', ' SÜLFAT', ' SULFAT', ' FOSFAT', ' ASETAT', 
                       ' FUMARAT', ' MALEAT', ' TARTRAT', ' LAKTAT', ' MONOHIDRAT', ' DIHIDRAT']
            for suffix in suffixes:
                if ing.endswith(suffix):
                    ing = ing[:-len(suffix)].strip()
            return ing
        
        ing1 = normalize_ingredient(med1['active_ingredient'])
        ing2 = normalize_ingredient(med2['active_ingredient'])
        
        if ing1 == ing2:
            return jsonify({
                'success': True,
                'medicine1': {
                    'name': med1['name'],
                    'active_ingredient': med1['active_ingredient'],
                    'company': med1['company']
                },
                'medicine2': {
                    'name': med2['name'],
                    'active_ingredient': med2['active_ingredient'],
                    'company': med2['company']
                },
                'interaction': {
                    'interaction_exists': True,
                    'same_drug': True,
                    'risk_level': 'contraindicated',
                    'mechanism': f'İki ilaç da aynı etken maddeyi içeriyor ({ing1}). Aynı ilacın farklı formülasyonlarının eşzamanlı kullanımı duplikasyon terapisine yol açar ve toksik seviyelere ulaşabilir.',
                    'clinical_outcome': 'Ciddi toksisitet, overdoz riski, yan etkilerin şiddetlenmesi, organ hasarı riski. Kan seviyelerinde tehlikeli artış beklenir.',
                    'action': 'KESİNLİKLE KAÇINILMALI! Bu ilaçlar asla birlikte kullanılmamalıdır. Doktor kontrolünde sadece biri tercih edilmelidir.',
                    'references': ['İlaç prospektüsü: Aynı etken madde duplikasyonu kontrendikedir', 'Farmakokinetik: Toksik doz aşımı riski']
                }
            })
        
        # PDF yollarını çöz
        kub1 = resolve_pdf_path(med1.get('kub_pdf'))
        kub2 = resolve_pdf_path(med2.get('kub_pdf'))
        if not kub1 or not kub2:
            return jsonify({'error': 'PDF prospektüsler bulunamadı veya erişilemedi'}), 404
        
        # PDF'lerden metin çıkar
        text1 = extract_text_from_pdf(kub1)
        text2 = extract_text_from_pdf(kub2)
        
        # ChatGPT ile analiz et (ilaç adlarını da gönder)
        interaction = analyze_drug_interactions(medicine1_name, text1, medicine2_name, text2)
        
        return jsonify({
            'success': True,
            'medicine1': {
                'name': med1['name'],
                'active_ingredient': med1['active_ingredient'],
                'company': med1['company']
            },
            'medicine2': {
                'name': med2['name'],
                'active_ingredient': med2['active_ingredient'],
                'company': med2['company']
            },
            'interaction': interaction
        })
        
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/check-interaction-pdf', methods=['POST'])
def check_interaction_pdf():
    """
    Yüklenen iki PDF prospektüsünü analiz et
    """
    text1 = None
    text2 = None
    tmp1_path = None
    tmp2_path = None
    
    try:
        # PDF dosyalarını al
        if 'pdf1' not in request.files or 'pdf2' not in request.files:
            return jsonify({'error': 'Her iki PDF dosyası gerekli'}), 400
        
        pdf1 = request.files['pdf1']
        pdf2 = request.files['pdf2']
        
        if pdf1.filename == '' or pdf2.filename == '':
            return jsonify({'error': 'PDF dosyaları seçilmedi'}), 400
        
        # Geçici olarak kaydet ve metin çıkar
        import tempfile
        
        # PDF 1
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp1:
            tmp1_path = tmp1.name
            pdf1.save(tmp1_path)
        
        # PDF 1'den metin çıkar
        text1 = extract_text_from_pdf(tmp1_path)
        
        # PDF 2
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp2:
            tmp2_path = tmp2.name
            pdf2.save(tmp2_path)
        
        # PDF 2'den metin çıkar
        text2 = extract_text_from_pdf(tmp2_path)
        
        if not text1 or not text2:
            return jsonify({'error': 'PDF\'lerden metin çıkarılamadı'}), 400
        
        # ChatGPT ile analiz et
        medicine1_name = pdf1.filename.replace('.pdf', '')
        medicine2_name = pdf2.filename.replace('.pdf', '')
        
        interaction = analyze_drug_interactions(medicine1_name, text1, medicine2_name, text2)
        
        return jsonify({
            'success': True,
            'interaction': interaction
        })
        
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': f'PDF analiz hatası: {str(e)}'}), 500
    
    finally:
        # Geçici dosyaları temizle
        try:
            if tmp1_path and os.path.exists(tmp1_path):
                os.unlink(tmp1_path)
        except Exception:
            pass
        
        try:
            if tmp2_path and os.path.exists(tmp2_path):
                os.unlink(tmp2_path)
        except Exception:
            pass

if __name__ == '__main__':
    print("\n" + "="*70)
    print("🚀 İLAÇ ETKİLEŞİM ANALİZ SİSTEMİ")
    print("="*70)
    print(f"📊 Veri kaynağı: {JSON_FILE}")
    print(f"🤖 OpenAI: {'✓ Yapılandırıldı' if client else '✗ API key bulunamadı'}")
    
    medicines = load_medicines()
    print(f"💊 Yüklenen ilaç sayısı: {len(medicines)}")
    
    if medicines:
        downloaded = sum(1 for m in medicines if m.get('kub_downloaded'))
        print(f"📥 PDF'i indirilmiş: {downloaded}/{len(medicines)}")
    
    print("="*70 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=5000)