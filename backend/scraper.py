import requests
from bs4 import BeautifulSoup
import time
import json
import os
import re
import argparse
import csv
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
        
        # Data klasörünü oluştur
        self.data_folder = os.path.join(os.path.dirname(__file__), '..', 'data')
        os.makedirs(self.data_folder, exist_ok=True)
    
    def get_csrf_token(self):
        """CSRF token'ını al"""
        try:
            response = self.session.get(f"{self.base_url}/kubkt")
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Meta tag'den al
            csrf_meta = soup.find('meta', {'name': 'csrf-token'})
            if csrf_meta:
                return csrf_meta.get('content')
            
            # Input field'dan al
            csrf_input = soup.find('input', {'name': '_token'})
            if csrf_input:
                return csrf_input.get('value')
            
            # Script içinden al
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and '_token' in script.string:
                    match = re.search(r'_token["\s:]+([a-zA-Z0-9]{40,})', script.string)
                    if match:
                        return match.group(1)
            
            return None
        except Exception as e:
            print(f"❌ Token hatası: {str(e)}")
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
            self.session.get(f"{self.base_url}/kubkt")
            token = self.get_csrf_token()
            
            if not token:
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
            
            response = self.session.post(self.ajax_url, data=payload, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            print(f"❌ AJAX hatası: {str(e)}")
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
    
    def scrape_all(self, max_records=None, batch_size=100, batch_sleep=1.0, pdf_sleep=0.3):
        """Tüm ilaçları scrape et. İnterrupt durumunda kısmi veriyi korumak için her batch sonrası kaydeder."""
        print("\n" + "="*70)
        print("🚀 TİTCK SCRAPER BAŞLATILDI")
        print("="*70 + "\n")
        
        all_medicines = []
        start = 0
        total_downloaded_kub = 0
        total_downloaded_kt = 0
        total_skipped = 0
        total_errors = 0
        
        # Çıktı dosya yolları
        output_file = os.path.join(self.data_folder, 'titck_medicines.json')
        csv_file = os.path.join(self.data_folder, 'titck_medicines.csv')

        def save_outputs(records):
            """JSON ve CSV'yi atomik yazar; kısmi sonuçları korur."""
            if not records:
                return
            tmp_json = output_file + ".tmp"
            with open(tmp_json, 'w', encoding='utf-8') as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
            os.replace(tmp_json, output_file)

            tmp_csv = csv_file + ".tmp"
            with open(tmp_csv, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=records[0].keys())
                writer.writeheader()
                writer.writerows(records)
            os.replace(tmp_csv, csv_file)

        # İlk batch'i çek
        first_batch = self.scrape_ajax_data(start=0, length=batch_size)
        
        if not first_batch or 'recordsTotal' not in first_batch:
            print("❌ Veri alınamadı!")
            return []
        
        total_records = first_batch['recordsTotal']
        print(f"📊 Toplam {total_records} ilaç bulundu\n")
        
        if max_records:
            total_records = min(total_records, max_records)
            batch_size = min(batch_size, max_records)
            print(f"🔧 TEST MODU: {total_records} ilaç çekilecek\n")
        
        page = 0
        while start < total_records:
            page += 1
            remaining = total_records - start
            current_batch_size = min(batch_size, remaining)
            
            print(f"\n📥 Sayfa {page}: {start}-{min(start + current_batch_size, total_records)} / {total_records}")
            
            data = self.scrape_ajax_data(start=start, length=current_batch_size)
            
            if not data or 'data' not in data:
                print("⚠️ Veri alınamadı")
                start += current_batch_size
                continue
            
            print(f"   ✅ {len(data['data'])} kayıt alındı")
            
            for i, row in enumerate(data['data'], 1):
                # Verileri al
                medicine = {
                    'ilac_adi': row.get('name', ''),
                    'etken_madde': row.get('element', ''),
                    'firma': row.get('firmName', ''),
                    'kub_tarih': row.get('confirmationDateKub', ''),
                    'kt_tarih': row.get('confirmationDateKt', ''),
                    'kub_pdf_url': self.extract_pdf_link(row.get('documentPathKub', '')),
                    'kt_pdf_url': self.extract_pdf_link(row.get('documentPathKt', '')),
                    'kub_downloaded': False,
                    'kt_downloaded': False,
                    'kub_path': None,
                    'kt_path': None
                }
                
                print(f"   {i}. 💊 {medicine['ilac_adi'][:60]}")
                
                # Küb PDF indir
                if medicine['kub_pdf_url']:
                    result = self.download_pdf(medicine['kub_pdf_url'], medicine['ilac_adi'], 'kub')
                    if result['success']:
                        medicine['kub_downloaded'] = True
                        medicine['kub_path'] = result['path']
                        if not result.get('skipped'):
                            print(f"      ✅ Küb PDF indirildi")
                            total_downloaded_kub += 1
                        else:
                            total_skipped += 1
                    else:
                        print(f"      ❌ Küb hatası: {result.get('error')}")
                        total_errors += 1
                    time.sleep(pdf_sleep)
                
                # Kt PDF indir
                if medicine['kt_pdf_url']:
                    result = self.download_pdf(medicine['kt_pdf_url'], medicine['ilac_adi'], 'kt')
                    if result['success']:
                        medicine['kt_downloaded'] = True
                        medicine['kt_path'] = result['path']
                        if not result.get('skipped'):
                            print(f"      ✅ Kt PDF indirildi")
                            total_downloaded_kt += 1
                        else:
                            total_skipped += 1
                    else:
                        print(f"      ❌ Kt hatası: {result.get('error')}")
                        total_errors += 1
                    time.sleep(pdf_sleep)
                
                all_medicines.append(medicine)
            
            start += current_batch_size
            time.sleep(batch_sleep)
        
            # Kısmi sonucu kaydet (batch sonunda)
            save_outputs(all_medicines)
        
        # Özet
        print("\n" + "="*70)
        print("📊 ÖZET")
        print("="*70)
        print(f"✅ Toplam ilaç: {len(all_medicines)}")
        print(f"📥 Yeni Küb PDF: {total_downloaded_kub}")
        print(f"📥 Yeni Kt PDF: {total_downloaded_kt}")
        print(f"⏭️  Atlanılan: {total_skipped}")
        print(f"❌ Hatalar: {total_errors}")
        print(f"\n💾 JSON: {output_file}")
        print(f"📊 CSV: {csv_file}")
        print(f"📁 PDF Klasörü: {self.pdf_folder}")
        print("="*70 + "\n")
        
        # Final kayıt
        save_outputs(all_medicines)
        return all_medicines

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="TİTCK scraper")
    parser.add_argument('--max', type=int, default=None, help='Çekilecek maksimum ilaç sayısı (None = hepsi)')
    parser.add_argument('--batch-size', type=int, default=100, help='AJAX batch boyutu (varsayılan 100)')
    parser.add_argument('--sleep', type=float, default=1.0, help='Her batch sonrası bekleme (saniye)')
    parser.add_argument('--pdf-sleep', type=float, default=0.3, help='Her PDF indirme sonrası bekleme (saniye)')
    args = parser.parse_args()

    scraper = TITCKScraper()

    # Varsayılan: tüm ilaçları çek (max=None). İstersen --max 50 gibi sınır koy.
    scraper.scrape_all(
        max_records=args.max,
        batch_size=args.batch_size,
        batch_sleep=args.sleep,
        pdf_sleep=args.pdf_sleep
    )