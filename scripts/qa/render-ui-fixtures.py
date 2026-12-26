import io,sys,shutil,os
from pathlib import Path
from app import create_app
from app.extensions import db
from app.models import User,FoodProduct,ProductNutrition,DietaryProfile,Ingredient,IngredientAlias,Allergen,IngredientAllergen,AnalysisHistory,AnalysisDetail
out=Path(sys.argv[1] if len(sys.argv)>1 else '.qa/ui-fixtures')
out.mkdir(parents=True,exist_ok=True)
shutil.copytree(Path('app/static'),out/'static',dirs_exist_ok=True)
app=create_app(dict(TESTING=True,SECRET_KEY='synthetic-test-key',SQLALCHEMY_DATABASE_URI='sqlite:///:memory:',SQLALCHEMY_TRACK_MODIFICATIONS=False,WTF_CSRF_ENABLED=False,SKIP_DB_MIGRATIONS=True,MAIL_SUPPRESS_SEND=True))
C='https://labelwise.foodlabel-app.workers.dev';A='https://labelwise-console.foodlabel-app.workers.dev'
with app.app_context():
 db.create_all()
 u=User(name='Sample Customer',email='sample@example.com',role='user',email_verified=True)
 a=User(name='Sample Admin',email='admin@example.com',role='admin',email_verified=True)
 for user in [u,a]:user.set_password('FixturePass123!')
 db.session.add_all([u,a]);db.session.flush()
 i=Ingredient(ingredient_name='Example starch',description='Sample ingredient description',food_purpose='Thickening',data_status='starter')
 al=Allergen(allergen_name='Example allergen',description='Sample allergen description')
 db.session.add_all([i,al]);db.session.flush()
 alias=IngredientAlias(alias_name='Example starch alias',ingredient_id=i.ingredient_id)
 mapping=IngredientAllergen(ingredient_id=i.ingredient_id,allergen_id=al.allergen_id,relationship_type='direct')
 products=[FoodProduct(user_id=u.user_id,product_name='Sample cereal '+str(n),manufacturer='Example Foods',ingredients_text='Milk, Sugar, Cocoa' if n==1 else 'Wheat, Cocoa',source_type='user_uploaded') for n in [1,2]]
 profile=DietaryProfile(user_id=u.user_id,dietary_considerations='Sample preference',food_preferences='Plant based',excluded_ingredients='milk, peanut',consent_given=True)
 history=AnalysisHistory(user_id=u.user_id,input_method='image',original_input='Example label',ocr_extracted_text='Ingredients: Milk, Sugar.',declared_contains='Milk',declared_may_contain='Peanuts')
 db.session.add_all([alias,mapping,profile,history,*products]);db.session.flush()
 db.session.add(AnalysisDetail(analysis_id=history.analysis_id,ingredient_id=i.ingredient_id,entered_name='Example starch',identification_status='identified',result_explanation='Example assessment.'))
 db.session.add_all([ProductNutrition(product_id=p.product_id,basis='per_100g',energy_kcal=120,total_sugars_g=5,protein_g=3) for p in products])
 db.session.commit(); uid=u.user_id; aid=a.user_id; p1,p2=[p.product_id for p in products]; iid=i.ingredient_id;alid=al.allergen_id;aliasid=alias.alias_id;hid=history.analysis_id
cust=app.test_client(); admin=app.test_client()
for client,base,email in [(cust,C,'sample@example.com'),(admin,A,'admin@example.com')]:
 with app.app_context():
  r=client.post('/login',base_url=base,data={'email':email,'password':'FixturePass123!'})
  assert r.status_code==302, f'Fixture login: {r.status_code}'
def save(client,base,method,path,name,**kw):
 with app.app_context():
  r=getattr(client,method)(path,base_url=base,**kw)
  assert r.status_code==200, f'{name}: HTTP {r.status_code}'
  (out/(name+'.html')).write_bytes(r.data)
  print(name,r.status_code)
for path,name in [('/products/saved','populated-products'),('/analyzer/history','populated-history'),(f'/products/{p1}','product-detail'),('/products/compare','compare-select'),(f'/analyzer/history/{hid}','history-detail')]: save(cust,C,'get',path,name)
save(cust,C,'post','/products/compare','compare-result',data={'product_a':str(p1),'product_b':str(p2)})
for path,name in [('/admin/ingredients','populated-ingredients'),('/admin/aliases','populated-aliases'),('/admin/allergens','populated-allergens'),('/admin/ingredient-allergens','populated-mappings'),('/admin/ingredients/add','add-ingredient'),(f'/admin/ingredients/edit/{iid}','edit-ingredient'),('/admin/aliases/add','add-alias'),(f'/admin/aliases/edit/{aliasid}','edit-alias'),('/admin/allergens/add','add-allergen'),(f'/admin/allergens/edit/{alid}','edit-allergen'),('/admin/ingredient-allergens/add','add-mapping')]:save(admin,A,'get',path,name)
guest=app.test_client()
for base,path,name in [(C,'/','guest'),(C,'/login','login'),(C,'/register','register'),(C,'/forgot-password','forgot'),(C,'/reset-password','reset'),(C,'/privacy','public-privacy'),(C,'/terms','public-terms'),(A,'/login','admin-login')]:save(guest,base,'get',path,name)
for path,name in [('/','home'),('/analyzer/','scan'),('/analyzer/barcode','barcode'),('/products/','upload'),('/assistant','assistant'),('/profile','dietary'),('/settings','settings'),('/privacy','privacy'),('/terms','terms')]:save(cust,C,'get',path,name)
for path,name in [('/admin/','admin'),('/admin/?section=accounts','admin-accounts'),('/admin/?section=accounts&q=unknown','admin-empty-accounts'),('/admin/?section=catalog','admin-catalog'),('/admin/?section=quality','admin-quality'),('/admin/settings','admin-settings'),('/admin/settings?section=privacy','admin-privacy'),('/admin/settings?section=terms','admin-terms')]:save(admin,A,'get',path,name)
# Create a separate user with no saved products and no previous analyses.
with app.app_context():
 empty=User(name='Empty Sample',email='empty@example.com',role='user',email_verified=True)
 empty.set_password('FixturePass123!')
 db.session.add(empty);db.session.commit()
emp=app.test_client()
with app.app_context(): emp.post('/login',base_url=C,data={'email':'empty@example.com','password':'FixturePass123!'})
save(emp,C,'get','/products/saved','products')
save(emp,C,'get','/analyzer/history','history')
save(emp,C,'get','/products/saved?q=unknown','empty-search')
for path,name in [('/admin/ingredients','ingredients'),('/admin/aliases','aliases'),('/admin/allergens','allergens'),('/admin/ingredient-allergens','mappings')]:save(admin,A,'get',path,name)
