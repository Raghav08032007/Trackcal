"""Phase 6: eating out. 100 restaurant and fast-food dishes typed the way people say them (tests/restaurant_bench.py); the
first result must be within ±20 % of USDA's lab value per 100 g. Runs only where USDA is imported (scripts/import_usda.py).
`pytest tests/test_restaurant_accuracy.py -s` prints every miss."""
import pytest

import database
import models
from services.food_search import search
from tests.restaurant_bench import DISHES


def usda_loaded():
    with database.SessionLocal() as db:
        return db.query(models.Food).filter(models.Food.data_source == models.NutritionDataSource.usda, models.Food.name.like('Restaurant,%')).count() > 20


@pytest.mark.skipif(not usda_loaded(), reason='USDA restaurant foods are not imported here (scripts/import_usda.py)')
def test_restaurant_dishes_are_found_within_20_percent():
    passed, misses = 0, []
    with database.SessionLocal() as db:
        for typed, kcal in DISHES:
            hits = search(db, typed, limit=3)
            first = hits[0] if hits else None
            ok = bool(first) and abs(first['calories'] - kcal) <= .2 * kcal
            passed += ok
            if not ok: misses.append(f"{typed!r}: {first['name'] if first else 'nothing'} {round(first['calories']) if first else ''} vs {kcal}")
    print(f'\nrestaurant dishes within 20 %: {passed} of {len(DISHES)}')
    for m in misses: print('  miss', m)
    assert passed >= 90, f'{passed}/100 within 20 %'
