from docx import Document
import os

# İlaçlar klasörünün yolu
ilaclar_path = os.path.join(os.path.dirname(__file__), '..', 'İlaçlar')

# Tüm docx dosyalarını oku
docx_files = [f for f in os.listdir(ilaclar_path) if f.endswith('.docx')]

for docx_file in docx_files:
    file_path = os.path.join(ilaclar_path, docx_file)
    print(f"\n{'='*80}")
    print(f"DOSYA: {docx_file}")
    print('='*80)
    
    try:
        doc = Document(file_path)
        
        # Tüm paragrafları yazdır
        for i, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if text:
                print(f"[Para {i}]: {text[:200]}")
        
        # Tabloları yazdır
        if doc.tables:
            print(f"\n--- {len(doc.tables)} TABLO BULUNDU ---")
            for table_idx, table in enumerate(doc.tables):
                print(f"\nTABLO {table_idx + 1}:")
                for row_idx, row in enumerate(table.rows):
                    cells = [cell.text.strip() for cell in row.cells]
                    print(f"  Satır {row_idx}: {cells[:5]}")  # İlk 5 hücre
                    if row_idx >= 10:  # İlk 10 satır
                        print(f"  ... ({len(table.rows)} satır daha)")
                        break
    except Exception as e:
        print(f"HATA: {e}")
