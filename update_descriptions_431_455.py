import sqlite3

db = sqlite3.connect("instance/food_analyzer.db")

descriptions = {
431: "Shankhapushpi is a traditional Ayurvedic botanical name associated with several plants, commonly including Convolvulus pluricaulis. It is used in traditional herbal preparations. This record does not establish the exact botanical species, plant part or preparation method.",

432: "Shati is a botanical ingredient commonly associated with Hedychium spicatum, a plant belonging to the ginger family. Its rhizomes are used in traditional Ayurvedic and regional herbal preparations. This record does not establish the specific preparation method, composition or concentration.",

433: "Spinach is an edible leafy vegetable commonly identified as Spinacia oleracea. Its leaves are consumed fresh or cooked and used in salads, soups, curries, purees and processed food preparations. This record does not establish a specific cultivar or processing form.",

434: "Soy refers to the seeds of Glycine max, commonly known as soybean. Soy is used in numerous food products, including soy milk, tofu, soy flour, protein concentrates, oils and fermented preparations. Soy is a recognised major food allergen. This record does not establish a specific soy product or processing form.",

435: "Stinging nettle is a herbaceous plant commonly identified as Urtica dioica. Its leaves and other plant parts are used in certain traditional preparations and food applications, including herbal infusions and cooked vegetable dishes. This record does not establish the specific plant part or processing form.",

436: "Strawberry is the edible aggregate fruit of plants belonging to the genus Fragaria, particularly Fragaria × ananassa. It is consumed fresh and used in juices, jams, purees, desserts and other processed fruit products. This record does not establish a specific cultivar or processing form.",

437: "Sunflower seeds are obtained from the flower heads of Helianthus annuus. They are consumed raw or roasted and used in snacks, bakery products, cereals, seed mixes and oil production. This record does not establish whether the seeds are shelled, roasted or otherwise processed.",

438: "Supari, commonly known as areca nut, is the seed of Areca catechu, a tropical palm. It is traditionally used in certain regional preparations and products. This record does not establish the specific processing method or formulation. Areca nut is not equivalent to a conventional edible tree nut.",

439: "Sweet potato is the edible storage root of Ipomoea batatas. It is consumed boiled, baked, roasted or processed into flour, starch, snacks and other food products. This record does not establish a specific cultivar or processing form.",

440: "Tamarind, commonly known as imli, is the fruit of Tamarindus indica, a tropical tree. Its sour pulp is used in chutneys, sauces, beverages, seasonings, concentrates and other food preparations. This record does not establish a specific processing form or formulation.",

441: "Tangerine is a citrus fruit belonging to the mandarin group, generally classified under Citrus reticulata and related hybrids. It is consumed fresh and used in juices, concentrates, preserves and flavouring preparations. This record does not establish a specific cultivar or hybrid.",

442: "Tapioca is a starch-based ingredient obtained from the storage roots of cassava (Manihot esculenta). It is used as a thickener and in products such as pearls, puddings, snacks and other food preparations. This record does not establish the specific processing form or formulation.",

443: "Tea is a beverage ingredient obtained from the leaves and buds of Camellia sinensis. Different processing methods produce black, green, white and other tea varieties. Tea is consumed as an infusion and used in extracts and flavouring preparations. This record does not establish a specific tea variety or processing form.",

444: "Tomato is the edible fruit of Solanum lycopersicum, a widely cultivated plant. It is consumed fresh and used in sauces, purees, juices, pastes, soups and numerous cooked food preparations. This record does not establish a specific cultivar or processing form.",

445: "Tulsi, commonly known as holy basil, is a botanical ingredient associated with Ocimum tenuiflorum, also known as Ocimum sanctum. Its leaves are used in traditional preparations, herbal infusions and certain food applications. This record does not establish the specific plant part or processing method.",

446: "Truffle refers to an edible underground fruiting body of certain fungi, particularly species belonging to the genus Tuber. Truffles are used as flavouring ingredients in sauces, oils, seasonings and gourmet food preparations. This record does not establish a specific fungal species or processing form.",

447: "Triphala powder is a traditional Ayurvedic herbal preparation made from a combination of three fruits: Amalaki (Phyllanthus emblica), Bibhitaki (Terminalia bellirica) and Haritaki (Terminalia chebula). The fruits are generally dried and processed into powder. This record does not establish the exact formulation or proportions.",

448: "Turnip is the edible root of Brassica rapa subsp. rapa, a vegetable cultivated in temperate and subtropical regions. It is consumed raw, cooked, pickled or processed and used in soups, curries and other food preparations. This record does not establish a specific cultivar or processing form.",

449: "Utpala is a traditional botanical name commonly associated with blue water lilies, particularly plants belonging to the genus Nymphaea. Certain plant parts are used in traditional Ayurvedic preparations. This record does not establish the exact species, plant part or preparation method.",

450: "Vallarai is the common Indian name for Centella asiatica, a creeping herb also known as Indian pennywort or gotu kola. Its leaves are used in regional food preparations, chutneys, salads and traditional herbal preparations. This record does not establish a specific preparation method.",

451: "Vasa is a traditional Ayurvedic botanical ingredient commonly associated with Justicia adhatoda, also known as Adhatoda vasica. Its leaves and other plant parts are used in traditional herbal formulations. This record does not establish the specific plant part, preparation method or composition.",

452: "Vamsha is a traditional Ayurvedic botanical name associated with bamboo species, particularly Bambusa bambos. Different bamboo parts and preparations have traditional applications, while certain bamboo shoots are also used as food. This record does not establish the exact species, plant part or processing form.",

453: "Vegetable juice is a liquid food product obtained by extracting or processing edible vegetables. It may be prepared from a single vegetable or a mixture and used directly as a beverage or as an ingredient in soups, sauces and other food preparations. This record does not establish the vegetable composition or formulation.",

454: "Vijaysar is a botanical ingredient obtained from Pterocarpus marsupium, a tree also known as Indian kino tree. Its wood and other plant materials are used in certain traditional Ayurvedic preparations. This record does not establish the specific plant part, preparation method or composition.",

455: "Walnut refers to the edible seed of trees belonging to the genus Juglans, particularly Juglans regia. It is consumed raw or roasted and used in bakery products, confectionery, desserts, oils and other food preparations. Walnut is a recognised tree nut allergen. This record does not establish a specific species or processing form."
}

try:
    cursor = db.cursor()

    existing = {
        row[0] for row in cursor.execute(
            "SELECT ingredient_id FROM ingredients WHERE ingredient_id BETWEEN 431 AND 455"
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
