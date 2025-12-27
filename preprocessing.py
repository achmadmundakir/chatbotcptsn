import pdfplumber
import os

PDF_DIR = "data/pdfs"
OUTPUT_FILE = "data/raw_text.txt"

def extract_all_pdfs():
    full_text = ""
    if not os.path.exists(PDF_DIR):
        print("Folder PDF tidak ditemukan!")
        return
    print("Mengekstrak data dari PDF...")
    pdf_files = [f for f in os.listdir(PDF_DIR) if f.endswith('.pdf')]
    for file_name in pdf_files:
        path = os.path.join(PDF_DIR, file_name)
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += f"\n--- SUMBER: {file_name} ---\n{text}\n"
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(full_text)
    print(f"✅ Selesai! Data PDF sudah tersimpan di {OUTPUT_FILE}")

if __name__ == "__main__":
    extract_all_pdfs()