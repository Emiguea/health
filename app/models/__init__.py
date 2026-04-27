from app.models.user import User, TasteTag, UserTasteTag
from app.models.recipe import Recipe, RecipeIngredient, RecipeNutrition, RecipeTag
from app.models.recommendation import (
    Favorite, Feedback, RecommendationCache, 
    UserPreference, AssociationRule
)

__all__ = [
    'User', 'TasteTag', 'UserTasteTag',
    'Recipe', 'RecipeIngredient', 'RecipeNutrition', 'RecipeTag',
    'Favorite', 'Feedback', 'RecommendationCache', 'UserPreference', 'AssociationRule'
]
