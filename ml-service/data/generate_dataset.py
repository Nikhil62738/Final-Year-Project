"""
FDA SafeWatch - Food Safety Complaint Severity Dataset Generator
-----------------------------------------------------------------
Dataset Limitation & Provenance Note:
This dataset is synthetically compiled to calibrate the Random Forest ML classifier
to FDA risk management levels (Low, Medium, High).
Disclaimer:
This is a synthetic training dataset designed for operational risk prioritization
and triaging. It does not claim real-world clinical, microbiological, or epidemiological accuracy.
"""

import os
import random
import pandas as pd

random.seed(42)

HIGH_SEVERITY_TEMPLATES = [
    ("adulteration", "Found toxic chemical powder mixed in cooking oil at {vendor}. Customers complained of burning throat and intense abdominal spasms."),
    ("adulteration", "Milk purchased from {vendor} turned out to be synthetic detergent milk. Child hospitalized with acute toxic poisoning."),
    ("adulteration", "Spices sold at {vendor} mixed with lead chromate and toxic dyes. Severe chemical toxicity reported."),
    ("adulteration", "Paneer and butter adulterated with industrial starch and urea at {vendor}. Multiple customers rushed to hospital with poisoning."),
    ("adulteration", "Mineral water bottles at {vendor} contaminated with chemical solvent odor. Caused immediate vomiting and nausea."),
    ("adulteration", "Sweet shop {vendor} using non-edible silver foil (vark) containing high traces of heavy metals."),
    ("pest_contamination", "Dead rat carcass discovered floating inside sambar vessel in kitchen of {vendor}. Extremely hazardous bio-risk."),
    ("pest_contamination", "Fried snack from {vendor} had deep-fried lizard inside. Customer suffered severe vomiting and shock."),
    ("pest_contamination", "Flock of live cockroaches and maggot infestation inside flour storage bins at {vendor} bakery."),
    ("pest_contamination", "Dead mouse found in soft drink bottle purchased sealed from {vendor}. Immediate public health hazard."),
    ("pest_contamination", "Severe rodent infestation with rodent feces all over food prep counters and raw meat cuts at {vendor}."),
    ("pest_contamination", "Live maggots crawling in mutton curry served at {vendor}. 3 patrons fell critically ill."),
    ("expired_product", "Consuming expired infant baby formula from {vendor} resulted in severe diarrhea and ICU admission of baby."),
    ("expired_product", "Meat packets expired 3 months ago repackaged with fake expiry stickers at {vendor}. Meat was black and toxic."),
    ("expired_product", "Expired tinned fish caused botulism symptoms, blurred vision, and emergency hospitalization after eating at {vendor}."),
    ("expired_product", "Dairy products expired 4 weeks ago sold at {vendor}. Severe food poisoning outbreak affecting 12 hostel students."),
    ("unhygienic_premises", "Raw sewage pipe leaking directly over uncovered food prep area and cooking cauldrons at {vendor}."),
    ("unhygienic_premises", "Cooks with open infected skin lesions handling cooked food without gloves or sanitization at {vendor}."),
    ("unhygienic_premises", "Restaurant {vendor} using contaminated toilet water tank for drinking water and cooking broth."),
    ("unhygienic_premises", "Stagnant drainage overflow inside kitchen area surrounded by raw poultry and exposed salads at {vendor}."),
    ("mislabeling", "Allergen omission: Product from {vendor} labeled 100% nut-free contained peanut paste; customer suffered severe anaphylactic shock."),
    ("mislabeling", "Gluten-free flour from {vendor} heavily contaminated with wheat flour, causing acute emergency in celiac patient."),
    ("mislabeling", "Infant cereal from {vendor} had false zero-sugar claims while testing positive for heavy sugar and chemical preservative."),
    ("other", "Shattered glass fragments found baked inside bread loaf from {vendor}; customer suffered internal mouth and throat cuts."),
    ("other", "Industrial machine grease and metal shaving contamination in cooked dal at {vendor}. Multiple patrons fell ill.")
]

MEDIUM_SEVERITY_TEMPLATES = [
    ("adulteration", "Ghee sold at {vendor} seems adulterated with excessive vegetable vanaspati wax. Lacks authentic aroma and curdles weirdly."),
    ("adulteration", "Chili powder from {vendor} leaves excessive brick-colored sedimentation in water. Likely adulterated with flour powder."),
    ("adulteration", "Honey bought from {vendor} crystallized completely into thick sugar syrup within three days."),
    ("adulteration", "Loose mustard oil from {vendor} has unusually pungent artificial color and pungent burning smell when heated."),
    ("pest_contamination", "Noticed small ants and several fruit flies hovering over open sweets tray at {vendor} counter."),
    ("pest_contamination", "Two dead flies found in soup bowl served at {vendor}. Staff brushed it off dismissively."),
    ("pest_contamination", "Weevils and small grain beetles seen inside rice and pulse jars displayed at {vendor} store."),
    ("pest_contamination", "A fly was trapped inside the sealed packaged bread packet from {vendor}."),
    ("expired_product", "Bread packet purchased from {vendor} was past its best before date by 4 days with green fungal spots beginning to appear."),
    ("expired_product", "Yogurt cup bought from {vendor} was 6 days past expiry. Sour smell and slight separation of whey."),
    ("expired_product", "Biscuits packet was 2 months expired. Taste was rancid and stale when opened from {vendor}."),
    ("expired_product", "Packaged fruit juice expired last week was still on front shelves of {vendor} supermarket."),
    ("unhygienic_premises", "Kitchen floor at {vendor} was muddy and greasy with uncleaned food spills and overflowing dustbins."),
    ("unhygienic_premises", "Food handlers at {vendor} not wearing aprons or caps. Smoking near food serving counter."),
    ("unhygienic_premises", "Utensils washed in soapy lukewarm water without clean running water rinse at {vendor} fast food stall."),
    ("unhygienic_premises", "Flies swarming over open sauce bottles and uncovered chutney bowls on {vendor} tables."),
    ("mislabeling", "Manufacture date stamped on packet is printed in future date at {vendor}. Deceptive stamping."),
    ("mislabeling", "Missing nutritional information and mandatory FSSAI license number on packaged snacks from {vendor}."),
    ("mislabeling", "Packaged juice claims '100% real fruit juice' but ingredients list shows only 10% fruit pulp and added sugar at {vendor}."),
    ("mislabeling", "Net weight listed as 500g on packet from {vendor} but weighed barely 380g when checked on scale."),
    ("other", "Food served at {vendor} was lukewarm and had turned sour by evening. Likely kept unrefrigerated for hours."),
    ("other", "Plastic wrapper melted into grilled sandwich served at {vendor} cafeteria counter.")
]

