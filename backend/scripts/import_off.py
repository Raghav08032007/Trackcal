"""Import packaged foods from Open Food Facts into the food catalog (Phase 6): searchable by name, and barcode scans of
these products answer from our own database (fast, and still working when Open Food Facts is down).

Usage:  python scripts/import_off.py                       (India, the 3,000 most-scanned products)
        python scripts/import_off.py --country india --pages 30 --refresh

- Data: Open Food Facts, a free, open, collaborative database (ODbL). Community data can be wrong, so each product is
  kept only when it has energy, protein, carbs and fat that agree with each other (services/nutrition_math), and the app
  says "check the label".
- Uses the public search API politely: one page of 100 a few seconds apart (Open Food Facts allows about 10 search
  requests a minute), a descriptive User-Agent, and each page is saved under backend/runtime/off/ so a re-run reads the
  saved pages (pass --refresh to fetch again).
- Idempotent: foods are upserted by (source open_food_facts, barcode); the barcode cache is seeded for a year.
Prints counts only.
"""
import argparse, json, re, sys, time
from datetime import timedelta
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import models  # noqa: E402
from database import SessionLocal  # noqa: E402
from services import barcode_lookup  # noqa: E402
from sqlalchemy.dialects.mysql import insert as mysql_insert  # noqa: E402
from timeutil import utcnow  # noqa: E402

SEARCH = "https://world.openfoodfacts.org/api/v2/search"
FIELDS = "code,product_name,product_name_en,brands,nutriments,serving_size,categories_tags,allergens_tags,ingredients_text,nova_group,countries_tags"
# Our mapped field -> catalog nutrient slug.
SLUGS = {"energy_kcal": "energy_kcal", "protein_g": "protein", "carbs_g": "carbohydrates", "fat_g": "fat", "fiber_g": "fiber",
         "sugar_g": "sugar", "sodium_mg": "sodium", "saturated_fat_g": "saturated_fat"}
REQUIRED = ("energy_kcal", "protein_g", "carbs_g", "fat_g")
SOURCE_NOTE = "Open Food Facts (ODbL); check the label"
DELAY_S = 6.5


def pages(country, count, refresh):
    folder = ROOT / "runtime" / "off" / country
    folder.mkdir(parents=True, exist_ok=True)
    for page in range(1, count + 1):
        path = folder / f"page-{page:03d}.json"
        if path.exists() and not refresh:
            data = json.loads(path.read_text(encoding="utf-8"))
        else:
            params = {"countries_tags_en": country, "fields": FIELDS, "page_size": 100, "page": page, "sort_by": "unique_scans_n"}
            response = None
            for attempt in range(5):   # Open Food Facts answers 503 when busy: back off and try again
                try:
                    response = httpx.get(SEARCH, params=params, timeout=60, headers={"User-Agent": barcode_lookup.USER_AGENT})
                    if response.status_code == 200: break
                except httpx.HTTPError:
                    response = None
                time.sleep(20 * (attempt + 1))
            if response is None or response.status_code != 200:
                print(f"page {page}: Open Food Facts unavailable; keeping the {page - 1} pages imported so far"); return
            data = response.json(); path.write_text(json.dumps(data), encoding="utf-8"); time.sleep(DELAY_S)
        products = data.get("products") or []
        if not products: return
        yield from products


def usable(code, product):
    """The mapped product when it is good enough for the catalog, else None."""
    try: code = barcode_lookup.normalize(code)
    except barcode_lookup.LookupError_: return None
    mapped = barcode_lookup.map_product(code, product)
    values = mapped["nutrients_per_100g"]
    if not mapped["product_name"] or any(values.get(k) is None for k in REQUIRED) or mapped["consistency_warning"]: return None
    if values["energy_kcal"] > 900 or values["energy_kcal"] <= 0 and values["fat_g"] + values["carbs_g"] + values["protein_g"] > 1: return None
    return mapped


def display_name(mapped):
    name, brand = mapped["product_name"].strip(), (mapped["brand"] or "").split(",")[0].strip()
    return (f"{brand} {name}" if brand and brand.lower() not in name.lower() else name)[:255]


def run(products, db, country):
    definitions = {d.slug: d.id for d in db.query(models.NutrientDefinition).filter(models.NutrientDefinition.slug.in_(SLUGS.values())).all()}
    existing = dict(db.query(models.Food.external_id, models.Food.id).filter(models.Food.data_source == models.NutritionDataSource.open_food_facts))
    brands = {b.name.lower(): b for b in db.query(models.Brand).all()}
    created = updated = skipped = 0
    now = utcnow()
    for index, product in enumerate(products, 1):
        mapped = usable(str(product.get("code") or ""), product)
        if not mapped: skipped += 1; continue
        code = mapped["barcode"]
        # The brand first: saving it flushes the session, so the food row must not be pending yet without a name.
        brand_name, brand = (mapped["brand"] or "").split(",")[0].strip()[:255], None
        if brand_name:
            brand = brands.get(brand_name.lower())
            if not brand:
                brand = models.Brand(name=brand_name, country_code="IN" if country == "india" else None); db.add(brand); db.flush(); brands[brand_name.lower()] = brand
        name = display_name(mapped)
        row = db.get(models.Food, existing[code]) if code in existing else None
        if row:
            updated += 1; row.nutrients.clear(); row.portions.clear(); db.flush()
        else:
            row = models.Food(data_source=models.NutritionDataSource.open_food_facts, external_id=code, name=name,
                              name_normalized=re.sub(r"\s+", " ", name.lower()).strip()[:255])
            db.add(row); created += 1
        row.brand_id = brand.id if brand else None
        row.name = name
        row.name_normalized = re.sub(r"\s+", " ", name.lower()).strip()[:255]
        tags = [t for t in (product.get("categories_tags") or []) if isinstance(t, str)]
        row.category = (re.sub(r"^[a-z]{2}:", "", tags[-1]).replace("-", " ")[:100] if tags else None)
        row.is_verified, row.is_generic = False, False
        row.cuisine_region = "India" if country == "india" else None
        row.serving_size_g, row.serving_size_unit, row.serving_size_description = 100, "g", "100 g"
        values = {SLUGS[k]: v for k, v in mapped["nutrients_per_100g"].items() if v is not None and SLUGS.get(k) in definitions}
        row.data_completeness_score = round(len(values) / len(SLUGS), 2)
        row.nutrients = [models.FoodNutrient(nutrient_def_id=definitions[slug], amount_per_100g=round(v, 3), source_note=SOURCE_NOTE) for slug, v in values.items()]
        if mapped["serving_g"] and 0 < mapped["serving_g"] <= 2000:
            row.portions = [models.FoodPortion(label=(mapped["serving_size"] or "1 serving")[:120], grams=mapped["serving_g"], position=0)]
        db.flush(); existing[code] = row.id
        cache = {"found": True, "product": mapped, "fetched_at": now, "expires_at": now + timedelta(days=365)}
        db.execute(mysql_insert(models.BarcodeCache).values(barcode=code, **cache).on_duplicate_key_update(**cache))
        if index % 100 == 0: db.commit()   # one page at a time, so an interrupted import keeps what it has
    db.commit()
    return created, updated, skipped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", default="india"); parser.add_argument("--pages", type=int, default=30); parser.add_argument("--refresh", action="store_true")
    options = parser.parse_args()
    with SessionLocal() as db:
        print("created %d, updated %d, skipped %d" % run(pages(options.country, options.pages, options.refresh), db, options.country))
        print("foods from Open Food Facts:", db.query(models.Food).filter(models.Food.data_source == models.NutritionDataSource.open_food_facts).count())


if __name__ == "__main__":
    main()
