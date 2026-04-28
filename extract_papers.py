import PyPDF2
import os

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
        # Extract first 8 pages and last 3 pages (usually has abstract, intro, results, conclusion, limitations)
        pages_to_read = list(range(min(8, total_pages)))
        # Add pages near the end for conclusion/limitations
        for p in range(max(0, total_pages - 4), total_pages):
            if p not in pages_to_read:
                pages_to_read.append(p)
        
        text = ""
        for p in sorted(pages_to_read):
            page_text = reader.pages[p].extract_text()
            if page_text:
                text += f"\n--- Page {p+1}/{total_pages} ---\n"
                text += page_text
        
        if text.strip():
            print(text[:12000])  # Print first 12k chars
            if len(text) > 12000:
                print(f"\n... [TRUNCATED, total {len(text)} chars extracted from {len(pages_to_read)} pages] ...")
        else:
            print("NO TEXT EXTRACTED (possibly scanned/image PDF)")
    except Exception as e:
        print(f"ERROR: {e}")
