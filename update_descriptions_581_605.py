import sqlite3

DB_PATH = "instance/food_analyzer.db"

descriptions = {
    581: """Bengal gram, commonly known as chana dal, consists of split and dehulled seeds of desi chickpea (Cicer arietinum). It is widely used in Indian cooking, snacks, flour preparations and traditional dishes. It is a source of plant protein and dietary fibre.""",

    582: """Black rice is a pigmented variety of rice with a dark outer bran layer containing naturally occurring anthocyanin compounds. It is used in traditional dishes, desserts and other food preparations. It is naturally gluten-free when uncontaminated.""",

    583: """Brown rice is whole-grain rice from which the inedible outer husk has been removed while the bran and germ layers remain. It contains carbohydrates, dietary fibre and other nutrients and is used in a wide range of food preparations.""",

    584: """Buckwheat is the seed of Fagopyrum species and is classified as a pseudocereal rather than a true cereal grain. It is used in flour, noodles and other foods. It is naturally gluten-free when uncontaminated.""",

    585: """Chickpea is the edible seed of Cicer arietinum, also known as gram or garbanzo bean. It is used whole, split or ground into flour in curries, snacks, bakery products and other foods. It is a source of plant protein and dietary fibre.""",

    586: """Chirva, also commonly spelled chivda or chiura in some regions, may refer to flattened rice (poha) or a snack preparation made using it. The exact ingredient form should be confirmed because the name can vary regionally.""",

    587: """Fortified wheat flour is wheat flour to which specified vitamins and minerals have been added to improve its micronutrient content. The nutrients and their quantities depend on the fortification standard and product formulation. Wheat flour contains gluten.""",

    588: """Gluten is a group of storage proteins naturally present in wheat and related cereals such as barley and rye. It contributes elasticity and structure to dough and is used in certain food formulations. It is relevant to people with coeliac disease or gluten-related disorders.""",

    589: """Glutinous rice flour is flour produced by milling glutinous or sticky rice varieties. Despite its name, it does not contain gluten proteins. It is used in chewy desserts, dumplings and other food preparations and is naturally gluten-free when uncontaminated.""",

    590: """Green gram, also known as mung bean or moong dal, is the seed of Vigna radiata. It is consumed whole, split, sprouted or ground into flour and used in soups, curries, snacks and other foods. It provides plant protein and dietary fibre.""",

    591: """Horsegram is the edible seed of Macrotyloma uniflorum, a legume commonly cultivated and consumed in parts of South Asia. It is used in curries, soups, sprouts and flour preparations and provides plant protein and dietary fibre.""",

    592: """Idli rava is a coarse rice-based ingredient commonly prepared from rice and used to make idli and other steamed foods. Its particle size and rice variety may vary by manufacturer. It is naturally gluten-free when uncontaminated.""",

    593: """Khorasan wheat is an ancient wheat type generally associated with Triticum turgidum subsp. turanicum. Its grains are used in whole-grain foods, flour and pasta. It contains gluten and is not suitable for people who must avoid gluten.""",

    594: """Legumes are the edible seeds or other food parts of plants in the Fabaceae family. Common food legumes include beans, peas, lentils and chickpeas. They are widely used as sources of plant protein, carbohydrates and dietary fibre.""",

    595: """Lentils are edible seeds of plants in the Lens genus, commonly consumed whole or split. They are used in soups, curries, salads and other foods and provide plant protein, carbohydrates, dietary fibre and various micronutrients.""",

    596: """Lupin refers to the seeds of plants in the Lupinus genus, which are used in some foods as whole seeds, flour or protein ingredients. Lupin is a recognised food allergen and may cause allergic reactions in susceptible individuals.""",

    597: """Macaroni is a type of pasta generally made from durum wheat semolina or wheat flour and water. It is shaped into short tubes and used in cooked dishes, soups, salads and baked preparations. Conventional wheat macaroni contains gluten.""",

    598: """Maida is a finely milled, refined wheat flour commonly used in South Asian cooking and food manufacturing. It is used in breads, biscuits, noodles, pastries and other products. It contains gluten proteins.""",

    599: """Moth bean, also known as matki, is the edible seed of Vigna aconitifolia. It is commonly consumed in parts of South Asia in curries, sprouts, snacks and flour preparations. It is a source of plant protein and dietary fibre.""",

    600: """Millet is a general name for several small-seeded cereal crops, including pearl millet, finger millet, foxtail millet and other species. Millets are used in porridges, flatbreads, snacks and flour products. Most are naturally gluten-free when uncontaminated.""",

    601: """Oat refers to the grain of Avena sativa, consumed as whole groats, flakes, flour or bran. It is used in breakfast cereals, bakery products and other foods. Oats may be contaminated with gluten-containing cereals during growing or processing unless specifically controlled.""",

    602: """Pea protein is a plant protein ingredient extracted from yellow peas, commonly Pisum sativum. It is used in protein-enriched foods, beverages, meat alternatives and nutritional formulations. Its composition depends on the extraction and processing method.""",

    603: """Pigeon pea, also known as toor dal or arhar dal, is the edible seed of Cajanus cajan. It is widely used in South Asian curries, soups and other dishes and provides plant protein, carbohydrates and dietary fibre.""",

    604: """Precooked pasta is pasta that has undergone partial or complete cooking before packaging or further processing. It is used in convenience meals, ready-to-eat products and food-service preparations. Its ingredients and cereal source depend on the product formulation.""",

    605: """Quinoa is the edible seed of Chenopodium quinoa, a pseudocereal native to the Andean region. It is used in salads, breakfast foods, flour products and other preparations. It is naturally gluten-free when uncontaminated and provides protein and dietary fibre."""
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
