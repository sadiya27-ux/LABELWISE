import sqlite3

db = sqlite3.connect("instance/food_analyzer.db")

descriptions = {
481: "Cumin extract is a concentrated preparation obtained from the seeds of Cuminum cyminum. It contains characteristic aromatic compounds and is used in seasonings, sauces, spice preparations and food flavouring applications. This record does not establish the extraction method or concentration.",

482: "Curry leaves are the aromatic leaves of Murraya koenigii, a plant widely used in South Asian cuisine. They are used fresh, dried or processed in curries, seasoning mixtures, chutneys and other food preparations. This record does not establish a specific processing form.",

483: "Cumin, commonly known as jeera, is the dried fruit of Cuminum cyminum. It is used whole or ground as a spice in curries, sauces, bakery products, seasoning mixtures and traditional food preparations. This record does not establish a specific grade or processing form.",

484: "Curry mix is a blended seasoning preparation containing different spices and herbs. Its composition may include ingredients such as coriander, cumin, turmeric, chilli, fenugreek and other flavouring materials. The exact formulation varies between products. This record does not establish the specific ingredients or proportions.",

485: "Fennel is the dried fruit of Foeniculum vulgare, an aromatic plant belonging to the Apiaceae family. It is used whole or ground in spice blends, bakery products, confectionery, beverages and traditional food preparations. This record does not establish a specific variety or processing form.",

486: "Fenugreek refers to the seeds or leaves of Trigonella foenum-graecum. Both plant parts are used in food preparations, with the seeds commonly used as a spice and the leaves as a vegetable or seasoning. This record does not establish the specific plant part or processing form.",

487: "Garlic is the edible bulb of Allium sativum, a widely cultivated plant. It is used fresh, dried, powdered or processed in sauces, seasonings, curries, marinades and numerous food preparations. This record does not establish a specific variety or processing form.",

488: "Ginger is the rhizome of Zingiber officinale, an aromatic plant cultivated in tropical and subtropical regions. It is used fresh, dried, powdered, preserved or processed in beverages, bakery products, sauces, spice blends and other food preparations.",

489: "Green cardamom, commonly known as elaichi, refers to the dried aromatic fruits of Elettaria cardamomum. It is used in beverages, confectionery, bakery products, desserts and spice blends. This record does not establish a specific grade or processing form.",

490: "Herbs is a general term referring to aromatic leaves and other plant parts used in food preparation for flavouring and seasoning. Herbs may be used fresh, dried or processed into powders and extracts. This record does not identify a particular botanical species or formulation.",

491: "Hops are the dried flower cones of Humulus lupulus, a climbing plant. They are primarily used in brewing for their characteristic bitterness and aroma and may also be used in certain flavouring preparations. This record does not establish the specific hop variety or processing form.",

492: "Kalonji, also known as Nigella seeds or black seeds, refers to the seeds of Nigella sativa. They are used as a spice in breads, pickles, curries, seasoning mixtures and other regional food preparations. This record does not establish a specific grade or processing form.",

493: "Khus, commonly known as vetiver, is a botanical ingredient associated with Chrysopogon zizanioides, formerly classified as Vetiveria zizanioides. Its roots are used in traditional aromatic preparations and certain beverages and flavouring applications. This record does not establish the specific preparation or composition.",

494: "Lemongrass refers to aromatic grasses belonging to the genus Cymbopogon, particularly Cymbopogon citratus. Its leaves and stalks are used in beverages, herbal infusions, soups, sauces and flavouring preparations. This record does not establish the exact species or processing form.",

495: "Long pepper is the dried fruit of Piper longum, a climbing plant used as a spice in traditional South Asian cuisine. It is used whole or ground in spice blends, seasoning preparations and certain traditional formulations. This record does not establish a specific grade or processing form.",

496: "Liquorice, also known as licorice, is a botanical ingredient obtained from the roots of Glycyrrhiza species, particularly Glycyrrhiza glabra. Its naturally sweet-tasting compounds are used in confectionery, beverages and flavouring preparations. This record does not establish the exact species, preparation method or concentration.",

497: "Mace, commonly known as javitri, is the dried lacy covering surrounding the seed of Myristica fragrans, the nutmeg tree. It is used as an aromatic spice in confectionery, bakery products, sauces and seasoning mixtures. This record does not establish a specific grade or processing form.",

498: "Mint refers to aromatic plants belonging to the genus Mentha, including peppermint and spearmint. Their leaves are used fresh or dried in beverages, confectionery, sauces, chutneys and other food preparations. This record does not establish the exact botanical species or processing form.",

499: "Mint flavouring is a flavouring preparation intended to provide a characteristic mint-like aroma and taste to food products. It may contain natural mint extracts, essential oils or flavouring substances and other formulation ingredients. This record does not establish its exact composition or flavouring source.",

500: "Mirin is a traditional Japanese seasoning made from fermented rice-based ingredients. It is characterised by a mildly sweet flavour and is commonly used in sauces, marinades, glazes and cooked food preparations. Commercial varieties may differ in their alcohol content and formulation. This record does not establish a specific product type.",

501: "Mustard refers to the seeds of plants belonging to the genera Brassica and Sinapis, including brown, black and white mustard varieties. The seeds are used whole, ground or processed into pastes, sauces and seasoning preparations. Mustard is a recognised food allergen in several regulatory systems. This record does not establish a specific species or variety.",

502: "Niger seed is obtained from Guizotia abyssinica, an annual plant cultivated in parts of Africa and Asia. The seeds are used in traditional food preparations and are also processed to obtain edible oil. This record does not establish the specific processing form or intended application.",

503: "Nutmeg, commonly known as jaiphal, is the dried seed kernel of Myristica fragrans. It is used whole or ground as an aromatic spice in bakery products, confectionery, beverages, sauces and seasoning mixtures. This record does not establish a specific grade or processing form.",

504: "Oleoresin is a concentrated extract obtained from spices or other botanical materials using suitable extraction processes. It generally contains volatile and non-volatile components responsible for the characteristic flavour, aroma or colour of the source material. This record does not establish the botanical source, extraction method or composition.",

505: "Oregano refers to aromatic herbs commonly associated with Origanum vulgare and related species. Its leaves are used fresh or dried in sauces, seasonings, bakery products, pizza toppings and other food preparations. This record does not establish the exact species, cultivar or processing form."
}

try:
    cursor = db.cursor()

    existing = {
        row[0] for row in cursor.execute(
            "SELECT ingredient_id FROM ingredients WHERE ingredient_id BETWEEN 481 AND 505"
        )
    }

    missing = set(descriptions) - existing

    if missing:
        raise Exception(f"Missing ingredient IDs: {sorted(missing)}")

    for ingredient_id, description in descriptions.items():
        cursor.execute(
            "UPDATE ingredients SET description = ? WHERE ingredient_id = ?",
            (description, ingredient_id)
        )

    db.commit()

    print(f"\nSUCCESS: {len(descriptions)} descriptions updated.")

    for ingredient_id in descriptions:
        name = cursor.execute(
            "SELECT ingredient_name FROM ingredients WHERE ingredient_id = ?",
            (ingredient_id,)
        ).fetchone()[0]
        print(f"{ingredient_id} | {name} | UPDATED")

except Exception as e:
    db.rollback()
    print("ERROR:", e)

finally:
    db.close()
