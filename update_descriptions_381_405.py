import sqlite3

db = sqlite3.connect("instance/food_analyzer.db")

descriptions = {
381: "Lemon is the fruit of Citrus limon, a citrus species known for its acidic juice and aromatic peel. It is widely used in beverages, food preparations, sauces, preserves and flavouring products. This record does not establish a specific cultivar or processing form.",

382: "Leek is an edible vegetable belonging to the Allium genus, commonly identified as Allium ampeloprasum. Its white base and green leaves are used in soups, salads, sauces and cooked vegetable preparations. This record does not establish a specific cultivar or processing form.",

383: "Lime refers to small citrus fruits belonging to species such as Citrus aurantiifolia and Citrus latifolia. Their acidic juice and aromatic peel are used in beverages, marinades, sauces, preserves and flavouring preparations. This record does not establish a specific lime species or processing form.",

384: "Lotus seeds are obtained from the lotus plant, Nelumbo nucifera. They are consumed roasted, cooked or processed into snacks, sweets and traditional food preparations. This record does not establish whether the seeds are fresh, dried, roasted or otherwise processed.",

385: "Litchi, also known as lychee, is the edible fruit of Litchi chinensis, a tropical and subtropical tree. Its sweet, aromatic pulp is consumed fresh and used in juices, canned fruit, desserts and other processed food products. This record does not establish a specific cultivar or processing form.",

386: "Mashaparni is a traditional Ayurvedic botanical name commonly associated with Teramnus labialis. It is used in certain traditional herbal preparations. This record does not establish the exact botanical identity, plant part, preparation method or composition of the ingredient.",

387: "Mango is the edible fruit of Mangifera indica, a tropical tree widely cultivated in India and other regions. It is consumed fresh and used in juices, purees, concentrates, pickles, preserves and desserts. This record does not establish a specific cultivar or processing form.",

388: "Mudgaparni is a traditional Ayurvedic botanical name commonly associated with Vigna trilobata, also known as Phaseolus trilobus in older botanical references. It is used in certain traditional herbal preparations. This record does not establish the exact botanical identity, plant part or preparation method.",

389: "Moringa refers to plants belonging to the genus Moringa, particularly Moringa oleifera. Its leaves, pods and seeds are used in food preparations, while dried leaf powders and extracts are also used in formulated products. This record does not establish the specific plant part or processing form.",

390: "Mulberry is the edible fruit of trees belonging to the genus Morus. The fruits are consumed fresh or processed into juices, jams, syrups, preserves and other food products. This record does not establish a specific Morus species, cultivar or processing form.",

391: "Mushroom refers to the edible fruiting bodies of various fungi cultivated or collected for food use. Mushrooms are used fresh, dried, canned or processed in soups, sauces, snacks and other food preparations. This record does not establish a specific fungal species or processing form.",

392: "Musli is a common name used for several medicinal plant species, particularly Chlorophytum borivilianum, commonly known as Safed Musli. Its roots are used in traditional herbal preparations and certain formulated products. This record does not establish the exact species, plant part or preparation method.",

393: "Musta is a botanical ingredient commonly associated with Cyperus rotundus, a perennial plant also known as nutgrass. Its underground tubers and rhizomes are used in traditional Ayurvedic preparations. This record does not establish the specific plant part, processing method or composition.",

394: "Nannari is a traditional Indian botanical ingredient associated with Hemidesmus indicus, commonly known as Indian sarsaparilla. Its roots are used in traditional beverages, syrups and herbal preparations. This record does not establish the specific preparation method, composition or concentration.",

395: "Neem is a botanical ingredient obtained from Azadirachta indica, a tree native to the Indian subcontinent. Different plant parts, including leaves, bark and seeds, have traditional applications. This record does not establish the specific plant part, preparation method or intended food application.",

396: "Nata de coco is a gel-like food product produced through bacterial fermentation of coconut water. It consists primarily of bacterial cellulose and is commonly used in desserts, beverages and fruit-based preparations. This record does not establish the specific fermentation conditions or final product formulation.",

397: "Nut is a general food ingredient term referring to edible seeds or fruits commonly used as nuts in food products. Nuts may be consumed whole, roasted, chopped or incorporated into confectionery, bakery products and snacks. Certain tree nuts are recognised food allergens, but this record does not identify a specific nut species.",

398: "Nut paste is a processed food ingredient prepared by grinding nuts into a smooth or semi-smooth paste. It is used in confectionery, bakery products, spreads, sauces and other food formulations. The allergen profile depends on the nut species used. This record does not establish the specific nut, additional ingredients or processing method.",

399: "Okra, commonly known as lady's finger, is the edible immature fruit of Abelmoschus esculentus. It is widely used in Indian and other cuisines in curries, vegetable preparations, soups and pickles. This record does not establish a specific cultivar or processing form.",

400: "Onion is the edible bulb of Allium cepa, a widely cultivated vegetable. It is used fresh, cooked, dried or processed as an ingredient in sauces, seasonings, soups and numerous food preparations. This record does not establish a specific variety or processing form.",

401: "Orange is the edible citrus fruit of trees belonging to the genus Citrus, particularly Citrus sinensis. It is consumed fresh and used in juices, concentrates, marmalades, desserts and flavouring preparations. This record does not establish a specific cultivar or processing form.",

402: "Orange juice is a liquid food product obtained by extracting juice from oranges. It may be consumed directly or processed into concentrates, beverages and other food preparations. Commercial products may undergo filtration, pasteurisation or concentration. This record does not establish the processing method or formulation.",

403: "Papaya is the edible fruit of Carica papaya, a tropical plant cultivated in many regions. It is consumed fresh and used in juices, purees, dried fruit products and other food preparations. This record does not establish the fruit's maturity stage, cultivar or processing form.",

404: "Passion fruit is the edible fruit of plants belonging to the genus Passiflora, particularly Passiflora edulis. Its aromatic pulp and seeds are used in juices, beverages, desserts, purees and flavouring preparations. This record does not establish a specific species or processing form.",

405: "Peach is the edible fruit of Prunus persica, a tree cultivated in temperate and subtropical regions. It is consumed fresh and used in canned fruit, juices, jams, desserts and other processed food products. This record does not establish a specific cultivar or processing form."
}

try:
    cursor = db.cursor()

    existing = {
        row[0] for row in cursor.execute(
            "SELECT ingredient_id FROM ingredients WHERE ingredient_id BETWEEN 381 AND 405"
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

    print(f"\nSUCCESS: {cursor.rowcount if False else len(descriptions)} descriptions updated.")

    for ingredient_id in descriptions:
        row = cursor.execute(
            "SELECT ingredient_name FROM ingredients WHERE ingredient_id = ?",
            (ingredient_id,)
        ).fetchone()
        print(f"{ingredient_id} | {row[0]} | UPDATED")

except Exception as e:
    db.rollback()
    print("ERROR:", e)

finally:
    db.close()
