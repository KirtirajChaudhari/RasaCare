"use client";

import { useEffect, useState } from "react";
import { Search, Leaf, ChefHat, Clock, Users, Flame } from "lucide-react";

import { api, Herb, Recipe } from "@/lib/api";



// Legacy static placeholder – now superseded by API data (seed_recipes.py)
const AYURVEDIC_RECIPES: any[] = [
    {
        id: "r1",
        name: "Tridosha Khichdi",
        type: "Meal",
        dosha: ["Vata", "Pitta", "Kapha"],
        herbs: ["Ginger", "Turmeric", "Asafoetida (Hing)", "Cumin"],
        ingredients: [
            "½ cup split yellow moong dal",
            "½ cup basmati rice",
            "1 tbsp ghee",
            "½ tsp turmeric",
            "1 tsp cumin seeds",
            "½ tsp fresh grated ginger",
            "Pinch of asafoetida (hing)",
            "Rock salt to taste",
            "4 cups water",
        ],
        method:
            "Wash rice and dal together. Heat ghee, add cumin and let it splutter. Add hing, ginger, turmeric. Add rice-dal mix, water and salt. Cover and cook on low flame for 25–30 min until soft.",
        benefits:
            "The classical Ayurvedic one-pot meal. Easy to digest, restores the digestive fire (Agni), and pacifies all three doshas. Ideal during illness, seasonal transition, or detox.",
        prepTime: "35 min",
        serves: "2",
    },
    {
        id: "r2",
        name: "Haldi Doodh (Golden Milk)",
        type: "Beverage",
        dosha: ["Vata", "Kapha"],
        herbs: ["Turmeric", "Ashwagandha", "Ginger", "Cardamom"],
        ingredients: [
            "1 cup full-fat milk (or almond milk)",
            "½ tsp turmeric powder",
            "¼ tsp ashwagandha powder",
            "Pinch of black pepper",
            "⅛ tsp dry ginger powder",
            "2 cardamom pods (crushed)",
            "1 tsp honey (add after cooling)",
        ],
        method:
            "Warm milk on low heat. Add turmeric, ashwagandha, black pepper, ginger and cardamom. Simmer 5 minutes. Cool slightly, stir in honey.",
        benefits:
            "Anti-inflammatory, immunomodulatory, and nervine tonic. Piperine in black pepper enhances curcumin absorption. Ideal before sleep to calm Vata and reduce Kapha.",
        prepTime: "10 min",
        serves: "1",
    },
    {
        id: "r3",
        name: "Triphala Detox Decoction",
        type: "Decoction",
        dosha: ["Vata", "Pitta", "Kapha"],
        herbs: ["Amla", "Haritaki", "Bibhitaki"],
        ingredients: [
            "½ tsp Triphala churna (Amla + Haritaki + Bibhitaki)",
            "1 cup warm water",
            "½ tsp raw honey (optional)",
        ],
        method:
            "Dissolve Triphala churna in warm (not boiling) water. Stir well. Drink at night before bed or first thing in the morning on an empty stomach. Add honey only once lukewarm.",
        benefits:
            "Rejuvenating Rasayana. Improves digestion, detoxifies the colon, regulates bowel movement, supports vision, and is a powerful antioxidant. All three doshas pacified.",
        prepTime: "5 min",
        serves: "1",
    },
    {
        id: "r4",
        name: "Ashwagandha Ksheerapaka (Milk Decoction)",
        type: "Beverage",
        dosha: ["Vata"],
        herbs: ["Ashwagandha", "Cardamom", "Shatavari"],
        ingredients: [
            "1 tsp ashwagandha root powder",
            "½ tsp shatavari powder (optional)",
            "1½ cups milk",
            "½ cup water",
            "2 cardamom pods",
            "1 tsp ghee",
            "Honey to taste",
        ],
        method:
            "Combine milk, water, ashwagandha, shatavari and cardamom in a saucepan. Simmer until reduced to 1 cup. Add ghee. Cool to lukewarm, stir in honey.",
        benefits:
            "Powerful adaptogenic tonic. Builds Ojas (vital essence), reduces stress and cortisol, supports reproductive and nervous systems, strengthens muscles. Best for Vata-type fatigue and anxiety.",
        prepTime: "20 min",
        serves: "1",
    },
    {
        id: "r5",
        name: "Ginger Tulsi Kapha Kadha",
        type: "Decoction",
        dosha: ["Kapha"],
        herbs: ["Tulsi", "Ginger", "Black Pepper", "Cinnamon"],
        ingredients: [
            "8–10 fresh Tulsi (Holy Basil) leaves",
            "1-inch piece fresh ginger (sliced)",
            "4–5 black peppercorns",
            "1 small cinnamon stick",
            "2 cups water",
            "1 tsp raw honey",
        ],
        method:
            "Bring water to boil, add ginger, pepper, and cinnamon. Simmer 10 min. Turn off flame, add tulsi leaves. Cover and steep 5 min. Strain and add honey.",
        benefits:
            "Classic respiratory and immunity decoction. Breaks up Kapha accumulation, clears sinuses, relieves cough and cold, boosts Agni, and fights infection. Ideal in winter and monsoon.",
        prepTime: "20 min",
        serves: "2",
    },
    {
        id: "r6",
        name: "Pitta-Cooling Coriander Mint Lassi",
        type: "Beverage",
        dosha: ["Pitta"],
        herbs: ["Coriander", "Mint (Pudina)", "Cardamom", "Fennel"],
        ingredients: [
            "1 cup plain yoghurt (room temperature)",
            "1 cup water",
            "10 fresh mint leaves",
            "1 tbsp fresh coriander leaves",
            "¼ tsp fennel seed powder",
            "2 cardamom pods",
            "Pinch of rock salt",
        ],
        method:
            "Blend all ingredients until smooth. Serve at room temperature — avoid ice cold, which dampens Agni.",
        benefits:
            "Deeply cooling and calming for Pitta. Reduces acidity, heartburn, and liver heat. Mint and coriander are classic Pitta-pacifiers. Excellent after meals in summer.",
        prepTime: "5 min",
        serves: "2",
    },
    {
        id: "r7",
        name: "Amla Amalaki Rasayana Juice",
        type: "Beverage",
        dosha: ["Vata", "Pitta", "Kapha"],
        herbs: ["Amla"],
        ingredients: [
            "3–4 fresh Amla (Indian Gooseberry) or 1 tsp Amla powder",
            "1 cup warm water",
            "½ tsp honey",
            "Pinch of rock salt",
        ],
        method:
            "If using fresh Amla, juice the fruit. Mix with warm water, honey, and rock salt. Drink first thing in the morning on an empty stomach.",
        benefits:
            "Highest natural Vitamin C source. Potent Rasayana that rejuvenates all tissues, improves eyesight, promotes hair and skin health, and balances all three doshas. Anti-ageing.",
        prepTime: "5 min",
        serves: "1",
    },
    {
        id: "r8",
        name: "Trikatu Spice Blend",
        type: "Churna / Blend",
        dosha: ["Vata", "Kapha"],
        herbs: ["Ginger (Shunthi)", "Black Pepper (Maricha)", "Long Pepper (Pippali)"],
        ingredients: [
            "1 part dry ginger powder (Shunthi)",
            "1 part black pepper powder (Maricha)",
            "1 part long pepper powder (Pippali)",
        ],
        method:
            "Mix equal parts of all three powders and store in an airtight glass jar. Take ¼–½ tsp with warm water or honey before meals.",
        benefits:
            "The three-pepper formula that kindles Agni (digestive fire), metabolises Ama (toxins), relieves congestion, and enhances bioavailability of other herbs. Foundation of Ayurvedic pharmacology.",
        prepTime: "5 min",
        serves: "Many (stored blend)",
    },
    {
        id: "r9",
        name: "Giloy Immunity Kadha",
        type: "Decoction",
        dosha: ["Vata", "Pitta", "Kapha"],
        herbs: ["Giloy (Guduchi)", "Tulsi", "Ginger", "Black Pepper"],
        ingredients: [
            "6-inch fresh Giloy stem (or 1 tsp Giloy powder)",
            "5 Tulsi leaves",
            "½ inch ginger",
            "3 black peppercorns",
            "2 cups water",
            "Honey to taste",
        ],
        method:
            "Crush Giloy stem and add to water with other ingredients. Boil until reduced to 1 cup. Strain and drink warm with honey.",
        benefits:
            "Renowned immunomodulator, antipyretic, and detoxifier. Reduces chronic fever, boosts immunity, purifies blood, and addresses autoimmune conditions. Tridoshic — balanced for all.",
        prepTime: "25 min",
        serves: "1",
    },
    {
        id: "r10",
        name: "Brahmi Ghee (Medicated Clarified Butter)",
        type: "Rasayana",
        dosha: ["Vata", "Pitta"],
        herbs: ["Brahmi (Bacopa monnieri)", "Shankhpushpi"],
        ingredients: [
            "250 g pure cow ghee",
            "2 tbsp Brahmi powder",
            "1 tbsp Shankhpushpi powder",
            "½ cup water",
        ],
        method:
            "Combine herb powders with water to make a paste. Add to ghee in a heavy pan. Cook on very low flame, stirring occasionally, until water evaporates and paste turns golden/crisp. Strain into glass jar. Use ½–1 tsp daily.",
        benefits:
            "Classical Medhya Rasayana (neurological tonic). Enhances memory, concentration and intelligence, reduces anxiety, promotes deep sleep. Beneficial in Alzheimer prevention and stress disorders.",
        prepTime: "45 min",
        serves: "Many (stored preparation)",
    },
    {
        id: "r11",
        name: "Shatavari Milk Tonic",
        type: "Beverage",
        dosha: ["Vata", "Pitta"],
        herbs: ["Shatavari"],
        ingredients: [
            "1 tsp Shatavari powder",
            "1 cup warm milk",
            "½ tsp ghee",
            "2 crushed cardamom pods",
            "Honey or jaggery to taste",
        ],
        method:
            "Warm milk with cardamom. Whisk in Shatavari powder and ghee. Cool to lukewarm, sweeten with honey.",
        benefits:
            "Prime female reproductive tonic. Balances hormones, supports lactation, treats menstrual disorders, and is a rejuvenating adaptogen for both men and women. Builds Ojas and nourishes Pitta.",
        prepTime: "8 min",
        serves: "1",
    },
    {
        id: "r12",
        name: "Vata-Pacifying Sesame Ginger Rice",
        type: "Meal",
        dosha: ["Vata"],
        herbs: ["Ginger", "Sesame (Tila)", "Asafoetida (Hing)", "Cumin"],
        ingredients: [
            "1 cup cooked basmati rice (warm)",
            "2 tsp roasted sesame seeds",
            "1 tbsp sesame oil or ghee",
            "½ tsp freshly grated ginger",
            "¼ tsp cumin seeds",
            "Pinch of asafoetida",
            "Rock salt to taste",
            "1 tbsp fresh coriander leaves",
        ],
        method:
            "Heat oil, add cumin and hing. Add ginger and sauté 30 seconds. Mix with warm rice. Garnish with roasted sesame and coriander.",
        benefits:
            "Warm, unctuous, grounding — all qualities that pacify excess Vata. Sesame is deeply nourishing to the nervous system, joints, and reproductive tissues.",
        prepTime: "15 min",
        serves: "2",
    },
    {
        id: "r13",
        name: "Kapha Detox Warm Spiced Water",
        type: "Beverage",
        dosha: ["Kapha"],
        herbs: ["Ginger (Shunthi)", "Cinnamon", "Turmeric", "Long Pepper (Pippali)"],
        ingredients: [
            "1 litre water",
            "½ tsp dry ginger powder",
            "¼ tsp cinnamon powder",
            "¼ tsp turmeric",
            "Pinch of long pepper (Pippali) powder",
        ],
        method:
            "Bring water to boil, add all spices. Simmer 5 min. Pour into a thermos and sip warm throughout the day.",
        benefits:
            "The Ayurvedic alternative to plain water for Kapha types. Stimulates Agni, melts Ama, promotes lymphatic circulation, reduces water retention, and supports weight management.",
        prepTime: "10 min",
        serves: "4 cups",
    },
    {
        id: "r14",
        name: "Nagarmotha Digestive Powder",
        type: "Churna / Blend",
        dosha: ["Kapha", "Pitta"],
        herbs: ["Nagarmotha (Cyprus rotundus)", "Ginger", "Black Pepper", "Cumin"],
        ingredients: [
            "2 parts Nagarmotha powder",
            "1 part dry ginger powder",
            "1 part black pepper powder",
            "2 parts roasted cumin powder",
            "Rock salt to taste",
        ],
        method:
            "Mix all powders in correct ratios. Store in an airtight container. Take ½ tsp with warm water after meals.",
        benefits:
            "Deepana (appetizer) and Pachana (digestive) action. Relieves indigestion, bloating, gas, and nausea. Nagarmotha's Ushna Virya helps burn Ama and restore gut motility.",
        prepTime: "10 min",
        serves: "Many (stored blend)",
    },
    {
        id: "r15",
        name: "Arjuna Heart Tonic Tea",
        type: "Decoction",
        dosha: ["Pitta", "Kapha"],
        herbs: ["Arjuna (Terminalia arjuna)", "Cinnamon", "Cardamom"],
        ingredients: [
            "1 tsp Arjuna bark powder (or 2-inch bark piece)",
            "1 small cinnamon stick",
            "2 cardamom pods",
            "2 cups milk (or water)",
            "Honey to taste",
        ],
        method:
            "Simmer Arjuna bark, cinnamon, and cardamom in milk/water for 15 minutes until reduced. Strain, cool to lukewarm, add honey.",
        benefits:
            "Classical Hridaya (cardiac) tonic. Strengthens myocardial function, reduces LDL cholesterol, manages hypertension, and soothes Pitta in the heart. Prescribed for heart disease prevention.",
        prepTime: "20 min",
        serves: "2",
    },
    {
        id: "r16",
        name: "Neem Aloe Purification Drink",
        type: "Beverage",
        dosha: ["Pitta", "Kapha"],
        herbs: ["Neem (Nimba)", "Aloe Vera (Kumari)", "Turmeric"],
        ingredients: [
            "2 tbsp fresh aloe vera gel (inner leaf)",
            "5 fresh neem leaves (or ¼ tsp powder)",
            "Pinch of turmeric",
            "1 cup warm water",
            "½ tsp honey",
        ],
        method:
            "Blend aloe gel with warm water. Add neem powder and turmeric. Stir and drink first thing in the morning on an empty stomach.",
        benefits:
            "Raktashodhaka (blood purifier). Clears acne, eczema, and other skin disorders. Detoxifies the liver and lymphatic system. Neem's Tikta Rasa combats microbial skin pathogens.",
        prepTime: "5 min",
        serves: "1",
    },
    {
        id: "r17",
        name: "Jatamansi Nervine Tea",
        type: "Decoction",
        dosha: ["Vata", "Pitta"],
        herbs: ["Jatamansi (Nardostachys jatamansi)", "Brahmi", "Shankhpushpi"],
        ingredients: [
            "½ tsp Jatamansi powder",
            "¼ tsp Brahmi powder",
            "¼ tsp Shankhpushpi powder",
            "1½ cups water",
            "Honey to taste",
        ],
        method:
            "Simmer herbs in water for 10 minutes. Strain, cool, add honey.",
        benefits:
            "Nervine sedative and Medhya Rasayana. Reduces anxiety, insomnia, restlessness, and PTSD symptoms. Jatamansi's Ushna Virya calms Vata aggravation in the nervous system.",
        prepTime: "15 min",
        serves: "1",
    },
    {
        id: "r18",
        name: "Bhringraj Hair & Liver Tonic",
        type: "Rasayana",
        dosha: ["Vata", "Pitta"],
        herbs: ["Bhringraj (Eclipta alba)", "Amla", "Sesame Oil"],
        ingredients: [
            "2 tbsp Bhringraj powder",
            "1 tbsp Amla powder",
            "100 ml sesame oil",
        ],
        method:
            "For internal use: mix ½ tsp Bhringraj + ¼ tsp Amla powder in warm water/milk, take daily. For oil: heat sesame oil with herb powders on very low flame 30 min, cool and strain.",
        benefits:
            "Revered Keshya (hair tonic) and liver rejuvenator. Prevents premature greying and hair fall, supports liver detoxification and biliary function. Excellent for Pitta-type hair loss.",
        prepTime: "35 min (oil) / 5 min (decoction)",
        serves: "Many (stored preparation)",
    },
    {
        id: "r19",
        name: "Kanchanar Thyroid & Lymph Syrup",
        type: "Decoction",
        dosha: ["Kapha"],
        herbs: ["Kanchanar (Bauhinia variegata)", "Triphala", "Ginger", "Black Pepper"],
        ingredients: [
            "1 tsp Kanchanar Guggulu powder (or Kanchanar bark powder)",
            "½ tsp Triphala churna",
            "¼ tsp dry ginger",
            "Pinch of black pepper",
            "1½ cups water",
        ],
        method:
            "Boil all ingredients until reduced by half. Strain and drink warm twice daily.",
        benefits:
            "Key herb for lymphatic disorders, goitre, hypothyroid, lipomas, and cysts. Kanchanar scrapes away excess Kapha from channels, supports thyroid metabolism, reduces inflammation.",
        prepTime: "20 min",
        serves: "2",
    },
    {
        id: "r20",
        name: "Chyawanprash Herbal Jam",
        type: "Rasayana",
        dosha: ["Vata", "Pitta", "Kapha"],
        herbs: ["Amla", "Ashwagandha", "Shatavari", "Giloy", "Tulsi", "Cinnamon", "Cardamom", "Long Pepper"],
        ingredients: [
            "500 g fresh Amla pulp",
            "1 tbsp each: Ashwagandha, Shatavari, Giloy, Brahmi, Shankhpushpi powder",
            "250 g jaggery or raw sugar",
            "4 tbsp ghee",
            "2 tbsp sesame oil",
            "Spices: cinnamon, cardamom, cloves, bay leaf, long pepper",
        ],
        method:
            "Cook Amla until soft, remove seeds and mash. Cook jaggery to syrup, add Amla paste and all herb powders. Stir well. Add ghee and oil. Cook until thick jam consistency. Store in glass jar. Take 1–2 tsp daily with warm milk.",
        benefits:
            "The grandmaster of all Ayurvedic Rasayanas. Rejuvenates all seven Dhatus, boosts immunity, improves respiratory health, enhances cognitive function, and promotes longevity. Tridoshic.",
        prepTime: "2–3 hours",
        serves: "Many (large batch stored)",
    },
];

