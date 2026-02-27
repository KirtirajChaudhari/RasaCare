#!/usr/bin/env python3
"""One-shot: extract key content from Ref papers. Delete after use."""
import os, sys

try:
    import PyPDF2
except ImportError:
    print("ERROR: PyPDF2 not installed")
    sys.exit(1)

REF = r"D:\Engineering Masala\Sem 7\RasaCare\Ref"

PAPERS = [
    "base paper.pdf",
    "Report_Ayurveda_based_recipe_recommendation_system_240627_021246.pdf",
    "Ayurjnanam_Exploring Ayurveda using Knowledge Graphs.pdf",
    "AI nutrition recommendation using a deep generative model and ChatGPT.pdf",
    "Exploring Ayurvedic Knowledge on Food and Health for Providing Innovative Solutions to Contemporary Healthcare.pdf",
    "Ayurvedic Concept of Food and Nutrition.pdf",
    "concept-of-dietetics-and-its-importance-in-ayurveda-2167-1206.1000149.pdf",
    "Exploring_Ayurvedic_Nutritional_Medicine_Perspective.pdf",
    "ayurvedic_ideology_of_diet_in_etiology,_diagnosis,.7.pdf",
    "fpubh-04-00057.pdf",
    "1-s2.0-S2352340923005000-main.pdf",
    "MED 117_A dataset of medicinal plants mostly.pdf",
    "HERBS _ an updated database integrating clinical.pdf",
]

for paper in PAPERS:
    path = os.path.join(REF, paper)
    if not os.path.exists(path):
        print(f"--- MISSING: {paper} ---")
        continue
    try:
        reader = PyPDF2.PdfReader(path)
        npages = len(reader.pages)
        text = ""
        for i in range(min(4, npages)):
            t = reader.pages[i].extract_text()
            if t:
                text += t + "\n"
        # Also try last page for references/datasets
        if npages > 4:
            t = reader.pages[-1].extract_text()
            if t:
                text += "\n[LAST PAGE]\n" + t
        print(f"=== {paper} ({npages}p) ===")
        print(text[:2200])
        print("...\n")
    except Exception as e:
        print(f"--- ERROR: {paper}: {e} ---")

# Also check the docx
try:
    from docx import Document
    doc_path = os.path.join(REF, "AcriticalreviewonprinciplesofDietNutritioninAyurveda.docx")
    if os.path.exists(doc_path):
        doc = Document(doc_path)
        text = "\n".join(p.text for p in doc.paragraphs[:60])
        print(f"=== AcriticalreviewonprinciplesofDietNutritioninAyurveda.docx ===")
        print(text[:2200])
        print("...\n")
except Exception as e:
    print(f"--- DOCX ERROR: {e} ---")

# Check New folder papers
for subfolder in ["New folder", "New folder (2)"]:
    folder = os.path.join(REF, subfolder)
    if not os.path.isdir(folder):
        continue
    for fname in os.listdir(folder):
        if not fname.endswith(".pdf"):
            continue
        path = os.path.join(folder, fname)
        try:
            reader = PyPDF2.PdfReader(path)
            text = ""
            for i in range(min(2, len(reader.pages))):
                t = reader.pages[i].extract_text()
                if t:
                    text += t
            print(f"=== {subfolder}/{fname} ({len(reader.pages)}p) ===")
            print(text[:1000])
            print("...\n")
        except Exception as e:
            print(f"--- ERROR: {subfolder}/{fname}: {e} ---")
