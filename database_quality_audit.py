import sqlite3

conn = sqlite3.connect("instance/food_analyzer.db")
conn.row_factory = sqlite3.Row
cur = conn.cursor()

print("\n========== DATABASE QUALITY AUDIT ==========")

checks = {
    "Total ingredients": "SELECT COUNT(*) FROM ingredients",
    "Missing descriptions": """
        SELECT COUNT(*) FROM ingredients
        WHERE description IS NULL OR TRIM(description) = ''
    """,
    "Missing food purpose": """
        SELECT COUNT(*) FROM ingredients
        WHERE food_purpose IS NULL OR TRIM(food_purpose) = ''
    """,
    "Missing additive codes": """
        SELECT COUNT(*) FROM ingredients
        WHERE additive_code IS NULL OR TRIM(additive_code) = ''
    """,
    "Missing health concerns": """
        SELECT COUNT(*) FROM ingredients
        WHERE health_concerns IS NULL OR TRIM(health_concerns) = ''
    """,
    "Missing regulatory information": """
        SELECT COUNT(*) FROM ingredients
        WHERE regulatory_information IS NULL OR TRIM(regulatory_information) = ''
    """,
    "Missing risk classification": """
        SELECT COUNT(*) FROM ingredients
        WHERE risk_id IS NULL
    """
}

for label, query in checks.items():
    result = cur.execute(query).fetchone()[0]
    print(f"{label}: {result}")

print("\n========== DUPLICATE INGREDIENT NAMES ==========")

duplicates = cur.execute("""
    SELECT LOWER(TRIM(ingredient_name)) AS normalized_name,
           COUNT(*) AS total
    FROM ingredients
    GROUP BY normalized_name
    HAVING COUNT(*) > 1
    ORDER BY total DESC
""").fetchall()

if duplicates:
    for row in duplicates:
        print(f"{row['normalized_name']} | {row['total']} records")
else:
    print("No duplicate names found.")

print("\n========== RISK DISTRIBUTION ==========")

for row in cur.execute("""
    SELECT r.risk_name, COUNT(i.ingredient_id)
    FROM ingredients i
    LEFT JOIN risk_levels r ON i.risk_id = r.risk_id
    GROUP BY i.risk_id
    ORDER BY i.risk_id
"""):
    print(row[0], "|", row[1])

print("\n========== AUDIT COMPLETE ==========")

conn.close()
