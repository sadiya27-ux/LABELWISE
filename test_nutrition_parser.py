from app.services.nutrition_service import NutritionService

service = NutritionService()

text = """
Energy (kcal) 463 143 7%
Carbohydrate (g) 72.9 22.6
Total Sugars (g) 17.8 5.5
Added Sugars (g) 17.0 5.3
Protein (g) 77 2.4
Total Fat (g) 17.1 5.3
Saturated Fat (g) 8.0 2.5
Trans Fat (g) 0.1 0.0
Sodium (mg) 355 110
"""

nutrition = service.extract_nutrition(text)

print("EXTRACTED:", nutrition)
print("VALIDATION:", service.validate_nutrition(nutrition))