LOW_SEVERITY_TEMPLATES = [
    ("adulteration", "The tea leaves from {vendor} taste weak and diluted compared to normal brand flavor."),
    ("adulteration", "Salt packet from {vendor} has minor caking and small lumps due to humidity."),
    ("pest_contamination", "Saw a single ant crawling on table napkin at {vendor} outdoor dining area."),
    ("pest_contamination", "A small gnat flew around dining table light at {vendor} bistro."),
    ("pest_contamination", "Single fly noticed near the entrance door of {vendor} bakery."),
    ("expired_product", "Product expiry date on can from {vendor} expires tomorrow, felt it was placed too close to expiry."),
    ("expired_product", "Best before date on dry pasta from {vendor} is barely a week away."),
    ("unhygienic_premises", "Server at {vendor} did not wear hand gloves while handing out paper tissue and spoon."),
    ("unhygienic_premises", "Handwash dispenser near customer washbasin was empty at {vendor} restaurant."),
    ("unhygienic_premises", "Minor water splash marks on restroom mirror and wet floor near sink at {vendor}."),
    ("unhygienic_premises", "Dust accumulated on window sills of dining room at {vendor} cafe."),
    ("unhygienic_premises", "Table was not wiped promptly after previous customer left at {vendor}."),
    ("mislabeling", "Small typo in ingredient list spelling on foreign imported biscuit pack from {vendor}."),
    ("mislabeling", "FSSAI logo printed slightly faint on plastic outer wrap of wafers at {vendor}."),
    ("mislabeling", "Batch code printing is slightly smudged and difficult to read on candy pouch from {vendor}."),
    ("mislabeling", "Price sticker overlapped the manufacturing month on candy box at {vendor}."),
    ("other", "Food was served colder than expected at {vendor}. Staff took long to replace it."),
    ("other", "Paper carry bag tore easily when carrying packaged grocery items from {vendor}."),
    ("other", "Paper cup had a minor fold on the rim when coffee was poured at {vendor} kiosk.")
]

VENDORS = [
    "Sai Sagar Fast Food", "Royal Sweets & Dairy", "Annapurna Hotel",
    "Golden Bakery", "Maharashtra Mart", "QuickBite Cafe",
    "Ganesh Cold Drinks", "Shree Krishna Canteen", "City Supermarket",
    "Highway Treat Dhaba", "Spice Junction", "Urban Grocery",
    "Daily Fresh Bakers", "New Star Chinese", "Pooja Dairy Products"
]

def generate_dataset(n_samples=600):
    records = []
    
    # Target distribution: ~200 High, ~200 Medium, ~200 Low
    per_class = n_samples // 3
    
    for _ in range(per_class):
        cat, tmpl = random.choice(HIGH_SEVERITY_TEMPLATES)
        vendor = random.choice(VENDORS)
        desc = tmpl.format(vendor=vendor)
        records.append({
            "category": cat,
            "description": desc,
            "vendor_name": vendor,
            "severity": "High"
        })
        
    for _ in range(per_class):
        cat, tmpl = random.choice(MEDIUM_SEVERITY_TEMPLATES)
        vendor = random.choice(VENDORS)
        desc = tmpl.format(vendor=vendor)
        records.append({
            "category": cat,
            "description": desc,
            "vendor_name": vendor,
            "severity": "Medium"
        })
        
    for _ in range(per_class):
        cat, tmpl = random.choice(LOW_SEVERITY_TEMPLATES)
        vendor = random.choice(VENDORS)
        desc = tmpl.format(vendor=vendor)
        records.append({
            "category": cat,
            "description": desc,
            "vendor_name": vendor,
            "severity": "Low"
        })
        
    random.shuffle(records)
    df = pd.DataFrame(records)
    return df

if __name__ == "__main__":
    out_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(out_dir, exist_ok=True)
    out_csv = os.path.join(out_dir, "food_safety_complaints.csv")
    df = generate_dataset(600)
    df.to_csv(out_csv, index=False)
    print(f"Generated {len(df)} samples saved to {out_csv}")
    print(df["severity"].value_counts())
