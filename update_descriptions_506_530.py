import sqlite3

DB_PATH = "instance/food_analyzer.db"

descriptions = {
    506: """Parsley is a leafy herb from the Apiaceae family, commonly used fresh or dried to add flavour and aroma to foods. It is used in sauces, seasonings, garnishes and prepared food products.""",

    507: """Paprika is a red-coloured spice made from dried and ground Capsicum peppers. It is used to provide colour, flavour and varying levels of mild heat in seasonings, sauces and other food products.""",

    508: """Peepramul is a regional or trade name whose exact botanical identity cannot be confirmed from the ingredient name alone. Its source, composition and intended food use should be verified before assigning a specific botanical description.""",

    509: """Pepper generally refers to the dried fruits of Piper nigrum, commonly known as black pepper. It is used as a spice to provide pungency and flavour in seasonings, sauces and prepared foods. The exact form may vary.""",

    510: """Pippali, also known as long pepper, is the dried fruit of Piper longum. It is an aromatic spice traditionally used in South Asian food and herbal preparations. Its specific form and intended application should be confirmed.""",

    511: """Poppy seeds are small edible seeds obtained from the opium poppy plant, Papaver somniferum. They are used in bakery products, confectionery, fillings and regional dishes for their texture and mild nutty flavour.""",

    512: """Rosemary is an aromatic herb from the Salvia rosmarinus plant, commonly used fresh, dried or as an extract. It provides a distinctive herbal flavour in seasonings, marinades, sauces and prepared foods.""",

    513: """Sadhakuppai is a regional name commonly associated with dill (Anethum graveolens). Dill leaves and seeds are used as herbs or spices in food preparations. The exact plant part and form should be confirmed for this ingredient record.""",

    514: """Saffron is a spice obtained from the dried stigmas of Crocus sativus flowers. It is valued for its distinctive aroma, flavour and golden-yellow colouring and is used in rice dishes, desserts and other foods.""",

    515: """Sesame refers to the edible seeds of Sesamum indicum. The seeds are used whole, roasted, ground or pressed for oil in bakery products, confectionery, sauces and other foods. Sesame is a recognised food allergen.""",

    516: """Soup powder is a dry food preparation intended to make or flavour soup when mixed with water or another liquid. Its ingredients may include salt, starches, vegetables, spices, flavourings and other components; the exact formulation varies by product.""",

    517: """Spice extract is a concentrated preparation obtained from one or more spices using suitable extraction methods. It is used to provide flavour, aroma or colour in food products. The specific source spices and extraction process are not established by this general name.""",

    518: """Soy sauce powder is a dried form of soy sauce or a soy-sauce-based seasoning preparation. It is used to provide savoury, salty and characteristic fermented-soy flavour in seasonings, snacks and prepared foods. Formulations may contain soy, wheat or other ingredients.""",

    519: """Star anise is the star-shaped dried fruit of Illicium verum. It has a strong, sweet, licorice-like aroma and is used as a spice in beverages, baked goods, sauces and savoury dishes.""",

    520: """Stone flower is a common Indian name for certain edible lichen preparations, often associated with Parmotrema species. It is used as an aromatic spice in some regional cuisines. The exact species and identity should be confirmed for this record.""",

    521: """Thyme is an aromatic herb from plants in the Thymus genus. Its fresh or dried leaves are used to flavour soups, sauces, seasonings, marinades and other prepared foods.""",

    522: """Turmeric is the rhizome of Curcuma longa, used fresh, dried or ground as a spice. It provides characteristic flavour and yellow colour in foods and contains naturally occurring curcuminoid compounds.""",

    523: """Vanilla is a flavouring obtained from the cured pods of Vanilla orchid species or from other permitted flavouring preparations. It is widely used in desserts, bakery products, confectionery and beverages. The source and preparation method may vary.""",

    524: """Veg Lichen is an unclear ingredient name that may refer to a lichen-derived material or a vegetable-based ingredient. Its exact identity, source and composition cannot be established from this name alone and should be verified with supplier documentation.""",

    525: """Vinegar is a liquid produced through the fermentation of suitable carbohydrate-containing materials, resulting in acetic acid. It is used as an acidulant, flavouring and preservative ingredient in sauces, pickles, dressings and other foods.""",

    526: """White pepper is produced from the ripened fruits of Piper nigrum after removal of the outer fruit layer. It provides a characteristic pepper flavour and is used in sauces, soups, seasonings and prepared foods.""",

    527: """Algal oil is an oil obtained from selected microalgae. It can provide fatty acids, including omega-3 fatty acids such as DHA, depending on the algal source and processing method. It is used in certain foods and nutritional formulations.""",

    528: """Butterfat is the fat component of milk, separated or concentrated from dairy products. It contributes richness, flavour and texture to foods such as bakery products, confectionery, dairy preparations and desserts. It is derived from milk.""",

    529: """Cholesterol is a sterol naturally present in animal-derived foods and tissues. It may occur as a component of certain food ingredients rather than being an independent food additive. Its presence and function depend on the source and formulation.""",

    530: """Coconut oil is an edible oil extracted from the kernel or meat of mature coconuts (Cocos nucifera). It is used for cooking, frying and food formulation. Its composition is characterised by a high proportion of saturated fatty acids."""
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
