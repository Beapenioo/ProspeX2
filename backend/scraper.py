import requests
from bs4 import BeautifulSoup
import time
import json
import os
from urllib.parse import urljoin

class TITCKScraper:
    """TİTCK sitesinden ilaç bilgilerini çeken scraper"""
    
    def __init__(self):
        self.base_url = "https://www.titck.gov.tr"
        self.ajax_url = "https://www.titck.gov.tr/getkubktviewdatatable"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.titck.gov.tr/kubkt',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'X-Requested-With': 'XMLHttpRequest'
        })
        self.pdf_folder = os.path.join(os.path.dirname(__file__), '..', 'İlaçlar')
        os.makedirs(self.pdf_folder, exist_ok=True)
    
    def get_csrf_token(self):
        """CSRF token'ını al"""
        try:
            response = self.session.get(f"{self.base_url}/kubkt")
            
            # Debug: HTML'i kaydet
            debug_file = 'debug_page_source.html'
            with open(debug_file, 'w', encoding='utf-8') as f:
                f.write(response.text)
            print(f"📄 Debug: HTML kaydedildi -> {debug_file}")
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 1. Yöntem: Meta tag
            csrf_meta = soup.find('meta', {'name': 'csrf-token'})
            if csrf_meta:
                token = csrf_meta.get('content')
                print(f"✅ CSRF token bulundu (meta): {token[:20]}...")
                return token
            
            # 2. Yöntem: Input field
            csrf_input = soup.find('input', {'name': '_token'})
            if csrf_input:
                token = csrf_input.get('value')
                print(f"✅ CSRF token bulundu (input): {token[:20]}...")
                return token
            
            # 3. Yöntem: Script içinde
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and '_token' in script.string:
                    # Token'ı regex ile çek
                    import re
                    match = re.search(r'_token["\s:]+([a-zA-Z0-9]{40,})', script.string)
                    if match:
                        token = match.group(1)
                        print(f"✅ CSRF token bulundu (script): {token[:20]}...")
                        return token
            
            print("⚠️ CSRF token bulunamadı! HTML dosyasını kontrol et.")
            return None
            
        except Exception as e:
            print(f"❌ CSRF token hatası: {str(e)}")
            return None
    
    def extract_pdf_link(self, html_cell):
        """HTML hücresinden PDF linkini çıkar"""
        try:
            soup = BeautifulSoup(html_cell, 'html.parser')
            link = soup.find('a', href=True)
            if link:
                return urljoin(self.base_url, link['href'])
        except:
            pass
        return None
    
    def scrape_ajax_data(self, start=0, length=100):
        """AJAX endpoint'inden veri çek"""
        try:
            # İlk önce ana sayfayı ziyaret et (cookie için)
            self.session.get(f"{self.base_url}/kubkt")
            
            # Token'ı al
            token = self.get_csrf_token()
            if not token:
                print("❌ Token alınamadı!")
                print("💡 Alternatif: Token olmadan deneniyor...")
                # Token olmadan dene
                token = ""
            
            payload = {
                '_token': token,
                'draw': 1,
                'start': start,
                'length': length,
                'search[value]': '',
                'order[0][column]': 0,
                'order[0][dir]': 'asc'
            }
            
            print(f"📤 POST isteği gönderiliyor: start={start}, length={length}")
            
            response = self.session.post(
                self.ajax_url,
                data=payload,
                timeout=30
            )
            
            print(f"📥 Yanıt: HTTP {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print(f"✅ JSON parse edildi, {len(data.get('data', []))} kayıt")
                    return data
                except json.JSONDecodeError:
                    print(f"❌ JSON parse hatası: {response.text[:200]}")
                    return None
            else:
                print(f"❌ HTTP {response.status_code}: {response.text[:500]}")
                return None
                
        except Exception as e:
            print(f"❌ AJAX hatası: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def download_pdf(self, pdf_url, medicine_name, pdf_type='kub'):
        """PDF prospektüsü indir"""
        try:
            safe_name = "".join(c for c in medicine_name if c.isalnum() or c in (' ', '_', '-')).rstrip()
            safe_name = safe_name[:100]
            pdf_path = os.path.join(self.pdf_folder, f"{safe_name}_{pdf_type}.pdf")
            
            if os.path.exists(pdf_path):
                return {'success': True, 'path': pdf_path, 'skipped': True}
            
            response = self.session.get(pdf_url, timeout=30)
            
            if response.status_code == 200 and response.content:
                with open(pdf_path, 'wb') as f:
                    f.write(response.content)
                return {'success': True, 'path': pdf_path, 'skipped': False}
            else:
                return {'success': False, 'error': f'HTTP {response.status_code}'}
                
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def scrape_all(self, max_records=None):
        """Tüm ilaçları scrape et ve PDF'leri indir"""
        print("\n" + "="*70)
        print("🚀 TİTCK SCRAPER BAŞLATILDI")
        print("="*70 + "\n")
        
        all_medicines = []
        start = 0
        batch_size = 100
        total_downloaded_kub = 0
        total_downloaded_kt = 0
        total_skipped = 0
        total_errors = 0
        
        first_batch = self.scrape_ajax_data(start=0, length=batch_size)
        
        if not first_batch or 'recordsTotal' not in first_batch:
            print("❌ Veri alınamadı!")
            return []
        
        total_records = first_batch['recordsTotal']
        print(f"📊 Toplam {total_records} ilaç bulundu\n")
        
        # max_records ayarlanmışsa, batch_size'ı ona göre ayarla
        if max_records:
            total_records = min(total_records, max_records)
            batch_size = min(batch_size, max_records)  # ← YENİ: batch_size'ı da sınırla
            print(f"🔧 TEST MODU: {total_records} ilaç çekilecek\n")
        
        while start < total_records:
            print(f"\n📥 Sayfa: {start}-{min(start + batch_size, total_records)} / {total_records}")
            
            # Kalan kayıt sayısını hesapla
            remaining = total_records - start
            current_batch_size = min(batch_size, remaining)  # ← YENİ: Kalan kayıt sayısını hesapla
            
            data = self.scrape_ajax_data(start=start, length=current_batch_size)
            
            if not data or 'data' not in data:
                print("⚠️ Veri alınamadı, devam ediliyor...")
                start += current_batch_size
                continue
            
            for row in data['data']:
                medicine = {
                    'ilac_adi': row['name'],
                    'etken_madde': row['element'],
                    'firma': row['firmName'],
                    'kub_tarih': row.get('confirmationDateKub', ''),
                    'kt_tarih': row.get('confirmationDateKt', ''),
                    'kub_pdf': self.extract_pdf_link(row.get('documentPathKub', '')),
                    'kt_pdf': self.extract_pdf_link(row.get('documentPathKt', '')),
                    'kub_downloaded': False,
                    'kt_downloaded': False
                }
                
                print(f"  💊 {medicine['ilac_adi'][:50]}")
                
                if medicine['kub_pdf']:
                    result = self.download_pdf(medicine['kub_pdf'], medicine['ilac_adi'], 'kub')
                    if result['success']:
                        medicine['kub_downloaded'] = True
                        medicine['kub_path'] = result['path']
                        if result.get('skipped'):
                            total_skipped += 1
                        else:
                            print("    ✅ Küb PDF indirildi")
                            total_downloaded_kub += 1
                    else:
                        print(f"    ❌ Küb PDF hatası: {result.get('error')}")
                        total_errors += 1
                    time.sleep(0.5)
                
                if medicine['kt_pdf']:
                    result = self.download_pdf(medicine['kt_pdf'], medicine['ilac_adi'], 'kt')
                    if result['success']:
                        medicine['kt_downloaded'] = True
                        medicine['kt_path'] = result['path']
                        if result.get('skipped'):
                            total_skipped += 1
                        else:
                            print("    ✅ Kt PDF indirildi")
                            total_downloaded_kt += 1
                    else:
                        print(f"    ❌ Kt PDF hatası: {result.get('error')}")
                        total_errors += 1
                    time.sleep(0.5)
                
                all_medicines.append(medicine)
            
            start += current_batch_size  # ← YENİ: current_batch_size kullan
            time.sleep(1)
        
        output_file = os.path.join(os.path.dirname(__file__), '..', 'data', 'titck_scrape.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_medicines, f, ensure_ascii=False, indent=2)
        
        print("\n" + "="*70)
        print("📊 ÖZET")
        print("="*70)
        print(f"✅ Toplam ilaç: {len(all_medicines)}")
        print(f"📥 Yeni Küb PDF: {total_downloaded_kub}")
        print(f"📥 Yeni Kt PDF: {total_downloaded_kt}")
        print(f"⏭️  Atlanılan: {total_skipped}")
        print(f"❌ Hata: {total_errors}")
        print(f"💾 JSON: {output_file}")
        print(f"📁 PDF Klasörü: {self.pdf_folder}")
        print("="*70 + "\n")
        
        return all_medicines

if __name__ == '__main__':
    scraper = TITCKScraper()
    
    print("⚠️  TEST MODU: İlk 10 ilaç scraped olacak")
    print("Tüm ilaçlar için: scraper.scrape_all(max_records=None)\n")
    
    results = scraper.scrape_all(max_records=5)  # Daha küçük test