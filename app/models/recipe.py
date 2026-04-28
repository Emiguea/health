from datetime import datetime
from app.extensions import db


class Recipe(db.Model):
    __tablename__ = 'recipes'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    cuisine_type = db.Column(db.String(50))
    difficulty = db.Column(db.String(20))
    cooking_time = db.Column(db.Integer)
    servings = db.Column(db.Integer)
    image_url = db.Column(db.String(500))
    hdfs_path = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    ingredients = db.relationship('RecipeIngredient', backref='recipe', lazy='dynamic',
                                   cascade='all, delete-orphan')
    nutrition = db.relationship('RecipeNutrition', backref='recipe', uselist=False,
                                cascade='all, delete-orphan')
    recipe_tags = db.relationship('RecipeTag', backref='recipe', lazy='dynamic',
                                   cascade='all, delete-orphan')
    favorites = db.relationship('Favorite', backref='recipe', lazy='dynamic')
    feedbacks = db.relationship('Feedback', backref='recipe', lazy='dynamic')
    recommendations = db.relationship('RecommendationCache', backref='recipe', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'cuisine_type': self.cuisine_type,
            'difficulty': self.difficulty,
            'cooking_time': self.cooking_time,
            'servings': self.servings,
            'image_url': self.image_url,
            'hdfs_path': self.hdfs_path,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class RecipeIngredient(db.Model):
    __tablename__ = 'recipe_ingredients'
    
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    ingredient_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.String(50))
    unit = db.Column(db.String(20))
    category = db.Column(db.String(50))
    
    def to_dict(self):
        return {
            'id': self.id,
            'recipe_id': self.recipe_id,
            'ingredient_name': self.ingredient_name,
            'quantity': self.quantity,
            'unit': self.unit,
            'category': self.category
        }


class RecipeNutrition(db.Model):
    __tablename__ = 'recipe_nutrition'
    
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    calories = db.Column(db.Float)
    protein = db.Column(db.Float)
    fat = db.Column(db.Float)
    carbohydrates = db.Column(db.Float)
    fiber = db.Column(db.Float)
    sugar = db.Column(db.Float)
    sodium = db.Column(db.Float)
    cholesterol = db.Column(db.Float)
    
    __table_args__ = (db.UniqueConstraint('recipe_id'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'recipe_id': self.recipe_id,
            'calories': self.calories,
            'protein': self.protein,
            'fat': self.fat,
            'carbohydrates': self.carbohydrates,
            'fiber': self.fiber,
            'sugar': self.sugar,
            'sodium': self.sodium,
            'cholesterol': self.cholesterol
        }


class RecipeTag(db.Model):
    __tablename__ = 'recipe_tags'
    
    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    tag_name = db.Column(db.String(50), nullable=False)
    tag_type = db.Column(db.String(50))
    
    __table_args__ = (db.UniqueConstraint('recipe_id', 'tag_name'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'recipe_id': self.recipe_id,
            'tag_name': self.tag_name,
            'tag_type': self.tag_type
        }