// ─── Dosha badge colour helper ────────────────────────────────────────────────
const doshaColor: Record<string, string> = {
    Vata:  "bg-indigo-100 text-indigo-700",
    Pitta: "bg-orange-100 text-orange-700",
    Kapha: "bg-teal-100 text-teal-700",
};

const typeColor: Record<string, string> = {
    "Rasayana":            "bg-amber-100 text-amber-800",
    "Decoction":          "bg-green-100 text-green-800",
    "Meal":               "bg-emerald-100 text-emerald-800",
    "Beverage":           "bg-sky-100 text-sky-800",
    "Chutney / Condiment": "bg-pink-100 text-pink-800",
    "Churna / Blend":     "bg-purple-100 text-purple-800",
};

// ─── Component ────────────────────────────────────────────────────────────────
// Disease-specific formulations (AyurGenixAI) and anything tagged with a disease are for clinician review, not patient self-use (AUDIT.md H2).
const isClinicianReference = (r: { source?: string | null; disease_context?: string[] }) =>
    r.source === "AyurGenixAI" || (r.disease_context ?? []).length > 0;

export function HerbsExplorer() {
    const [activeTab, setActiveTab] = useState<"herbs" | "recipes">("herbs");

    // ── Herbs state ──────────────────────────────────────────────────────────
    const [search, setSearch] = useState("");
    const [herbs, setHerbs] = useState<Herb[]>([]);
    const [selectedHerbId, setSelectedHerbId] = useState<string | null>(null);
    const [selectedHerb, setSelectedHerb] = useState<Herb | null>(null);
    const [loading, setLoading] = useState(true);
    const [detailLoading, setDetailLoading] = useState(false);
    const [herbError, setHerbError] = useState<string | null>(null);

    // ── Recipes state ────────────────────────────────────────────────────────
    const [recipeSearch, setRecipeSearch] = useState("");
    const [doshaFilter, setDoshaFilter] = useState<string>("All");
    const [typeFilter, setTypeFilter] = useState<string>("All");
    const [selectedRecipe, setSelectedRecipe] = useState<Recipe | null>(null);
    const [recipes, setRecipes] = useState<Recipe[]>([]);
    const [recipesLoading, setRecipesLoading] = useState(false);
    const [recipesError, setRecipesError] = useState<string | null>(null);

    // ── Herb fetch ───────────────────────────────────────────────────────────
    useEffect(() => {
        if (activeTab !== "herbs") return;
        let active = true;
        const timer = setTimeout(async () => {
            setLoading(true);
            setHerbError(null);
            try {
                const data = search.trim()
                    ? await api.searchHerbs(search.trim())
                    : await api.getHerbs();
                if (active) setHerbs(data);
            } catch (err) {
                if (active) setHerbError(err instanceof Error ? err.message : "Failed to load herbs");
            } finally {
                if (active) setLoading(false);
            }
        }, 300);
        return () => { active = false; clearTimeout(timer); };
    }, [search, activeTab]);

    // ── Recipe fetch ─────────────────────────────────────────────────────────
    useEffect(() => {
        if (activeTab !== "recipes") return;
        if (recipes.length > 0 && !recipeSearch.trim() && doshaFilter === "All" && typeFilter === "All") return;
        let active = true;
        setRecipesLoading(true);
        setRecipesError(null);
        const timer = setTimeout(() => {
            const fetcher = recipeSearch.trim()
                ? api.searchRecipes(recipeSearch.trim())
                : api.getRecipes({ limit: 1000 });
            fetcher
                .then((data) => { if (active) setRecipes(data); })
                .catch((err) => { if (active) setRecipesError(err instanceof Error ? err.message : "Failed to load recipes"); })
                .finally(() => { if (active) setRecipesLoading(false); });
        }, 300);
        return () => { active = false; clearTimeout(timer); };
    }, [recipeSearch, activeTab]);

    const openDetailsPopup = async (id: string) => {
        setSelectedHerbId(id);
        setSelectedHerb(null);
        setDetailLoading(true);
        setHerbError(null);
        try {
            const herb = await api.getHerb(id);
            setSelectedHerb(herb);
        } catch (err) {
            setHerbError(err instanceof Error ? err.message : "Failed to load herb details");
            setSelectedHerbId(null);
        } finally {
            setDetailLoading(false);
        }
    };

    const closeDetailsPopup = () => { setSelectedHerbId(null); setSelectedHerb(null); };
    const joinValues = (values: string[]) => (values.length ? values.join(", ") : "-");

    // ── Recipe filtering (client-side after API load) ─────────────────────────
    const filteredRecipes = recipes.filter((r) => {
        const qLow = recipeSearch.toLowerCase();
        const matchSearch = !recipeSearch.trim()
            || r.name.toLowerCase().includes(qLow)
            || r.herbs_used.some((h) => h.toLowerCase().includes(qLow))
            || (r.disease_context ?? []).some((c) => c.toLowerCase().includes(qLow));
        const matchDosha = doshaFilter === "All" || r.dosha_indicated.includes(doshaFilter);
        const matchType  = typeFilter === "All" || r.recipe_type === typeFilter;
        return matchSearch && matchDosha && matchType;
    });

    const allTypes = Array.from(new Set(recipes.map((r) => r.recipe_type || "").filter(Boolean))).sort();

    return (
        <div className="space-y-6">
            {/* Header */}
            <div>
                <h1 className="text-2xl font-bold text-gray-900">Herbs &amp; Recipes</h1>
                <p className="text-sm text-gray-500 mt-1">
                    Classical Ayurvedic botanicals and dosha-specific therapeutic preparations
                </p>
            </div>

            {/* Tab bar */}
            <div className="flex gap-1 border-b border-gray-200">
                <button
                    type="button"
                    onClick={() => setActiveTab("herbs")}
                    className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium rounded-t-lg transition border-b-2 -mb-px ${
                        activeTab === "herbs"
                            ? "border-green-600 text-green-700 bg-green-50"
                            : "border-transparent text-gray-500 hover:text-gray-700"
                    }`}
                >
                    <Leaf size={16} />
                    Herbs &amp; Formulations
                    {herbs.length > 0 && (
                        <span className="ml-1 rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-700">
                            {herbs.length}
                        </span>
                    )}
                </button>
                <button
                    type="button"
                    onClick={() => setActiveTab("recipes")}
                    className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium rounded-t-lg transition border-b-2 -mb-px ${
                        activeTab === "recipes"
                            ? "border-amber-600 text-amber-700 bg-amber-50"
                            : "border-transparent text-gray-500 hover:text-gray-700"
                    }`}
                >
                    <ChefHat size={16} />
                    Ayurvedic Recipes
                    <span className="ml-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-700">
                        {recipes.length || ""}
                    </span>
                </button>
            </div>

            {/* ── HERBS TAB ─────────────────────────────────────────────────────── */}
            {activeTab === "herbs" && (
                <>
                    <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-200 flex flex-col md:flex-row gap-4 justify-between">
                        <div className="relative flex-1 max-w-md">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
                            <input
                                type="text"
                                placeholder="Search herbs by name…"
                                className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 text-sm"
                                value={search}
                                onChange={(e) => setSearch(e.target.value)}
                            />
                        </div>
                    </div>

                    <p className="text-xs text-gray-500">
                        Single herbs, classical formulations (e.g. arishtas) and bhasmas are listed together: the
                        source data has no category field, so entries are not separated by type.
                    </p>

                    {herbError && <div className="text-sm text-red-600">{herbError}</div>}

                    {loading ? (
                        <div className="text-sm text-gray-500">Loading herbs…</div>
                    ) : herbs.length === 0 ? (
                        <div className="text-sm text-gray-500">No herbs found.</div>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                            {herbs.map((herb) => (
                                <button
                                    key={herb.id}
                                    type="button"
                                    onClick={() => openDetailsPopup(herb.id)}
                                    className="text-left bg-white p-5 rounded-xl shadow-sm border border-gray-200 hover:shadow-md hover:border-green-300 transition group"
                                >
                                    <div className="flex items-start justify-between gap-2 mb-2">
                                        <h3 className="text-base font-bold text-green-800 group-hover:text-green-700">{herb.name}</h3>
                                        {herb.tridosha && (
                                            <span className="shrink-0 rounded-full bg-green-100 px-2 py-0.5 text-[10px] font-semibold text-green-700">
                                                Tridosha
                                            </span>
                                        )}
                                    </div>
                                    <p className="text-xs text-gray-600 mb-3 line-clamp-2">{herb.preview || "-"}</p>
                                    <div className="flex flex-wrap gap-1 mb-3">
                                        {herb.pacify.map((d) => (
                                            <span key={d} className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${doshaColor[d] ?? "bg-gray-100 text-gray-600"}`}>
                                                ▼ {d}
                                            </span>
                                        ))}
                                        {herb.aggravate.map((d) => (
                                            <span key={d} className="rounded-full bg-red-50 px-2 py-0.5 text-[10px] font-medium text-red-600">
                                                ▲ {d}
                                            </span>
                                        ))}
                                    </div>
                                    <div className="grid grid-cols-2 gap-1 text-xs text-gray-500">
                                        <span>Rasa: <span className="text-gray-800 font-medium">{joinValues(herb.rasa)}</span></span>
                                        <span>Virya: <span className="text-gray-800 font-medium">{herb.virya || "-"}</span></span>
                                    </div>
                                </button>
                            ))}
                        </div>
                    )}

                    {/* Herb detail modal */}
                    {selectedHerbId && (
                        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
                            <div className="w-full max-w-2xl max-h-[85vh] overflow-y-auto bg-white rounded-2xl shadow-2xl border border-gray-200 p-6 space-y-4">
                                <div className="flex items-center justify-between gap-4">
                                    <h2 className="text-xl font-bold text-green-800">
                                        {selectedHerb?.name ?? "Herb Details"}
                                    </h2>
                                    <button
                                        type="button"
                                        onClick={closeDetailsPopup}
                                        className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600 hover:bg-gray-200"
                                    >
                                        Close ×
                                    </button>
                                </div>

                                {detailLoading ? (
                                    <div className="text-sm text-gray-500">Loading details…</div>
                                ) : selectedHerb ? (
                                    <>
                                        <p className="text-sm text-gray-700 leading-relaxed">{selectedHerb.preview || "-"}</p>

                                        {selectedHerb.link && (
                                            <a href={selectedHerb.link} target="_blank" rel="noreferrer"
                                               className="text-xs text-green-700 hover:underline break-all">
                                                {selectedHerb.link}
                                            </a>
                                        )}

                                        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                                            {[
                                                ["Rasa (Taste)",    joinValues(selectedHerb.rasa)],
                                                ["Guna (Quality)", joinValues(selectedHerb.guna)],
                                                ["Virya (Potency)", selectedHerb.virya ?? "-"],
                                                ["Vipaka (Post-digest)", selectedHerb.vipaka ?? "-"],
                                                ["Tridosha", selectedHerb.tridosha ? "Yes" : "No"],
                                                ["Prabhav (Action)", joinValues(selectedHerb.prabhav)],
                                            ].map(([label, val]) => (
                                                <div key={label} className="rounded-lg bg-gray-50 p-3 border border-gray-100">
                                                    <p className="text-[10px] text-gray-400 uppercase tracking-wide mb-1">{label}</p>
                                                    <p className="font-medium text-gray-800 text-xs">{val}</p>
                                                </div>
                                            ))}
                                        </div>

                                        <div className="flex flex-wrap gap-2 pt-1">
                                            {selectedHerb.pacify.map((d) => (
                                                <span key={d} className={`rounded-full px-3 py-1 text-xs font-medium ${doshaColor[d] ?? "bg-gray-100 text-gray-600"}`}>
                                                    ▼ Pacifies {d}
                                                </span>
                                            ))}
                                            {selectedHerb.aggravate.map((d) => (
                                                <span key={d} className="rounded-full bg-red-50 px-3 py-1 text-xs font-medium text-red-600">
                                                    ▲ Aggravates {d}
                                                </span>
                                            ))}
                                        </div>
                                    </>
                                ) : (
                                    <div className="text-sm text-gray-500">No details available.</div>
                                )}
                            </div>
                        </div>
                    )}
                </>
            )}

            {/* ── RECIPES TAB ───────────────────────────────────────────────────── */}
            {activeTab === "recipes" && (
                <>
                    {/* Filters */}
                    <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-200 flex flex-wrap gap-3 items-center">
                        <div className="relative flex-1 min-w-[200px] max-w-sm">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={18} />
                            <input
                                type="text"
                                placeholder="Search by name or herb…"
                                className="w-full pl-9 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-amber-400 text-sm"
                                value={recipeSearch}
                                onChange={(e) => setRecipeSearch(e.target.value)}
                            />
                        </div>

                        <div className="flex items-center gap-2 flex-wrap">
                            <span className="text-xs text-gray-500 font-medium">Dosha:</span>
                            {["All", "Vata", "Pitta", "Kapha"].map((d) => (
                                <button
                                    key={d}
                                    type="button"
                                    onClick={() => setDoshaFilter(d)}
                                    className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                                        doshaFilter === d
                                            ? "bg-amber-500 text-white shadow"
                                            : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                                    }`}
                                >
                                    {d}
                                </button>
                            ))}
                        </div>

                        <div className="flex items-center gap-2 flex-wrap">
                            <span className="text-xs text-gray-500 font-medium">Type:</span>
                            <button
                                type="button"
                                onClick={() => setTypeFilter("All")}
                                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                                    typeFilter === "All" ? "bg-amber-500 text-white shadow" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                                }`}
                            >
                                All
                            </button>
                            {allTypes.map((t) => (
                                <button
                                    key={t}
                                    type="button"
                                    onClick={() => setTypeFilter(t)}
                                    className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                                        typeFilter === t ? "bg-amber-500 text-white shadow" : "bg-gray-100 text-gray-600 hover:bg-gray-200"
                                    }`}
                                >
                                    {t}
                                </button>
                            ))}
                        </div>
                    </div>

                    <p className="text-xs text-gray-400">{filteredRecipes.length} preparation{filteredRecipes.length !== 1 ? "s" : ""} found</p>

                    {recipesError && <div className="text-sm text-red-600">{recipesError}</div>}

                    {recipesLoading ? (
                        <div className="text-sm text-gray-500">Loading recipes…</div>
                    ) : filteredRecipes.length === 0 ? (
                        <div className="text-sm text-gray-500">No recipes match your filters.</div>
                    ) : (
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                            {filteredRecipes.map((recipe) => (
                                <button
                                    key={recipe.id}
                                    type="button"
                                    onClick={() => setSelectedRecipe(recipe)}
                                    className="text-left bg-white p-5 rounded-xl shadow-sm border border-gray-200 hover:shadow-md hover:border-amber-300 transition group"
                                >
                                    <div className="flex items-start justify-between gap-2 mb-2">
                                        <h3 className="text-base font-bold text-gray-800 group-hover:text-amber-700 leading-snug">{recipe.name}</h3>
                                        <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${typeColor[recipe.recipe_type ?? ""] ?? "bg-gray-100 text-gray-700"}`}>
                                            {recipe.recipe_type ?? "Other"}
                                        </span>
                                    </div>
                                    {isClinicianReference(recipe) && <div className="mb-2"><span className="inline-block rounded bg-red-50 border border-red-200 px-1.5 py-0.5 text-[10px] font-semibold text-red-700">For clinician reference only</span></div>}
                                    <p className="text-xs text-gray-500 mb-3 line-clamp-2">{recipe.benefits}</p>
                                    <div className="flex flex-wrap gap-1 mb-3">
                                        {recipe.dosha_indicated.map((d) => (
                                            <span key={d} className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${doshaColor[d] ?? "bg-gray-100 text-gray-600"}`}>
                                                {d}
                                            </span>
                                        ))}
                                    </div>
                                    <div className="flex items-center gap-3 text-xs text-gray-400">
                                        <span className="flex items-center gap-1"><Clock size={11} /> {recipe.prep_time ?? "-"}</span>
                                        <span className="flex items-center gap-1"><Users size={11} /> {recipe.serves ?? "-"}</span>
                                        <span className="flex items-center gap-1"><Flame size={11} /> {recipe.herbs_used.length} herbs</span>
                                    </div>
                                </button>
                            ))}
                        </div>
                    )}

                    {/* Recipe detail modal */}
                    {selectedRecipe && (
                        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
                            <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto bg-white rounded-2xl shadow-2xl border border-gray-200 p-6 space-y-4">
                                <div className="flex items-start justify-between gap-4">
                                    <div>
                                        <h2 className="text-xl font-bold text-gray-900">{selectedRecipe.name}</h2>
                                        {isClinicianReference(selectedRecipe) && <div className="mt-1"><span className="inline-block rounded bg-red-50 border border-red-200 px-1.5 py-0.5 text-[10px] font-semibold text-red-700">For clinician reference only</span></div>}
                                        <div className="flex flex-wrap gap-1.5 mt-2">
                                            <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${typeColor[selectedRecipe.recipe_type ?? ""] ?? "bg-gray-100 text-gray-700"}`}>
                                                {selectedRecipe.recipe_type ?? "Other"}
                                            </span>
                                            {selectedRecipe.dosha_indicated.map((d) => (
                                                <span key={d} className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${doshaColor[d] ?? "bg-gray-100 text-gray-600"}`}>
                                                    {d}
                                                </span>
                                            ))}
                                        </div>
                                    </div>
                                    <button
                                        type="button"
                                        onClick={() => setSelectedRecipe(null)}
                                        className="shrink-0 rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600 hover:bg-gray-200"
                                    >
                                        Close ×
                                    </button>
                                </div>

                                <div className="flex items-center gap-4 text-xs text-gray-500 border-y border-gray-100 py-3 flex-wrap">
                                    <span className="flex items-center gap-1"><Clock size={13} /> {selectedRecipe.prep_time ?? "-"}</span>
                                    <span className="flex items-center gap-1"><Users size={13} /> Serves {selectedRecipe.serves ?? "-"}</span>
                                    {selectedRecipe.calories && (
                                        <span className="flex items-center gap-1"><Flame size={13} /> {selectedRecipe.calories} kcal</span>
                                    )}
                                    {selectedRecipe.source && (
                                        <span className="ml-auto rounded-full bg-gray-100 px-2 py-0.5 text-[10px] text-gray-500 font-medium">
                                            {selectedRecipe.source}
                                        </span>
                                    )}
                                </div>

                                {/* Ayurvedic Properties */}
                                {(selectedRecipe.rasa || selectedRecipe.virya || selectedRecipe.vipaka) && (
                                    <div className="grid grid-cols-3 gap-2 text-xs">
                                        {[
                                            ["Rasa (Taste)", selectedRecipe.rasa],
                                            ["Virya (Potency)", selectedRecipe.virya],
                                            ["Vipaka (Post-digest)", selectedRecipe.vipaka],
                                        ].filter(([, v]) => v).map(([label, val]) => (
                                            <div key={label!} className="rounded-lg bg-amber-50 p-2 border border-amber-100">
                                                <p className="text-[10px] text-amber-600 uppercase tracking-wide mb-0.5">{label}</p>
                                                <p className="font-medium text-amber-900 text-xs">{val}</p>
                                            </div>
                                        ))}
                                    </div>
                                )}

                                {/* Disease context (formulations) */}
                                {selectedRecipe.disease_context?.length > 0 && (
                                    <div>
                                        <p className="text-xs font-semibold uppercase tracking-wide text-gray-400 mb-2">Indicated For</p>
                                        <div className="flex flex-wrap gap-1.5">
                                            {selectedRecipe.disease_context.map((d) => (
                                                <span key={d} className="rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs text-blue-800">{d}</span>
                                            ))}
                                        </div>
                                    </div>
                                )}

                                {/* Region */}
                                {selectedRecipe.region && (
                                    <p className="text-xs text-gray-400">Region: <span className="text-gray-600 font-medium">{selectedRecipe.region}</span></p>
                                )}

                                {/* Herbs used */}
                                <div>
                                    <p className="text-xs font-semibold uppercase tracking-wide text-gray-400 mb-2">Key Herbs</p>
                                    <div className="flex flex-wrap gap-1.5">
                                        {selectedRecipe.herbs_used.length > 0
                                            ? selectedRecipe.herbs_used.map((h) => (
                                                <span key={h} className="rounded-full border border-green-200 bg-green-50 px-2.5 py-0.5 text-xs text-green-800">
                                                    {h}
                                                </span>
                                            ))
                                            : <span className="text-xs text-gray-400">No specific herbs listed</span>
                                        }
                                    </div>
                                </div>

                                {/* Ingredients */}
                                <div>
                                    <p className="text-xs font-semibold uppercase tracking-wide text-gray-400 mb-2">Ingredients</p>
                                    <ul className="list-disc list-inside space-y-1">
                                        {selectedRecipe.ingredients.map((ing) => (
                                            <li key={ing} className="text-sm text-gray-700">{ing}</li>
                                        ))}
                                    </ul>
                                </div>

                                {/* Method */}
                                <div>
                                    <p className="text-xs font-semibold uppercase tracking-wide text-gray-400 mb-2">Method</p>
                                    <p className="text-sm text-gray-700 leading-relaxed">{selectedRecipe.method ?? "Prepare as formulation indicates. Consult an Ayurvedic practitioner for correct dosage."}</p>
                                </div>

                                {/* Benefits */}
                                <div className="rounded-xl bg-amber-50 border border-amber-100 p-4">
                                    <p className="text-xs font-semibold uppercase tracking-wide text-amber-700 mb-1">Therapeutic Benefits</p>
                                    <p className="text-sm text-amber-900 leading-relaxed">{selectedRecipe.benefits}</p>
                                </div>
                            </div>
                        </div>
                    )}
                </>
            )}
        </div>
    );
}
