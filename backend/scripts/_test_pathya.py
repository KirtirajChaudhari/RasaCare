#!/usr/bin/env python
"""Test Pathya-Apathya engine"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.pathya_apathya import PathyaApathyaEngine

engine = PathyaApathyaEngine()
print(f'Rules loaded: {len(engine.rules)}')

# Test classification for Kapha patient
test_cases = [
    ('rice', ['Kapha']),
    ('ragi', ['Kapha']),
    ('milk', ['Kapha']),
    ('ginger', ['Kapha']),
    ('millet', ['Kapha']),
    ('honey', ['Kapha']),
    ('bitter gourd', ['Kapha']),
    ('wheat', ['Kapha']),
    # Vata tests
    ('rice', ['Vata']),
    ('millet', ['Vata']),
    ('ghee', ['Vata']),
    ('cabbage', ['Vata']),
]

print("\n--- Pathya-Apathya Classification Test ---")
for food, doshas in test_cases:
    cls, reason, affected = engine.classify_food(food, doshas)
    score = engine.score_adjustment(food, doshas)
    print(f'{food:15} for {doshas[0]:6}: {cls or "Neutral":8} ({score:+.2f}) | {reason or "-"}')
