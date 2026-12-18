"""Finding the food a person means. Shared by the diary search and the food library.

Candidates come from the catalog by name prefix, local-language name, alias and full-text match on the typed words and their
spelling-variant form (search_synonyms: idly -> idli, ragi -> finger millet). They are then ranked by how well they match:
  - the person's favourites, then foods they logged recently;
  - the exact food: its name, its first part ("Spinach" in "Spinach, raw") or an alias/local name equal to what was typed, including
    names written the other way round ("Milk, whole" for "whole milk");
  - every typed word present;
  - a cooking word that was typed (boiled, roasted...) must be in the name; with none typed, the plain raw food is preferred;
  - processed variants (dried, powder, oil, juice, canned, fried, "fat added", glutinous...) rank below the plain food unless asked for,
    and so does a plain vegetable "from restaurant";
  - shorter, plainer names win ties; verified catalog values win over unverified ones;
  - between equally good matches, IFCT foods and TrackCal recipes (Indian values, Indian portions) win over USDA's versions
    of the same dish ("Upma" from USDA's survey foods is 87 kcal per 100 g; the IFCT-based recipe is the one people mean).
"""
from __future__ import annotations

import os
import re
import threading
import time

from sqlalchemy import case, func, or_, text
from sqlalchemy.orm import load_only, selectinload

import models

VARIANT = {'dried', 'dehydrated', 'powder', 'powdered', 'oil', 'flour', 'juice', 'canned', 'frozen', 'fried', 'sweetened', 'glutinous', 'roll',
           'nfs', 'added', 'mix', 'prepared', 'baby', 'infant', 'sauce', 'soup', 'instant', 'concentrate', 'syrup', 'candied', 'salted', 'smoked',
           'stuffed', 'breaded', 'paste', 'chips', 'pickle', 'pickled', 'desiccated', 'imitation', 'substitute', 'formula', 'drink', 'beverage',
           'dessert', 'frosted', 'pie', 'cake', 'cookie', 'candy', 'farmer', 'farmers', 'paneer', 'paratha', 'curry', 'masala', 'cup',
           'light', 'ready', 'heat', 'ns', 'sliced', 'butter', 'margarine', 'made', 'duck', 'goose', 'quail', 'emu', 'ostrich', 'deli', 'luncheon', 'nonfat', 'lowfat', 'reduced', 'lite', 'turkey',
           'quial', 'yolk', 'dry'}   # 'quial': IFCT's spelling of quail
COOKING = {'cooked', 'boiled', 'baked', 'roasted', 'fried', 'steamed', 'grilled', 'raw', 'fresh', 'roast', 'boil'}
POOL = 400
# Foods people eat cooked, never as bought: with no cooking word typed, the cooked food is the one they mean
# ("rice" is a plate of cooked rice at ~130 kcal per 100 g, not raw grain at ~350).
EATEN_COOKED = {'rice', 'dal', 'daal', 'rajma', 'rajmah', 'oat', 'oatmeal', 'pasta', 'spaghetti', 'macaroni', 'noodle', 'quinoa', 'lentil', 'chickpea',
                'chana', 'moong', 'masoor', 'toor', 'urad', 'barley', 'millet', 'couscous', 'bulgur', 'bean', 'pea', 'chole', 'khichdi', 'porridge'}
COOKED_WORDS = {'cooked', 'boiled', 'steamed', 'baked', 'roasted', 'grilled', 'curry', 'dal', 'plain'}
# USDA's "from restaurant" version of a plain vegetable is the same vegetable with restaurant fat added ("Green peas, cooked,
# from restaurant" 119 kcal against 84 boiled): ranked below the plain one unless "restaurant" is typed. Restaurant dishes
# (Spanish rice, pizza) are left alone: there the restaurant version is often the one people mean (18 Dec 2026).
PLAIN_VEG_GROUPS = {'broccoli', 'carrots', 'corn', 'string beans'}


def rank_columns():
    """Only what ranking reads: id, name, normalised name and whether the values are verified."""
    return load_only(models.Food.id, models.Food.name, models.Food.name_normalized, models.Food.is_verified, models.Food.external_id, models.Food.data_source,
                     models.Food.category)


