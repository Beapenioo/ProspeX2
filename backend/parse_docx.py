from docx import Document
import os
import re

def parse_rxmedia_files():
    """RXMEDIA dosyalarından ilaç etkileşimlerini çıkar"""
    ilaclar_path = r'c:\Users\berat\OneDrive\Masaüstü\Projelerim\ProspeX2\İlaçlar'
    
    # İlaç verilerini topla
    ilac_dict = {}  # {ilaç_adı: {'etken': set(), 'etkilesim': set()}}
    
    # RXMEDIA dosyalarını oku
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
                
                # "İlaç1 (Etken1) + İlaç2 (Etken2)" formatını ara
                pattern = r'([A-Za-zğüşıöçĞÜŞİÖÇ®]+)\s*\(([^)]+)\)\s*\+\s*([A-Za-zğüşıöçĞÜŞİÖÇ®/\s]+)\s*\(([^)]+)\)'
                matches = re.findall(pattern, text, re.UNICODE)
                
                for match in matches:
                    ilac1 = match[0].replace('®', '').strip()
                    etken1 = match[1].strip()
                    ilac2 = match[2].replace('®', '').strip().split('/')[0].strip()
                    etken2 = match[3].strip()
                    
                    # İlaç 1 ekle
                    if ilac1 not in ilac_dict:
                        ilac_dict[ilac1] = {'etken': set(), 'etkilesim': set()}
                    ilac_dict[ilac1]['etken'].add(etken1)
                    ilac_dict[ilac1]['etkilesim'].add(ilac2)
                    
                    # İlaç 2 ekle
                    if ilac2 not in ilac_dict:
                        ilac_dict[ilac2] = {'etken': set(), 'etkilesim': set()}
                    ilac_dict[ilac2]['etken'].add(etken2)
                    ilac_dict[ilac2]['etkilesim'].add(ilac1)
                    
        except Exception as e:
            print(f"Hata ({filename}): {e}")
    
    return ilac_dict

# Parse et
ilac_dict = parse_rxmedia_files()

# Sonuçları göster
print(f"Toplam {len(ilac_dict)} ilaç bulundu:\n")
for ilac, data in sorted(ilac_dict.items())[:20]:
    etkenler = ', '.join(sorted(data['etken']))
    etkilesimler = ', '.join(sorted(data['etkilesim'])[:5])
    print(f"{ilac}")
    print(f"  Etken: {etkenler}")
    print(f"  Etkileşim ({len(data['etkilesim'])}): {etkilesimler}...")
    print()
