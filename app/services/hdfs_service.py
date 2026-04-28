import json
from datetime import datetime
from flask import current_app
from hdfs import InsecureClient
from app.models.recipe import Recipe, RecipeIngredient, RecipeNutrition, RecipeTag
from app.extensions import db


class HDFSService:
    def __init__(self):
        self.client = None
    
    def _get_client(self):
        if self.client is None:
            host = current_app.config['HDFS_NAMENODE_HOST']
            port = current_app.config['HDFS_NAMENODE_PORT']
            user = current_app.config['HDFS_USER']
            hdfs_url = f'http://{host}:{port}'
            self.client = InsecureClient(hdfs_url, user=user)
        return self.client
    
    def _ensure_directory(self, path):
        client = self._get_client()
        if not client.status(path, strict=False):
            client.makedirs(path)
    
    def save_recipe_to_hdfs(self, recipe_id, recipe_data):
        base_path = current_app.config['HDFS_RECIPE_PATH']
        self._ensure_directory(base_path)
        
        hdfs_file_path = f'{base_path}/recipe_{recipe_id}.json'
        client = self._get_client()
        
        json_data = json.dumps(recipe_data, ensure_ascii=False, indent=2, default=str)
        
        with client.write(hdfs_file_path, encoding='utf-8') as writer:
            writer.write(json_data)
        
        return hdfs_file_path
    
    def load_recipe_from_hdfs(self, hdfs_path):
        client = self._get_client()
        
        if not client.status(hdfs_path, strict=False):
            return None
        
        with client.read(hdfs_path, encoding='utf-8') as reader:
            return json.loads(reader.read())
    
    def list_recipes_in_hdfs(self):
        base_path = current_app.config['HDFS_RECIPE_PATH']
        client = self._get_client()
        
        if not client.status(base_path, strict=False):
            return []
        
        return client.list(base_path)
    
    def save_user_preferences_batch(self, preferences_data):
        base_path = current_app.config['HDFS_USER_PREFERENCE_PATH']
        self._ensure_directory(base_path)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        hdfs_file_path = f'{base_path}/preferences_{timestamp}.json'
        
        client = self._get_client()
        json_data = json.dumps(preferences_data, ensure_ascii=False, indent=2, default=str)
        
        with client.write(hdfs_file_path, encoding='utf-8') as writer:
            writer.write(json_data)
        
        return hdfs_file_path
    
    def list_user_preference_files(self):
        base_path = current_app.config['HDFS_USER_PREFERENCE_PATH']
        client = self._get_client()
        
        if not client.status(base_path, strict=False):
            return []
        
        return client.list(base_path)
    
    def load_user_preferences_from_hdfs(self, hdfs_path):
        client = self._get_client()
        
        if not client.status(hdfs_path, strict=False):
            return None
        
        with client.read(hdfs_path, encoding='utf-8') as reader:
            return json.loads(reader.read())
    
    def delete_recipe_from_hdfs(self, hdfs_path):
        client = self._get_client()
        
        if client.status(hdfs_path, strict=False):
            client.delete(hdfs_path)
            return True
        return False
    
    def create_recipe(self, recipe_data):
        recipe = Recipe(
            name=recipe_data['name'],
            description=recipe_data.get('description'),
            cuisine_type=recipe_data.get('cuisine_type'),
            difficulty=recipe_data.get('difficulty'),
            cooking_time=recipe_data.get('cooking_time'),
            servings=recipe_data.get('servings'),
            image_url=recipe_data.get('image_url')
        )
        db.session.add(recipe)
        db.session.flush()
        
        hdfs_path = self.save_recipe_to_hdfs(recipe.id, recipe_data)
        recipe.hdfs_path = hdfs_path
        
        if 'ingredients' in recipe_data:
            for ing_data in recipe_data['ingredients']:
                ingredient = RecipeIngredient(
                    recipe_id=recipe.id,
                    ingredient_name=ing_data['name'],
                    quantity=ing_data.get('quantity'),
                    unit=ing_data.get('unit'),
                    category=ing_data.get('category')
                )
                db.session.add(ingredient)
        
        if 'nutrition' in recipe_data:
            nut_data = recipe_data['nutrition']
            nutrition = RecipeNutrition(
                recipe_id=recipe.id,
                calories=nut_data.get('calories'),
                protein=nut_data.get('protein'),
                fat=nut_data.get('fat'),
                carbohydrates=nut_data.get('carbohydrates'),
                fiber=nut_data.get('fiber'),
                sugar=nut_data.get('sugar'),
                sodium=nut_data.get('sodium'),
                cholesterol=nut_data.get('cholesterol')
            )
            db.session.add(nutrition)
        
        if 'tags' in recipe_data:
            for tag_name in recipe_data['tags']:
                tag = RecipeTag(
                    recipe_id=recipe.id,
                    tag_name=tag_name,
                    tag_type='user'
                )
                db.session.add(tag)
        
        db.session.commit()
        return recipe


hdfs_service = HDFSService()
