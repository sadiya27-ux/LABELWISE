import sqlite3

db = sqlite3.connect("instance/food_analyzer.db")

descriptions = {
456: "Watermelon is the fruit of Citrullus lanatus, a widely cultivated plant. Its juicy flesh is consumed fresh and used in juices, beverages, desserts and other food preparations. This record does not establish a specific cultivar or processing form.",

457: "Water chestnut commonly refers to the edible corm of Trapa natans and related Trapa species. It is consumed cooked or processed into flour and used in snacks, desserts and traditional food preparations. This record does not establish the exact botanical species or processing form.",

458: "Watermelon seeds are obtained from the fruit of Citrullus lanatus. They may be consumed roasted or processed into snacks, seed mixtures and other food products. This record does not establish whether the seeds are shelled, roasted or otherwise processed.",

459: "Wheatgrass refers to the young shoots of wheat plants, commonly Triticum aestivum. It is used fresh or processed into powders, extracts and juice preparations. This record does not establish the specific growing stage, processing method or composition.",

460: "Ajwain, also known as carom seeds, refers to the dried fruits of Trachyspermum ammi. It has a characteristic aromatic flavour and is widely used as a spice in Indian food preparations, bakery products and seasoning mixtures. This record does not establish a specific processing form.",

461: "Allspice is the dried unripe fruit of Pimenta dioica, an evergreen tree native to the Caribbean and Central America. Its flavour resembles a combination of several familiar spices. It is used in seasonings, baked products, sauces and spice blends.",

462: "Aniseed refers to the dried fruits of Pimpinella anisum, an aromatic plant belonging to the Apiaceae family. It has a characteristic sweet, licorice-like flavour and is used in confectionery, bakery products, beverages and spice mixtures.",

463: "Asafoetida is an aromatic gum resin obtained from the roots of certain Ferula species. It is used as a spice and flavouring ingredient, particularly in Indian cuisine. Commercial preparations may contain additional ingredients such as flour or starch. This record does not establish the exact formulation.",

464: "Athimathuram is the common South Indian name for licorice, generally associated with Glycyrrhiza glabra. Its roots are used in traditional preparations and as a source of sweet-tasting compounds. This record does not establish the specific plant part, preparation method or concentration.",

465: "Basil refers to aromatic plants belonging to the genus Ocimum, including sweet basil (Ocimum basilicum). Its leaves are used fresh or dried in sauces, seasonings, salads, beverages and other food preparations. This record does not establish the exact species or cultivar.",

466: "Bay leaf refers to aromatic leaves used as a culinary spice, commonly obtained from Laurus nobilis or other plants sold under the same common name. It is used in soups, curries, sauces and seasoning preparations. This record does not establish the exact botanical species.",

467: "Bhut Jolokia, also known as ghost pepper, is a highly pungent chilli variety associated with Capsicum chinense and related hybrids. It is used fresh, dried or processed into chilli powders, sauces and flavouring preparations. This record does not establish the specific cultivar or capsaicin concentration.",

468: "Black salt is a traditional mineral salt preparation used in South Asian cuisine. It is commonly characterised by its distinctive sulphurous aroma and flavour. Its composition may vary according to the source and processing method. This record does not establish its exact mineral composition or formulation.",

469: "Black cardamom refers to the dried aromatic fruits of Amomum subulatum. It is used as a spice in curries, rice dishes, spice blends and other savoury preparations. This record does not establish a specific grade or processing form.",

470: "Black cumin is a common name applied to more than one spice, including Nigella sativa and Bunium persicum. These seeds are used in regional cuisines and seasoning preparations. This record does not establish the exact botanical species or processing form.",

471: "Black pepper is the dried fruit of Piper nigrum, a climbing plant cultivated in tropical regions. It is used whole, crushed or ground as a seasoning and flavouring ingredient in numerous food preparations. This record does not establish a specific grade or processing form.",

472: "Chakala is a common ingredient name whose precise botanical identity and food composition are not established by the available record. Its identity should be verified against the original ingredient source before assigning a definitive botanical description or food application.",

473: "Chhareela, commonly known as stone flower or kalpasi in some Indian culinary traditions, is generally associated with edible aromatic lichens such as Parmotrema or related genera. It is used as a spice in certain regional preparations. The exact species should be verified for this record.",

474: "Chilli refers to the fruits of plants belonging to the genus Capsicum, particularly Capsicum annuum and related species. Chillies are used fresh, dried, powdered, pickled or processed into sauces and seasoning products. This record does not establish a specific variety or pungency level.",

475: "Chilli extract is a concentrated preparation obtained from chilli fruits belonging to the genus Capsicum. It may contain capsaicinoids and other naturally occurring chilli compounds and is used in certain sauces, seasonings and food flavouring applications. This record does not establish the extraction method or concentration.",

476: "Chives are aromatic edible plants belonging to the genus Allium, particularly Allium schoenoprasum. Their slender green leaves are used fresh or dried in salads, soups, sauces, garnishes and seasoning preparations. This record does not establish a specific cultivar or processing form.",

477: "Cinnamon is an aromatic spice obtained from the inner bark of trees belonging to the genus Cinnamomum. It is used in sweet and savoury foods, beverages, bakery products and spice blends. This record does not establish the exact botanical species or processing form.",

478: "Citharathai, also known as lesser galangal in some South Indian culinary traditions, is commonly associated with Alpinia officinarum. Its rhizome is used as an aromatic ingredient in traditional food and herbal preparations. This record does not establish the exact botanical identity or processing form.",

479: "Clove is the dried unopened flower bud of Syzygium aromaticum, an evergreen tree. It has a strong aromatic flavour and is used in spice blends, bakery products, beverages, confectionery and savoury preparations. This record does not establish a specific grade or processing form.",

480: "Coriander is obtained from Coriandrum sativum, an aromatic plant whose leaves and dried fruits are widely used as culinary ingredients. The leaves are used fresh, while the dried fruits are used whole or ground as a spice. This record does not establish which plant part is intended."
}

try:
    cursor = db.cursor()

    existing = {
        row[0] for row in cursor.execute(
            "SELECT ingredient_id FROM ingredients WHERE ingredient_id BETWEEN 456 AND 480"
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
