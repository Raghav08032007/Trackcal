"""Packaged foods from Open Food Facts (Phase 6): import into the catalog, search by name, and barcode answers from the
catalog when Open Food Facts is down. No network."""
import importlib.util
from pathlib import Path

import httpx
import pytest

import database
import models
from services import barcode_lookup as bl, food_search

spec = importlib.util.spec_from_file_location('import_off', Path(__file__).resolve().parents[1] / 'scripts' / 'import_off.py')
off = importlib.util.module_from_spec(spec); spec.loader.exec_module(off)

# A made-up barcode, so the real Parle-G a full import brings in (8901719134845) is never touched or confused with this sample.
PARLE = '8901234000014'
GOOD = {'code': PARLE, 'product_name': 'Parle-G Biscuit', 'brands': 'Parle', 'serving_size': '4 biscuits (25 g)', 'categories_tags': ['en:snacks', 'en:biscuits'],
        'nutriments': {'energy-kcal_100g': 454, 'proteins_100g': 7.3, 'carbohydrates_100g': 77.6, 'fat_100g': 12.8, 'sugars_100g': 25, 'sodium_100g': 0.3}}
NO_FAT = {'code': '8901058000290', 'product_name': 'Something', 'nutriments': {'energy-kcal_100g': 300, 'proteins_100g': 5, 'carbohydrates_100g': 60}}
WRONG = {'code': '8906002830062', 'product_name': 'Impossible bar', 'nutriments': {'energy-kcal_100g': 50, 'proteins_100g': 30, 'carbohydrates_100g': 60, 'fat_100g': 30}}
BAD_CODE = {'code': '12345', 'product_name': 'Bad code', 'nutriments': GOOD['nutriments']}


def test_import_keeps_complete_consistent_products_and_seeds_the_barcode_cache():
    with database.SessionLocal() as db:
        for old in db.query(models.Food).filter_by(data_source=models.NutritionDataSource.open_food_facts, external_id=PARLE): db.delete(old)
        db.query(models.BarcodeCache).filter_by(barcode=PARLE).delete(); db.commit()   # this sample from an earlier run
        created, updated, skipped = off.run([GOOD, NO_FAT, WRONG, BAD_CODE], db, 'india')
        assert (created, skipped) == (1, 3)
        food = db.query(models.Food).filter_by(data_source=models.NutritionDataSource.open_food_facts, external_id=PARLE).one()
        assert food.name == 'Parle Parle-G Biscuit' or food.name == 'Parle-G Biscuit'
        assert food.brand.name == 'Parle' and food.portions[0].grams == 25 and food.category == 'biscuits'
        assert db.get(models.BarcodeCache, PARLE).found
        assert off.run([GOOD], db, 'india')[1] == 1          # a re-run updates in place
        hits = food_search.search(db, 'parle g biscuit')
        assert hits and 'Parle' in hits[0]['name']


def test_barcode_answers_from_the_catalog_when_open_food_facts_is_down(monkeypatch):
    with database.SessionLocal() as db:
        off.run([GOOD], db, 'india')
        db.query(models.BarcodeCache).filter_by(barcode=PARLE).delete(); db.commit()
        def down(url): raise httpx.ConnectError('down')
        monkeypatch.setattr(bl, '_http_get', down); monkeypatch.setattr(bl, 'breaker', bl._Breaker())
        product = bl.lookup(db, PARLE)
        assert product['nutrients_per_100g']['energy_kcal'] == pytest.approx(454) and product['brand'] == 'Parle' and product['serving_g'] == 25