def canonical_term(db, query):
    """Spelling variants and local names (idly, gobhi, capsicum...) map to the catalog's word via the search_synonyms table: the
    whole query first ("patta gobhi" -> cabbage), otherwise word by word ("cooked oatmeal" -> cooked oats)."""
    if not query:
        return query
    row = db.get(models.SearchSynonym, query)
    if row:
        return row.canonical
    words = query.split()
    if len(words) > 1:
        found = {r.term: r.canonical for r in db.query(models.SearchSynonym).filter(models.SearchSynonym.term.in_(words))}
        return ' '.join(found.get(w, w) for w in words)
    return query


def stem(word):
    """Plural to singular, enough for food names: berries -> berry, tomatoes -> tomato, pistachios -> pistachio."""
    if len(word) > 4 and word.endswith('ies'): return word[:-3] + 'y'
    if len(word) > 5 and word.endswith(('oes', 'ches', 'shes', 'sses')): return word[:-2]
    if len(word) > 3 and word.endswith('s') and not word.endswith(('ss', 'us', 'is')): return word[:-1]
    return word


def _words(s):
    return re.findall(r'[^\W\d_]+', (s or '').lower(), flags=re.UNICODE)


def _fulltext(term, all_words):
    words = [stem(w) for w in re.findall(r'\w+', term, flags=re.UNICODE) if len(w) >= 3]
    return ' '.join(('+' if all_words else '') + w + '*' for w in words)


def candidates(db, terms, category='', all_words=True):
    # Ranking needs four columns; full rows and nutrition are loaded later, only for the foods returned (Phase I: the pure-Python
    # driver spent most of each search reading 400 whole rows).
    q = db.query(models.Food).options(rank_columns())
    conditions = []
    for i, t in enumerate(terms):
        aliases = db.query(models.FoodAlias.food_id).filter(models.FoodAlias.alias.like(f'{t}%'))
        singular = ' '.join(stem(w) for w in t.split())
        translations = db.query(models.FoodTranslation.food_id).filter(models.FoodTranslation.name.like(f'%{t}%'))
        # Names often start with a word other than the first one typed: "Milk, whole" for "whole milk", "Egg, ..." for "boiled egg".
        starts = [models.Food.name_normalized.like(f'{stem(w)}%') for w in t.split() if len(w) >= 3 and w not in COOKING]
        # Local names often add words around the one typed ("chana ko dal" for chana dal): any alias starting with a typed word counts.
        starts += [models.Food.id.in_(db.query(models.FoodAlias.food_id).filter(models.FoodAlias.alias.like(f'{w}%'))) for w in t.split() if len(w) >= 4 and w not in COOKING]
        conditions += [models.Food.name_normalized.like(f'{t}%'), models.Food.name.like(f'{t}%'), models.Food.name_normalized.like(f'{singular}%'),
                       *starts, models.Food.id.in_(aliases), models.Food.id.in_(translations)]
        ft = _fulltext(t, all_words)
        if ft:
            conditions.append(text(f'MATCH (foods.name) AGAINST (:ft{i} IN BOOLEAN MODE)').bindparams(**{f'ft{i}': ft}))
    if not conditions:
        return []
    q = q.filter(or_(*conditions))
    if category:
        q = q.filter(models.Food.category == category)
    # A cheap first sort, so the cap keeps the likeliest foods: name starting with what was typed, then shorter names.
    head = terms[0]
    starts = [models.Food.name_normalized.like(f'{stem(w)}%') for t in terms for w in t.split() if len(w) >= 3 and w not in COOKING]
    named = [models.Food.id.in_(db.query(models.FoodAlias.food_id).filter(models.FoodAlias.alias.like(f'{t}%'))) for t in terms] +             [models.Food.id.in_(db.query(models.FoodTranslation.food_id).filter(models.FoodTranslation.name.like(f'%{t}%'))) for t in terms]
    # A name holding every typed word comes first: "McDONALD'S, Chicken McNUGGETS" for "chicken mcnuggets" was crowded out of
    # the pool by hundreds of names starting "Chicken, ..." (restaurant test, 29 Nov 2026).
    every = _fulltext(head, True) if len(_words(head)) >= 2 else ''
    all_words = [(text('MATCH (foods.name) AGAINST (:every IN BOOLEAN MODE)').bindparams(every=every), -1)] if every else []
    early = case(*all_words, (or_(models.Food.name_normalized.like(f'{head}%'), *named), 0), *([(or_(*starts), 1)] if starts else []), else_=2)
    return q.order_by(early, func.char_length(models.Food.name)).limit(POOL).all()


