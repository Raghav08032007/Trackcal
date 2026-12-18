"""Phase E: the food a person means comes first. Made-up foods (prefix qz) keep these independent of the real catalog."""
import database, models
from tests.test_adventure import account
from tests.test_food_search import add_food, search


def names(headers, q):
    return [r['name'] for r in search(headers, q).json()['results']]


def test_the_plain_food_comes_before_processed_variants():
    _, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzegg, white, dried'); add_food(db, 'Qzegg, white, raw, fresh'); add_food(db, 'Qzcoco oil'); add_food(db, 'Qzcoco, kernel, fresh')
        add_food(db, 'Qzcheese, mozzarella, nonfat'); add_food(db, 'Qzcheese, mozzarella, whole milk'); db.commit()
    assert names(h, 'qzegg white')[0] == 'Qzegg, white, raw, fresh'
    assert names(h, 'qzcoco')[0] == 'Qzcoco, kernel, fresh'
    assert names(h, 'qzcheese mozzarella')[0] == 'Qzcheese, mozzarella, whole milk'


def test_a_cooking_word_that_was_typed_must_be_in_the_name():
    _, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzspud, raw'); add_food(db, 'Qzspud, boiled, fat added'); add_food(db, 'Qzspud, cooked, boiled, without skin'); db.commit()
    assert names(h, 'qzspud boiled')[0] == 'Qzspud, cooked, boiled, without skin'
    assert names(h, 'qzspud')[0] == 'Qzspud, raw'                          # nothing about cooking typed: the food as bought


def test_names_written_the_other_way_round_and_plurals_match():
    _, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzmilk, whole'); add_food(db, 'Qzwhole qzmilk (cup)'); add_food(db, 'Qzpista nuts, dry roasted'); db.commit()
    assert names(h, 'whole qzmilk')[0] == 'Qzmilk, whole'
    assert names(h, 'qzpistas')[0] == 'Qzpista nuts, dry roasted'


def test_local_names_whole_or_word_by_word_reach_the_basic_food():
    _, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzspinach, raw'); add_food(db, 'Qzpalak qzpaneer', aliases=['qzpalak qzpaneer']); add_food(db, 'Qzoats, cooked')
        db.add(models.SearchSynonym(term='qzpalak', canonical='qzspinach')); db.add(models.SearchSynonym(term='qzoatmeal', canonical='qzoats')); db.commit()
    assert names(h, 'qzpalak')[0] == 'Qzspinach, raw'
    body = search(h, 'cooked qzoatmeal').json()
    assert body['matched_term'] == 'cooked qzoats' and body['results'][0]['name'] == 'Qzoats, cooked'


def test_favourites_still_come_first():
    user_id, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzrice, raw'); favourite = add_food(db, 'Qzrice, cooked, with salt')
        db.add(models.FoodFavorite(user_id=user_id, food_key=favourite, snapshot={'name': 'Qzrice, cooked, with salt'})); db.commit()
    assert names(h, 'qzrice')[0] == 'Qzrice, cooked, with salt'


def test_the_shared_order_is_cached_but_each_persons_favourites_still_come_first(monkeypatch):
    """Phase I: a search is ranked once and kept for a while; favourites and recent foods are applied per person on top."""
    from services import food_rank
    monkeypatch.setenv('FOOD_SEARCH_CACHE_SECONDS', '60'); food_rank.clear_cache()
    first_id, h1 = account(); second_id, h2 = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzlentil, raw'); cooked = add_food(db, 'Qzlentil, cooked, boiled'); db.commit()
    assert names(h1, 'qzlentil')[0] == 'Qzlentil, raw'
    with database.SessionLocal() as db:
        db.add(models.FoodFavorite(user_id=second_id, food_key=cooked, snapshot={'name': 'Qzlentil, cooked, boiled'}))
        add_food(db, 'Qzlentil'); db.commit()                                       # a new catalog food, after the order was cached
    assert names(h2, 'qzlentil')[0] == 'Qzlentil, cooked, boiled'                  # cached order, this person's favourite on top
    assert names(h1, 'qzlentil')[0] == 'Qzlentil, raw'                              # the other person's order is unchanged
    assert 'Qzlentil' not in names(h1, 'qzlentil')                                  # the new food appears when the entry expires...
    food_rank.clear_cache()
    assert 'Qzlentil' in names(h1, 'qzlentil')                                      # ...or is cleared
    food_rank.clear_cache()


def test_the_cache_is_off_in_tests_unless_asked_for(monkeypatch):
    from services import food_rank
    monkeypatch.delenv('FOOD_SEARCH_CACHE_SECONDS', raising=False)
    assert food_rank.cache_seconds() == 0
    monkeypatch.setenv('APP_ENV', 'production')
    assert food_rank.cache_seconds() == 600


def test_rice_and_pulses_mean_the_cooked_food_unless_raw_is_asked_for():
    """'rice' is a plate of cooked rice (~130 kcal/100 g), not the raw grain (~350): a 3x error on the most logged food."""
    _, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Rice, raw, qzmilled'); add_food(db, 'Rice, qzparboiled'); add_food(db, 'Rice, cooked, qzplain'); db.commit()
    ours = lambda q: [n for n in names(h, q) if 'qz' in n]   # the real catalog's rice may also be here
    assert ours('rice')[0] == 'Rice, cooked, qzplain'
    assert ours('raw rice')[0] == 'Rice, raw, qzmilled'


def test_whole_ripe_and_no_oil_mean_what_people_expect():
    _, h = account()
    with database.SessionLocal() as db:
        add_food(db, 'Qzegg, quial, whole'); add_food(db, 'Qzegg, poultry, yolk'); add_food(db, 'Qzegg, poultry, whole')
        add_food(db, 'Qzmango, green, raw'); add_food(db, 'Qzmango, ripe, kesar')
        add_food(db, 'Qzroti / chapati (no oil)', aliases=['qzroti']); add_food(db, 'Qzbajra qzroti'); db.commit()
    assert names(h, 'qzegg')[0] == 'Qzegg, poultry, whole'
    assert names(h, 'qzmango')[0] == 'Qzmango, ripe, kesar'
    assert names(h, 'qzroti')[0] == 'Qzroti / chapati (no oil)'


def test_a_plain_vegetable_from_a_restaurant_comes_after_the_plain_one_but_restaurant_dishes_do_not():
    _, h = account()
    with database.SessionLocal() as db:
        veg = [add_food(db, 'Qzpeas, cooked, from restaurant'), add_food(db, 'Qzpeas, fresh, cooked, no added fat')]
        dish = [add_food(db, 'Qzpilaf, from restaurant'), add_food(db, 'Qzpilaf, no added fat')]
        for food_id in veg: db.get(models.Food, food_id).category = 'Other starchy vegetables'
        for food_id in dish: db.get(models.Food, food_id).category = 'Rice mixed dishes'
        db.commit()
    assert names(h, 'qzpeas')[0] == 'Qzpeas, fresh, cooked, no added fat'
    assert names(h, 'qzpeas restaurant')[0] == 'Qzpeas, cooked, from restaurant'   # asked for
    assert names(h, 'qzpilaf')[0] == 'Qzpilaf, from restaurant'                     # a dish: left as it ranks by name
