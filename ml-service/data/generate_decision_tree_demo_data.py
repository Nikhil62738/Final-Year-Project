"""Generate synthetic development-only records for exercising Decision Tree plumbing."""
import os, random
import pandas as pd

random.seed(42)
categories = ["adulteration", "expired_product", "unhygienic_premises", "mislabeling", "pest_contamination", "other"]
districts = ["Pune", "Mumbai", "Nashik", "Nagpur", "Thane", "Kolhapur"]
phrases = {
    "adulteration": "suspected chemical adulteration found in food sample",
    "expired_product": "expired packaged food with spoiled smell",
    "unhygienic_premises": "unhygienic kitchen and dirty food preparation area",
    "mislabeling": "product label has missing ingredients and expiry information",
    "pest_contamination": "pest infestation and insects found near prepared food",
    "other": "unsafe storage temperature reported by customer",
}
records = []
for day in range(180):
    for item in range(random.randint(1, 5)):
        category = random.choice(categories)
        district = random.choices(districts, weights=[5, 5, 3, 3, 2, 2])[0]
        status = random.choices(["resolved", "closed", "fake", "submitted", "under_review", "action_taken"], weights=[35, 15, 10, 18, 14, 8])[0]
        records.append({"description": f"{phrases[category]} at demo vendor {item}", "category": category, "district": district, "status": status, "createdAt": (pd.Timestamp("2026-01-01", tz="UTC") + pd.Timedelta(days=day, hours=item)).isoformat()})
out = os.path.join(os.path.dirname(__file__), "demo_synthetic_complaints.csv")
pd.DataFrame(records).to_csv(out, index=False)
print(f"Created {len(records)} synthetic development-only records: {out}")
