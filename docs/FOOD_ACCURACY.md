# Food accuracy

How the food catalogue was measured, what was wrong, and how the fixes were checked.

## What is measured

`backend/tests/test_food_accuracy.py` has 34 everyday foods, from rice and roti to sugar. Each was checked on what the search returns first when someone types the food's everyday name:

- **Right food:** the top result is the food people mean. For example, cooked rice for "rice", not raw grain.
- **Right calories:** its value per 100 g sits within the published range for that food (IFCT 2017 / USDA FoodData Central). The range is widened for regional and home-recipe variation.
- **Right portion:** the first portion offered is a realistic serving, for example 1 roti ≈ 40 g or 1 teaspoon of sugar ≈ 4 g.

It runs wherever the IFCT catalogue is loaded. To see the score per food group, run:

```
pytest tests/test_food_accuracy.py -s
```

## Results (test catalogue: IFCT 2017 + TrackCal standard recipes)

**Overall: 74/100 before (25 of 34 correct), 100/100 after (34 of 34).** Before the fixes, these searches went wrong:

| Typed | Top result before | Error |
|---|---|---|
| rice | Rice, raw, milled (356 kcal) | about 3× the calories of cooked rice (119) |
| rajma | Rajmah, red, dry (299) | about 3× the cooked curry (106) |
| egg / boiled egg | Quail egg | wrong food |
| roti | Bajra roti | wrong grain; "(no oil)" counted as an oil product |
| curd | Curd rice | plain curd missing |
| sugar | Custard apple | sugar missing |
| peanuts | nothing | IFCT calls it "Ground nut" |
| mango | Mango, green, raw | unripe fruit |

After the fixes, every group scores 100/100: grains, dishes, protein, dairy, fruit, vegetables and sweet.

## Fixes

- **Search ranking** (`services/food_rank.py`):
  - Rice, dal, rajma, oats, pasta and other grains and pulses mean the cooked food unless "raw" is typed.
  - Ripe fruit comes before unripe fruit, and the whole food before part of it (egg white, yolk).
  - IFCT's spelling "quial" ranks as a variant, like "quail".
  - Words after "no" or "without" no longer count against a food.
- **New standard foods** (`data/standard_recipes.py`):
  - Curd (dahi, plain), from IFCT whole cow milk, which has the same composition.
  - Sugar (white), from the USDA "Sugars, granulated" value already used by the recipes.
  - A "rajma" alias on the cooked rajma curry.
- **Search synonyms** (migration `0031`): peanut and groundnut → ground nut, and kaju, badam, akhrot and kishmish → their catalogue names.

## The 188-food test (18 December 2026): 97/100 to 100/100

`tests/food_bench.py` has 188 everyday foods in 13 groups (`pytest tests/test_food_accuracy.py -s`). On the test catalogue
(IFCT 2017, TrackCal standard foods and the USDA import) it scored 97/100: 182 of 188. The six misses, and what changed:

| Typed | Top result before | Fix |
|---|---|---|
| cornflakes | nothing ("corn flakes" as two words worked) | search name cornflakes → corn flakes (migration `0049`) |
| green peas | Green peas, cooked, from restaurant (119 kcal) | a plain vegetable "from restaurant" now ranks below the plain one unless "restaurant" is typed: Green peas, fresh, cooked, no added fat (84) |
| pakora | USDA "Pakora" (125 kcal, low for a fried snack) | "pakora" added as a name of TrackCal's onion pakora (262 kcal), as "rajma" was before |
| makhana | nothing | new standard food from ICMR-NIN *Nutritive Value of Indian Foods*: 347 kcal |
| toned milk | Milk, whole, Cow | new standard foods from the FSSAI minimum composition: toned milk (3.0% fat, 8.5% solids-not-fat) 58 kcal, double toned (1.5%, 9.0%) 46 kcal |
| grapes | Grapes, raw (83 kcal), the right food | the test's range was too narrow: 50–80 left out USDA's own current values (80 green, 86 red); widened to 50–90, noted on the row |

**After: 188 of 188 (100/100), every group 100.** The restaurant test stays at 92 of 100: a first version that ranked every
"from restaurant" food lower dropped it to 91 (Spanish rice is meant as the restaurant dish), so the rule covers only plain
vegetables (USDA's vegetable groups).

Honest notes:
- One of the six was the test, not the app (grapes). The range change is written on the row with the old value.
- This is the test catalogue. Production also has the full USDA and Open Food Facts imports, which add more look-alike names.
- Toned milk is worked out from the legal minimum composition, not a lab value; a brand can be slightly richer.

## Limits

- This measures the catalogue and search, which is what a typed or spoken meal and a scanned barcode rely on. AI photo estimates are measured from real use instead (`services/accuracy.py`: estimate vs what the person kept, target ±20 %).
- Bread, oats, pasta and tofu are not in IFCT. They come from the full USDA import (`scripts/import_usda.py`), which production loads.
- To apply these changes to a database:
  1. Run `alembic upgrade head` (0049 adds the cornflakes name).
  2. Run `python scripts/seed_standard_recipes.py` (adds toned milk, double toned milk and makhana, and the pakora name).
