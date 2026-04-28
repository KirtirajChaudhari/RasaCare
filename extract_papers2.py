import PyPDF2
import os
import sys

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

BASE = r"D:\Engineering Masala\Sem 7\RasaCare\Dev\Ref for review"

papers = [
    "Artificial Intelligence in Ayurveda.pdf",
    "AI nutrition recommendation using a deep generative model and ChatGPT.pdf",
    "Machine_Learning-Powered_Personalized_Food_Recommendation_System_for_Diabetic_Patients.pdf",
    "Report_Ayurveda_based_recipe_recommendation_system_240627_021246.pdf",
    "The Role of Artificial Intelligence in Nutrition Research.pdf",
    "Ayurjnanam_Exploring Ayurveda using Knowledge Graphs.pdf",
    "572447-food-recommender-deep-learning-approach-e8a5eb41.pdf",
    "Genome-wide Analysis Correlates Ayurveda Prakriti - govindaraj2015.pdf",
    "Whole Genome Expression & Biochemical Correlates of Prakriti Types - Prasher.pdf",
    "Gut & Oral Microbiome in Ayurveda Prakriti - shalini.pdf",
    "Ayurvedic Personalized Healthcare (Genomics & Epigenomics) – Lakshmi Priya & Devi S. Nair.pdf",
    "HERBS _ an updated database integrating clinical.pdf",
    "ijerph-20-04248.pdf",
    "Exploring Ayurvedic Knowledge on Food and Health for Providing Innovative Solutions to Contemporary Healthcare.pdf",
    "ayurvedic_ideology_of_diet_in_etiology,_diagnosis,.7.pdf",
    "editor,+18+-+R+-+Sneha+Srivastava.pdf",
    "nutrients-15-00046.pdf",
    "AYU-43-35.pdf",
]

for i, fname in enumerate(papers, 1):
    path = os.path.join(BASE, fname)
    print(f"\n{'='*80}")
    print(f"PAPER {i}: {fname}")
    print(f"{'='*80}")
    if not os.path.exists(path):
        print("FILE NOT FOUND")
        continue
    try:
        reader = PyPDF2.PdfReader(path)
        total_pages = len(reader.pages)
        # Extract first 8 pages and last 4 pages
        pages_to_read = list(range(min(8, total_pages)))
        for p in range(max(0, total_pages - 4), total_pages):
            if p not in pages_to_read:
                pages_to_read.append(p)
        
        text = ""
        for p in sorted(pages_to_read):
            try:
                page_text = reader.pages[p].extract_text()
                if page_text:
                    text += f"\n--- Page {p+1}/{total_pages} ---\n"
                    text += page_text
            except Exception as pe:
                text += f"\n--- Page {p+1}/{total_pages} --- ERROR: {pe}\n"
        
        if text.strip():
            # Replace problematic characters
            text = text.encode('utf-8', errors='replace').decode('utf-8')
            print(text[:15000])
            if len(text) > 15000:
                # Also print last portion for conclusion/limitations
                print(f"\n... [MIDDLE TRUNCATED] ...\n")
                print(text[-8000:])
        else:
            print("NO TEXT EXTRACTED (possibly scanned/image PDF)")
    except Exception as e:
        print(f"ERROR: {e}")
