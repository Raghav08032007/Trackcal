"""Phase 6 test set: 100 restaurant and fast-food dishes as people type them, with the calories per 100 g measured in the
lab by USDA (FoodData Central SR Legacy and FNDDS restaurant items). A dish passes when the first search result is within
±20 % of that value. Run by tests/test_restaurant_accuracy.py once USDA is imported (scripts/import_usda.py)."""

# (what a person types, USDA kcal per 100 g)
DISHES = [
    # McDonald's
    ("big mac", 257), ("mcdonalds cheeseburger", 263), ("mcdonalds hamburger", 264), ("chicken mcnuggets", 302), ("filet o fish", 282),
    ("mcchicken", 273), ("quarter pounder with cheese", 258), ("egg mcmuffin", 228), ("sausage mcmuffin", 333), ("mcdonalds french fries", 323),
    ("mcdonalds hash brown", 271), ("mcdonalds hotcakes", 228), ("mcflurry oreo", 165), ("hot fudge sundae", 186), ("mcdonalds double cheeseburger", 282),
    # KFC
    ("kfc original recipe chicken breast", 231), ("kfc extra crispy thigh", 309), ("kfc original recipe drumstick", 239), ("kfc popcorn chicken", 351),
    ("kfc chicken strips", 274), ("kfc coleslaw", 144), ("kfc biscuit", 358), ("kfc extra crispy wing", 337),
    # Burger King
    ("whopper", 233), ("whopper with cheese", 250), ("double whopper", 252), ("burger king fries", 280), ("burger king onion rings", 417),
    ("burger king chicken sandwich", 286), ("burger king cheeseburger", 286), ("burger king hash brown rounds", 302),
    # Wendy's
    ("wendys chicken nuggets", 326), ("wendys frosty", 132), ("wendys french fries", 301), ("wendys jr hamburger", 243), ("wendys classic single with cheese", 221),
    # Subway
    ("subway tuna sub", 221), ("subway turkey breast sub", 147), ("subway sweet onion chicken teriyaki", 170), ("subway meatball marinara", 219),
    ("subway blt", 205), ("subway club", 146), ("subway roast beef sub", 155),
    # Taco Bell
    ("taco bell bean burrito", 209), ("taco bell nachos supreme", 223), ("taco bell soft taco beef", 206), ("taco bell original taco", 229),
    ("taco bell taco salad", 170), ("taco bell burrito supreme chicken", 179),
    # Pizza
    ("dominos cheese pizza hand tossed", 257), ("dominos pepperoni pizza thin crust", 328), ("pizza hut cheese pizza pan", 280), ("pizza hut pepperoni pizza", 291),
    ("pizza hut stuffed crust cheese pizza", 274), ("pizza hut super supreme pizza", 248), ("dominos cheese pizza deep dish", 265), ("pizza hut breadstick", 343),
    # Popeyes
    ("popeyes chicken breast", 274), ("popeyes chicken strips", 271), ("popeyes biscuit", 401), ("popeyes coleslaw", 161),
    # Chinese restaurant
    ("general tso chicken", 295), ("orange chicken", 262), ("sesame chicken", 293), ("kung pao chicken", 129), ("sweet and sour chicken", 250),
    ("chinese fried rice without meat", 174), ("egg roll", 250), ("chicken chow mein", 85), ("vegetable lo mein", 121), ("lemon chicken", 252),
    # Italian restaurant
    ("lasagna with meat", 185), ("spaghetti with meat sauce", 121), ("chicken parmesan", 204), ("cheese ravioli with marinara", 154), ("spaghetti and meatballs", 170),
    # Mexican and Latin restaurant
    ("cheese quesadilla", 368), ("cheese enchilada", 273), ("refried beans restaurant", 156), ("spanish rice", 185), ("beef empanada", 335),
    ("cheese pupusa", 256), ("pork tamale", 174), ("arepa", 219), ("rice and black beans", 151), ("chicken quesadilla", 294),
    # Family restaurant
    ("mozzarella sticks", 325), ("fried shrimp", 308), ("chicken tenders", 302), ("kids macaroni and cheese", 151), ("fried fish fillet", 219),
    # Generic fast food
    ("fast food cheeseburger", 270), ("fast food fried chicken breast", 230), ("bean burrito", 206), ("nachos with cheese", 343), ("onion rings", 411),
    ("french fries fast food", 312), ("fish sandwich with tartar sauce", 257), ("grilled chicken sandwich", 182), ("caramel sundae", 196),
]
assert len(DISHES) == 100, len(DISHES)
