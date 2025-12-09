from docx import Document
import os
import re

def parse_rxmedia_files():
    """RXMEDIA dosyalarından ilaç etkileşimlerini çıkar"""
    ilaclar_path = r'c:\Users\berat\OneDrive\Masaüstü\Projelerim\ProspeX2\İlaçlar'
    ilac_dict = {}
    
    rxmedia_files = [
        'RXMEDIA REFERANSLI 25 KIRMIZI MAJOR ETKİLEŞİM.docx',
        'RXMEDIA REFERANSLI 25 SARI MODERATE ETKİLEŞİM.docx',
        'RXMEDIA REFERANSLI 25 YEŞİL.docx'
    ]
    
    for filename in rxmedia_files:
        file_path = os.path.join(ilaclar_path, filename)
        try:
            doc = Document(file_path)
            
            for para in doc.paragraphs:
                text = para.text.strip()
                pattern = r'([A-Za-zğüşıöçĞÜŞİÖÇ®]+)\s*\(([^)]+)\)\s*\+\s*([A-Za-zğüşıöçĞÜŞİÖÇ®/\s]+)\s*\(([^)]+)\)'
                matches = re.findall(pattern, text, re.UNICODE)
                
                for match in matches:
                    ilac1 = match[0].replace('®', '').strip()
                    etken1 = match[1].strip()
                    ilac2 = match[2].replace('®', '').strip().split('/')[0].strip()
                    etken2 = match[3].strip()
                    
                    if ilac1 not in ilac_dict:
                        ilac_dict[ilac1] = {'etken': set(), 'etkilesim': set()}
                    ilac_dict[ilac1]['etken'].add(etken1)
                    ilac_dict[ilac1]['etkilesim'].add(ilac2)
                    
                    if ilac2 not in ilac_dict:
                        ilac_dict[ilac2] = {'etken': set(), 'etkilesim': set()}
                    ilac_dict[ilac2]['etken'].add(etken2)
                    ilac_dict[ilac2]['etkilesim'].add(ilac1)
        except Exception as e:
            print(f"Hata ({filename}): {e}")
    
    return ilac_dict

def update_database():
    """Veritabanını güncelle"""
    data_file = r'c:\Users\berat\OneDrive\Masaüstü\Projelerim\ProspeX2\data\ilaclar.txt'
    
    # Mevcut ilaçları oku
    mevcut_ilaclar = set()
    try:
        with open(data_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip() and not line.startswith('#'):
                    ilac_adi = line.split('|')[0].strip()
                    mevcut_ilaclar.add(ilac_adi)
    except:
        pass
    
    # RXMEDIA'dan parse et
    ilac_dict = parse_rxmedia_files()
    
    # Yeni ilaçları ekle
    yeni_satirlar = []
    eklenen_sayisi = 0
    
    for ilac, data in sorted(ilac_dict.items()):
        if ilac not in mevcut_ilaclar:
            etkenler = ','.join(sorted(data['etken']))
            etkilesimler = ','.join(sorted(data['etkilesim']))
            yeni_satirlar.append(f"{ilac}|{etkenler}|{etkilesimler}\n")
            eklenen_sayisi += 1
    
    # Dosyaya ekle
    if yeni_satirlar:
        with open(data_file, 'a', encoding='utf-8') as f:
            for satir in yeni_satirlar:
                f.write(satir)
        print(f"✓ {eklenen_sayisi} yeni ilaç eklendi!")
    else:
        print("Yeni ilaç bulunamadı, tüm ilaçlar zaten mevcut.")
    
    # Toplam sayıyı göster
    toplam = len(mevcut_ilaclar) + eklenen_sayisi
    print(f"Toplam veritabanında {toplam} ilaç var.")
    
    return eklenen_sayisi

if __name__ == '__main__':
    update_database()