def relevance(food, phrase, words, alias_names, favourite=False, recent=False):
    name = (food.name or '').lower()
    name_words = _words(name)
    parts = [p.strip() for p in name.split(',')]
    s = 1000.0 if favourite else 500.0 if recent else 0.0
    aliases = {a.lower() for a in alias_names}
    core = set(_words(' '.join(parts[:3])))
    recipe = (getattr(food, 'external_id', None) or '').startswith('recipe:')
    if phrase in aliases and recipe:
        # An Indian everyday name ("dal", "tea") on a TrackCal recipe is the dish as eaten, ahead of USDA's "Dal" (a US
        # restaurant version) or "Tea, bubble" (29 Nov 2026, after the USDA import).
        s += 132
    elif name == phrase or parts[0] == phrase:
        s += 120
    elif phrase in aliases:
        # An Indian everyday name ("chai", "sugar") on an IFCT food is as exact as a name.
        s += 120 if getattr(food, 'data_source', None) == models.NutritionDataSource.ifct else 110
    elif words and {stem(w) for w in words} <= {stem(c) for c in core} and len(core) <= len(words) + 2:
        s += 95                                        # "Milk, whole" for "whole milk", "Egg, white, raw" for "egg white"
    elif re.match(re.escape(phrase) + r'\b', name):
        s += 80
    elif any(a.startswith(phrase) for a in aliases):
        s += 60
    matched = sum(1 for w in words if any(t.startswith(stem(w)) for t in name_words) or any(w in a for a in aliases))
    s += 15 * matched + (25 if words and matched == len(words) else 0)
    if words and all(any(t.startswith(stem(w)) for t in name_words) for w in words):
        s += 6                                         # in the name itself, not only a local nickname (IFCT calls pomfret "halwa")
    asked = {w for w in words if w in COOKING}
    for w in asked:
        s += 20 if any(t.startswith(w[:4]) for t in name_words) else -12
    extra = [t for t in name_words if not any(t.startswith(stem(w)) or w.startswith(t) for w in words)]
    eaten_cooked = not asked and any(stem(w) in EATEN_COOKED for w in words)
    if eaten_cooked:
        dish = (getattr(food, 'external_id', None) or '').startswith('recipe:')   # TrackCal recipes are cooked as served
        if dish or (any(t in COOKED_WORDS for t in name_words) and 'raw' not in name_words): s += 12
        else: s -= 10                                  # dry grain or pulse as bought (IFCT doesn't say "raw" for these)
    elif not asked and 'raw' in name_words and len(extra) <= 3:
        s += 8                                         # nothing about cooking typed: the plain food as bought
    if 'ripe' in name_words and not {'raw', 'green', 'unripe'} & set(words):
        s += 9                                         # fruit as eaten; IFCT's "Mango, green, raw" is the unripe fruit
    if 'whole' in name_words and 'whole' not in words:
        s += 3                                         # "egg" and "milk" mean the whole food, not the white or the skimmed
    negated = {name_words[i + 1] for i, t in enumerate(name_words[:-1]) if t in ('no', 'without')}   # "(no oil)" is not an oil
    s -= min(45, 15 * sum(1 for t in extra if t in VARIANT and t not in words and t not in negated and not (eaten_cooked and t in COOKED_WORDS)))
    s -= min(20, 2 * len(extra))
    if 'restaurant' in name_words and 'restaurant' not in words:
        group = (getattr(food, 'category', None) or '').lower()
        if 'vegetable' in group or group in PLAIN_VEG_GROUPS: s -= 15
    s -= .02 * len(name)
    if food.is_verified:
        s += 5
    if getattr(food, 'data_source', None) == models.NutritionDataSource.ifct:
        s += 6                                         # Indian values and portions break ties with USDA's version of a dish
    return s


