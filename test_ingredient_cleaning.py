
from app.services.ingredient_analyzer import clean_ingredient_text

sample = " Milk, SUGAR, Cocoa Powder, Soy Lecithin "

result = clean_ingredient_text(sample)

print("Original Ingredients:", sample)
print("Cleaned Ingredients:", result)


