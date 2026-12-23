import sqlite3

DB_PATH = "instance/food_analyzer.db"

descriptions = {
    531: """Cocoa butter equivalent (CBE) is a vegetable fat formulated to have physical and functional properties similar to cocoa butter. It is used in chocolate and confectionery applications. Its composition and permitted use depend on the specific formulation and applicable food regulations.""",

    532: """Corn oil is an edible vegetable oil obtained from the germ of maize (Zea mays). It is used in cooking, frying, salad dressings and food manufacturing. Its fatty acid composition depends on the source and processing method.""",

    533: """Cottonseed oil is an edible vegetable oil extracted from the seeds of cotton plants. After suitable refining, it is used in cooking, frying and food processing. Its quality and composition depend on processing and refining.""",

    534: """Evening primrose oil is a plant oil extracted from the seeds of Oenothera species, particularly Oenothera biennis. It contains linoleic acid and gamma-linolenic acid. Its use in foods or formulated products depends on the intended application and applicable requirements.""",

    535: """Fatty acids are organic compounds that form important components of fats and oils. They may occur naturally or be used as food ingredients and processing aids. Their properties and functions vary according to chain length, structure and degree of saturation.""",

    536: """Flaxseed oil, also called linseed oil, is extracted from the seeds of Linum usitatissimum. It is rich in alpha-linolenic acid, an omega-3 fatty acid. Its food applications depend on quality, processing and storage conditions.""",

    537: """Fractionated fat is a fat separated into fractions with different melting and crystallisation properties. Fractionation is used to modify the texture and functionality of fats for applications such as confectionery, bakery products and food formulations. The source fat is not specified by this name alone.""",

    538: """Ghee is clarified butterfat produced by removing most of the water and milk solids from butter. It is used as a cooking fat and flavouring ingredient in many food preparations. It is derived from milk and may contain milk proteins in trace amounts depending on processing.""",

    539: """Groundnut oil, also known as peanut oil, is an edible oil extracted from groundnut (Arachis hypogaea) seeds. It is used for cooking, frying and food manufacturing. Groundnut is a recognised food allergen; refining can affect residual protein levels.""",

    540: """Hydrogenated palm oil is palm oil that has undergone hydrogenation to modify its melting properties and firmness. It may be used in bakery fats, confectionery and other formulated foods. Its fatty acid composition depends on the degree of hydrogenation.""",

    541: """Hydrogenated vegetable fat is vegetable oil or fat processed with hydrogen to change its physical properties, such as firmness and melting behaviour. It may be used in bakery products, confectionery and food preparations. The source oil and degree of hydrogenation are not specified by this name alone.""",

    542: """Interesterified vegetable fat is produced by rearranging fatty acids among triglyceride molecules in vegetable fats or oils. This process modifies melting behaviour, texture and functionality without necessarily changing the overall fatty acid composition. It is used in bakery and confectionery fat formulations.""",

    543: """Kokum fat is a vegetable fat obtained from the seeds of the kokum fruit, Garcinia indica. It is relatively firm at room temperature and may be used in confectionery, fat blends and other food applications. Its composition depends on processing.""",

    544: """MCT refers to medium-chain triglycerides, fats containing mainly medium-chain fatty acids. They are commonly produced from coconut or palm kernel oil and used in specialised food formulations, beverages and nutritional products. The exact fatty acid composition varies by product.""",

    545: """Mango kernel fat is a vegetable fat extracted from the kernel inside the mango seed. It contains a mixture of fatty acids and may be used in confectionery and other fat-based food formulations. Its composition and suitability depend on processing and product specifications.""",

    546: """Margarine is a spreadable fat-based food product generally made from vegetable oils or fats, water and other permitted ingredients. It may contain emulsifiers, flavourings, salt and vitamins. Its exact composition varies by formulation and product type.""",

    547: """Mustard oil is an edible or culinary oil obtained from mustard seeds of Brassica species. It is used in regional cooking and food preparations. Its fatty acid composition and permitted food uses depend on the mustard species, processing and applicable regulations.""",

    548: """Olive oil is an edible oil obtained from the fruit of the olive tree, Olea europaea. It is used in cooking, dressings, sauces and food manufacturing. Its flavour, composition and quality depend on the olive variety and extraction and refining methods.""",

    549: """Omega-3 refers to a group of polyunsaturated fatty acids, including alpha-linolenic acid (ALA), EPA and DHA. They occur in sources such as flaxseed, certain algae and fish oils. The specific omega-3 type and source are not established by this general ingredient name.""",

    550: """Palm stearin is the higher-melting solid fraction obtained through fractionation of palm oil. It is used in bakery fats, shortenings, margarine and other food formulations to provide firmness and modify texture.""",

    551: """Palm kernel oil is an edible oil extracted from the kernel of the oil palm fruit. It contains a relatively high proportion of saturated fatty acids, particularly lauric acid. It is used in confectionery, bakery products and other food formulations.""",

    552: """Palmolein is the liquid fraction obtained through fractionation of palm oil. It is commonly used as a cooking and frying oil and in food manufacturing. Its composition and physical properties depend on the fractionation process.""",

    553: """Palm oil is an edible vegetable oil obtained from the fleshy mesocarp of the oil palm fruit, Elaeis guineensis. It is used in cooking, frying, bakery products and processed foods. It differs from palm kernel oil, which comes from the seed kernel.""",

    554: """Rapeseed oil is an edible vegetable oil extracted from the seeds of rapeseed plants in the Brassica genus. Food-grade varieties, including canola oil, are used in cooking and food manufacturing. Composition varies by variety and processing method.""",

    555: """Rice bran oil is an edible vegetable oil extracted from the outer bran layers and germ of rice grains. It is used in cooking, frying and food manufacturing. It contains a mixture of fatty acids and naturally occurring minor components."""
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