# The catalog's order for a search is the same for everyone; only favourites and recent foods differ, and they are added on top.
# So the ranked order is kept for a while per (search, category): a popular search ("rice") is ranked once, not for every person.
# Off under APP_ENV=testing unless set, so tests that add catalog rows never see an old order.
CACHE_SIZE = 512
_cache, _cache_lock = {}, threading.Lock()


def cache_seconds():
    default = '0' if os.getenv('APP_ENV') == 'testing' else '600'
    try:
        return max(0, int(os.getenv('FOOD_SEARCH_CACHE_SECONDS', default)))
    except ValueError:
        return 0


def clear_cache():
    with _cache_lock:
        _cache.clear()


def ranked(db, query, category=''):
    """([(food id, relevance without personal boosts, normalised name)], canonical term, mode), best first; None to browse."""
    query = (query or '').strip().lower()
    ttl, key = cache_seconds(), (query, category)
    if ttl:
        with _cache_lock:
            hit = _cache.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]
    term = canonical_term(db, query)
    terms = [t for t in dict.fromkeys((query, term)) if t]
    if not terms:
        return None, term, 'browse'
    pool, mode = candidates(db, terms, category, all_words=True), 'ranked match'
    if len(pool) < 50:   # the largest page any caller asks for, so every caller gets at least the matches it did before
        seen = {f.id for f in pool}
        pool += [f for f in candidates(db, terms, category, all_words=False) if f.id not in seen]
    if not pool and len(term) >= 3:
        pool = db.query(models.Food).options(rank_columns()) \
            .filter(or_(*[models.Food.name_normalized.like(f'%{t}%') for t in terms])).filter(models.Food.category == category if category else True).limit(POOL).all()
        mode = 'bounded substring fallback'
    ids = [f.id for f in pool]
    names = {}
    if ids:
        for food_id, alias in db.query(models.FoodAlias.food_id, models.FoodAlias.alias).filter(models.FoodAlias.food_id.in_(ids)):
            names.setdefault(food_id, []).append(alias)
        for food_id, local in db.query(models.FoodTranslation.food_id, models.FoodTranslation.name).filter(models.FoodTranslation.food_id.in_(ids)):
            names.setdefault(food_id, []).extend(n.strip() for n in local.split(' / '))
    best = {}
    for t in terms:
        words = _words(t)
        for f in pool:
            best[f.id] = max(best.get(f.id, -1e9), relevance(f, t, words, names.get(f.id, [])))
    order = sorted(((f.id, best[f.id], f.name_normalized or '') for f in pool), key=lambda r: (-r[1], r[2], r[0]))
    result = (order, term, mode)
    if ttl:
        with _cache_lock:
            if len(_cache) >= CACHE_SIZE:
                _cache.pop(next(iter(_cache)))
            _cache[key] = (time.monotonic() + ttl, result)
    return result


def find(db, query, category='', favourites=(), recent=(), limit=12, offset=0):
    """(foods ranked best first, the canonical term searched, how they were found)."""
    order, term, mode = ranked(db, query, category)
    if order is None:
        rows = db.query(models.Food).options(selectinload(models.Food.nutrients).selectinload(models.FoodNutrient.nutrient_def), selectinload(models.Food.portions)) \
            .filter(models.Food.category == category if category else True).order_by(models.Food.name_normalized, models.Food.id).offset(offset).limit(limit + 1).all()
        return rows, term, 'browse'
    # Personal boosts on top of the shared order: favourites first, then foods logged recently (as relevance() would add them).
    favourites, recent = set(favourites), set(recent)
    boosted = sorted(order, key=lambda r: (-(r[1] + (1000 if r[0] in favourites else 500 if r[0] in recent else 0)), r[2], r[0]))
    page = [r[0] for r in boosted[offset:offset + limit + 1]]
    loaded = {f.id: f for f in db.query(models.Food).options(selectinload(models.Food.nutrients).selectinload(models.FoodNutrient.nutrient_def),
                                                            selectinload(models.Food.portions)).filter(models.Food.id.in_(page or [''])).populate_existing()}
    return [loaded[i] for i in page if i in loaded], term, mode
