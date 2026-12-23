import sqlite3

DB_PATH = "instance/food_analyzer.db"

descriptions = {
    556: """Safflower oil is an edible vegetable oil extracted from the seeds of Carthamus tinctorius. It is used in cooking, frying, salad dressings and food manufacturing. Its fatty acid composition varies according to the safflower variety.""",

    557: """Sal fat is a vegetable fat obtained from the seeds of the sal tree, Shorea robusta. It is a relatively firm fat used in certain food and confectionery applications. Its composition and suitability depend on processing and food-grade specifications.""",

    558: """Shea butter is a fat extracted from the kernels of the shea tree, Vitellaria paradoxa. It is used in some confectionery and fat-based food formulations. Its composition and food-grade suitability depend on refining and processing.""",

    559: """Soy oil, also known as soybean oil, is an edible vegetable oil extracted from soybean seeds (Glycine max). It is used in cooking, frying, salad dressings and processed foods. Soy is a recognised food allergen, although refining can affect residual protein levels.""",

    560: """Sunflower oil is an edible vegetable oil extracted from sunflower seeds (Helianthus annuus). It is used in cooking, frying, dressings and food manufacturing. Its fatty acid composition depends on the sunflower variety and processing method.""",

    561: """Vegetable fat is a general term for fats obtained from plant sources such as palm, coconut, shea or other oil-bearing plants. It is used to provide texture, structure and richness in food products. The exact source and composition are not identified by this name alone.""",

    562: """Aspartame is a low-calorie artificial sweetener used to provide sweetness in foods and beverages. It is identified as INS 951 and is composed of amino acid-derived components. Its permitted uses and conditions depend on applicable food regulations.""",

    563: """Butterscotch is a flavour profile traditionally associated with cooked sugar and butter, producing a sweet, caramel-like taste. Butterscotch ingredients or flavouring preparations may contain sugars, dairy components and flavouring substances. The exact formulation varies by product.""",

    564: """Dextrose is a simple sugar chemically identical to D-glucose. It is commonly produced from starch and used as a sweetener, bulking agent, fermentation substrate and ingredient in bakery products, confectionery and beverages.""",

    565: """Erythritol is a sugar alcohol (polyol) used as a low-calorie bulk sweetener. It occurs naturally in small quantities in some foods and is also produced commercially through fermentation. It is used in sugar-reduced foods and beverages.""",

    566: """Fructose is a naturally occurring simple sugar found in fruits, honey and some vegetables. It is used as a sweetening ingredient in beverages, confectionery and other food products. It may also be supplied as a purified ingredient or syrup.""",

    567: """Glucose syrup is a purified carbohydrate syrup produced by the partial hydrolysis of starch. It contains glucose and other glucose-based carbohydrates and is used as a sweetener, bulking agent, texture modifier and crystallisation-control ingredient in foods.""",

    568: """Honey is a natural sweet substance produced by honeybees from plant nectar or other plant secretions. It consists mainly of sugars, with smaller amounts of water and naturally occurring minor components. It is used as a sweetener and flavouring ingredient.""",

    569: """Isomalt is a sugar alcohol (polyol) derived from sucrose and used as a bulk sweetener. It is identified as INS 953 and is commonly used in sugar-free confectionery and other reduced-sugar food products.""",

    570: """Invert sugar is a mixture of glucose and fructose produced by the hydrolysis of sucrose. It is used as a sweetener and helps control crystallisation and moisture in confectionery, bakery products, syrups and other foods.""",

    571: """Maltitol is a sugar alcohol (polyol) commonly produced from maltose derived from starch. It is used as a bulk sweetener and sugar substitute in confectionery, bakery products and sugar-reduced foods. It is identified as INS 965.""",

    572: """Monk fruit refers to the fruit of Siraitia grosvenorii, also known as Luo Han Guo. Extracts of the fruit contain mogrosides, which provide intense sweetness. Monk fruit extracts are used as sweetening ingredients in certain foods and beverages.""",

    573: """Molasses is a thick syrup remaining after sugar crystals are separated during sugar production. It contains varying amounts of sugars, water, minerals and other naturally occurring compounds. It is used as a sweetener, colouring and flavouring ingredient.""",

    574: """Palm sugar is a sweetener produced from the sap of certain palm species, which is concentrated through heating. It is used in traditional sweets, beverages, sauces and other foods. Its colour, flavour and composition vary by palm source and processing.""",

    575: """Stevia refers to sweetening ingredients obtained from the leaves of Stevia rebaudiana. Steviol glycosides are the compounds responsible for its intense sweetness and are used as sweeteners in certain foods and beverages. Permitted forms and uses depend on applicable regulations.""",

    576: """Sucralose is a high-intensity artificial sweetener produced by chemically modifying sucrose. It is identified as INS 955 and is used in reduced-sugar foods and beverages. Its permitted applications and maximum levels depend on applicable food regulations.""",

    577: """Thaumatin is a high-intensity sweet-tasting protein obtained from the fruit of Thaumatococcus daniellii. It is identified as INS 957 and is used as a sweetener and flavour modifier in certain food products. Its permitted uses depend on applicable regulations.""",

    578: """Xylitol is a sugar alcohol (polyol) used as a sweetener in sugar-free confectionery, chewing gum and other reduced-sugar foods. It occurs naturally in small quantities in some plants and can also be produced commercially from plant-derived materials.""",

    579: """Barley is a cereal grain obtained from Hordeum vulgare. It is used in foods such as breads, soups, malt products and beverages. Barley contains gluten proteins and is relevant to people who must avoid gluten-containing cereals.""",

    580: """Basmati rice is a long-grain aromatic rice traditionally cultivated in parts of the Indian subcontinent. It is used in rice dishes and other food preparations. It is naturally gluten-free when uncontaminated, and its characteristics vary by variety and processing."""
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
