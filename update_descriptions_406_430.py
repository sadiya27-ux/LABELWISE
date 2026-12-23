import sqlite3

db = sqlite3.connect("instance/food_analyzer.db")

descriptions = {
406: "Pecan is the edible nut of Carya illinoinensis, a tree native to North America. It is consumed raw or roasted and used in bakery products, confectionery, desserts and nut-based preparations. Pecan is a recognised tree nut allergen. This record does not establish a specific variety or processing form.",

407: "Peas are the edible seeds of plants belonging to Pisum sativum. They are consumed fresh, dried, frozen or processed and used in soups, snacks, curries, purees and other food preparations. This record does not establish a specific variety or processing form.",

408: "Phyllanthus niruri is a small herbaceous plant used in traditional herbal preparations. Different plant parts may be processed into powders, extracts and other botanical preparations. This record does not establish the exact plant material, preparation method, composition or intended food application.",

409: "Pineapple is the edible fruit of Ananas comosus, a tropical plant. It is consumed fresh and used in juices, concentrates, canned fruit, preserves, desserts and other processed food products. This record does not establish a specific cultivar or processing form.",

410: "Pistachio is the edible seed of Pistacia vera, a tree cultivated in several regions. It is consumed raw or roasted and used in confectionery, bakery products, desserts, spreads and other food preparations. Pistachio is a recognised tree nut allergen. This record does not establish a specific variety or processing form.",

411: "Plum is the edible fruit of trees belonging to the genus Prunus. It is consumed fresh and used in juices, jams, preserves, dried fruit products and desserts. This record does not establish a specific species, cultivar or processing form.",

412: "Pomegranate is the fruit of Punica granatum, a small tree or shrub cultivated in many regions. Its edible seeds and surrounding juicy pulp are consumed fresh and used in juices, concentrates, syrups and other food preparations. This record does not establish a specific cultivar or processing form.",

413: "Pomelo is the large citrus fruit of Citrus maxima, also known as Citrus grandis. Its edible flesh is consumed fresh and used in juices, salads, preserves and other food preparations. This record does not establish a specific cultivar or processing form.",

414: "Potato is the edible tuber of Solanum tuberosum, a widely cultivated crop. It is used in boiled, baked, fried and processed food products, including snacks, flour and starch preparations. This record does not establish a specific cultivar or processing form.",

415: "Prishniparni is a traditional Ayurvedic botanical name commonly associated with Uraria picta. Different plant parts are used in traditional herbal formulations. This record does not establish the exact botanical identity, plant part, preparation method or composition.",

416: "Pueraria tuberosa, commonly known as Indian kudzu or Vidarikand, is a climbing plant whose tuberous roots are used in traditional Ayurvedic preparations. The roots may be processed into powders and other botanical preparations. This record does not establish the specific preparation, composition or concentration.",

417: "Punarnava is a botanical ingredient commonly associated with Boerhavia diffusa, a plant used in traditional Ayurvedic preparations. Its roots and other plant parts may be incorporated into herbal formulations. This record does not establish the specific plant part, preparation method or composition.",

418: "Pumpkin refers to edible fruits of certain varieties of Cucurbita, including Cucurbita moschata and Cucurbita maxima. Its flesh is used in soups, curries, purees, baked products and other food preparations. This record does not establish a specific species, cultivar or processing form.",

419: "Pushkara is a traditional Ayurvedic botanical name commonly associated with Inula racemosa, also known as Pushkarmool. Its roots are used in certain traditional herbal preparations. This record does not establish the specific plant material, preparation method, composition or intended food application.",

420: "Pumpkin seeds are the edible seeds obtained from fruits belonging to the genus Cucurbita. They are consumed raw, roasted or processed and used in snacks, bakery products, cereals and seed-based preparations. This record does not establish a specific pumpkin species or processing form.",

421: "Raisins are dried grapes obtained from varieties of Vitis vinifera and related cultivated grapes. They are used in bakery products, confectionery, cereals, snacks and other food preparations. This record does not establish the grape variety, drying method or presence of added ingredients.",

422: "Raspberries are edible aggregate fruits belonging to the genus Rubus, particularly Rubus idaeus. They are consumed fresh and used in juices, purees, jams, desserts and other processed fruit products. This record does not establish a specific species, cultivar or processing form.",

423: "Radish is the edible root of Raphanus sativus, a vegetable cultivated in many regions. It is consumed raw, cooked, pickled or processed and used in salads, curries and other food preparations. This record does not establish a specific variety or processing form.",

424: "Red currant is the edible berry of Ribes rubrum, a deciduous shrub. Its fruits are used in juices, jams, jellies, sauces, desserts and other processed food preparations. This record does not establish a specific cultivar or processing form.",

425: "Rose refers to flowering plants belonging to the genus Rosa. Certain rose petals and derived preparations are used in food applications, including beverages, syrups, preserves, confectionery and flavouring products. This record does not establish the exact species, plant part or preparation method.",

426: "Seaweed refers to marine algae belonging to different groups, including red, brown and green algae. Certain species are used as food ingredients, thickening agents, stabilisers and sources of hydrocolloids such as agar, alginate and carrageenan. This record does not establish a specific species or processing form.",

427: "Shalaparni is a traditional Ayurvedic botanical name commonly associated with Desmodium gangeticum. Its plant parts are used in certain traditional herbal formulations. This record does not establish the exact botanical identity, plant part, preparation method or composition.",

428: "Sesbania refers to plants belonging to the genus Sesbania, including Sesbania grandiflora, commonly known as agathi or vegetable hummingbird. Its flowers, leaves and young pods are used in certain regional food preparations. This record does not establish a specific species or plant part.",

429: "Shatavari is a botanical ingredient commonly associated with Asparagus racemosus, a climbing plant used in traditional Ayurvedic preparations. Its roots are commonly processed into powders and other herbal preparations. This record does not establish the specific preparation method, composition or concentration.",

430: "Shyonaka is a traditional Ayurvedic botanical name commonly associated with Oroxylum indicum, a tree also known as Indian trumpet tree. Its roots and other plant parts are used in traditional herbal formulations. This record does not establish the specific plant part, preparation method or composition."
}

try:
    cursor = db.cursor()

    existing = {
        row[0] for row in cursor.execute(
            "SELECT ingredient_id FROM ingredients WHERE ingredient_id BETWEEN 406 AND 430"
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
