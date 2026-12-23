import sqlite3

DB_PATH = "instance/food_analyzer.db"

descriptions = {
    606: """Rice is the edible grain of Oryza sativa and is a major cereal food worldwide. It is consumed as whole grains, flour, flakes and other processed forms. Rice is naturally gluten-free when uncontaminated.""",

    607: """Rye is a cereal grain obtained from Secale cereale. It is used in bread, flour, cereals and other food products. Rye contains gluten-related proteins and is not suitable for people who must avoid gluten.""",

    608: """Sago is a starch traditionally extracted from the pith of certain palm species. Commercial products may also use other starch sources, such as tapioca. It is used in puddings, desserts, snacks and other food preparations. The exact source depends on the product.""",

    609: """Semolina is a coarse flour generally produced by milling durum wheat. It is used in pasta, couscous, porridge, bakery products and traditional dishes. Conventional wheat semolina contains gluten.""",

    610: """Sorghum is a cereal grain obtained from Sorghum bicolor. It is used whole or milled into flour for porridge, flatbreads, snacks and other foods. Sorghum is naturally gluten-free when uncontaminated.""",

    611: """Spelt is an ancient cultivated wheat type, generally identified as Triticum spelta. Its grain is used in flour, bread, pasta and other cereal products. Spelt contains gluten and is not suitable for people who must avoid gluten.""",

    612: """Toasted flakes are cereal or grain flakes that have undergone a heat-treatment process to develop texture, flavour and crispness. They may be produced from corn, rice, wheat, oats or other grains. The exact cereal source must be confirmed from the product formulation.""",

    613: """Urad dal, also known as black gram, is the edible seed of Vigna mungo. It is commonly consumed whole, split or dehulled and used in dals, batters, snacks and traditional dishes. It provides plant protein and dietary fibre.""",

    614: """Vegetable protein is a general term for protein obtained from plant sources such as soy, peas, wheat, pulses or other crops. It is used to increase protein content and provide texture in food products. The exact source and processing method are not established by this name alone.""",

    615: """Vermicelli is a thin, strand-shaped pasta or noodle product. It may be made from wheat, rice or other starch-based ingredients and is used in soups, desserts and savoury dishes. Its cereal source and allergen profile depend on the formulation.""",

    616: """A wafer is a thin, crisp baked food product commonly made from flour, water and other ingredients. Wafers are used in confectionery, biscuits, ice cream products and layered snacks. Formulations may include wheat, milk, soy, eggs or other ingredients.""",

    617: """Wheat is a cereal grain belonging to the Triticum genus. It is widely used in flour, bread, pasta, bakery products and processed foods. Wheat contains gluten proteins and is a recognised food allergen.""",

    618: """Whole wheat flour, commonly called atta, is produced by milling the whole wheat grain, including its bran, germ and endosperm. It is used in chapatis, breads and other baked foods. It contains gluten proteins.""",

    619: """Barramundi, also known as Asian sea bass, is a fish species identified as Lates calcarifer. It is consumed as a food fish and supplied fresh, frozen or processed. Fish is a recognised food allergen.""",

    620: """Basa is a freshwater catfish commonly identified as Pangasius bocourti. It is commercially used as a food fish and sold fresh, frozen or as fillets. Fish is a recognised food allergen.""",

    621: """Buffalo meat is meat obtained from domestic water buffalo (Bubalus bubalis). It is consumed fresh or processed and used in various meat-based food preparations. Its composition depends on the animal and the cut of meat.""",

    622: """Chicken is meat obtained from domestic chickens (Gallus gallus domesticus). It is widely used in fresh, frozen and processed food products, including cooked dishes, soups and meat preparations. Product composition depends on processing and added ingredients.""",

    623: """Egg refers to the edible egg of birds, most commonly the domestic chicken. It is used as a food ingredient for its nutritional content, binding, emulsifying, foaming and setting properties. Egg is a recognised food allergen.""",

    624: """Goat meat is meat obtained from domestic goats (Capra hircus). It is used in fresh, frozen and processed meat products and various cooked food preparations. Its nutritional composition varies according to the cut and processing method.""",

    625: """Soy protein is a protein-rich ingredient obtained from soybeans (Glycine max). It may be supplied as soy protein concentrate, isolate or other processed forms and is used in meat alternatives, beverages and protein-enriched foods. Soy is a recognised food allergen.""",

    626: """TVP stands for textured vegetable protein. It is commonly produced from defatted soy flour or other plant protein sources through extrusion processing to create a fibrous, meat-like texture. Its exact source should be checked because soy and other proteins may be used.""",

    627: """Turkey is meat obtained from domestic turkeys (Meleagris gallopavo). It is consumed fresh, frozen or processed and used in cooked dishes, deli products and other meat preparations. Its composition depends on the cut and processing method.""",

    628: """Fish refers to edible aquatic animals used as food, including freshwater and marine species. It may be supplied fresh, frozen, dried, canned or processed. Fish is a recognised food allergen, and the exact species should be identified where possible."""
}

conn = sqlite3.connect(DB_PATH)

try:
    cursor = conn.cursor()

    for ingredient_id in descriptions:
        row = cursor.execute(
            "SELECT ingredient_name FROM ingredients WHERE ingredient_id = ?",
            (ingredient_id,)
        ).fetchone()

        if row is None:
            raise ValueError(f"Ingredient ID {ingredient_id} not found.")

    cursor.execute("BEGIN")

    for ingredient_id, description in descriptions.items():
        cursor.execute(
            "UPDATE ingredients SET description = ? WHERE ingredient_id = ?",
            (description, ingredient_id)
        )

    conn.commit()

    print(f"SUCCESS: {len(descriptions)} descriptions updated.")

    for ingredient_id in descriptions:
        name = cursor.execute(
            "SELECT ingredient_name FROM ingredients WHERE ingredient_id = ?",
            (ingredient_id,)
        ).fetchone()[0]
        print(f"{ingredient_id} | {name} | UPDATED")

except Exception:
    conn.rollback()
    raise

finally:
    conn.close()
