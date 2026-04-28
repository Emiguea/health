import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from sqlalchemy import func
from app.extensions import db
from app.models.user import User, UserTasteTag
from app.models.recipe import Recipe, RecipeIngredient, RecipeNutrition, RecipeTag
from app.models.recommendation import (
    Favorite, Feedback, RecommendationCache, 
    UserPreference, AssociationRule
)


class CollaborativeFilteringService:
    def __init__(self):
        self.similarity_cache = {}
        self.cache_timestamp = None
        self.cache_ttl = timedelta(hours=1)
    
    def _get_user_item_matrix(self):
        interactions = db.session.query(
            Feedback.user_id,
            Feedback.recipe_id,
            Feedback.rating
        ).all()
        
        if not interactions:
            favorites = db.session.query(
                Favorite.user_id,
                Favorite.recipe_id
            ).all()
            interactions = [(f.user_id, f.recipe_id, 5.0) for f in favorites]
        
        if not interactions:
            return pd.DataFrame()
        
        df = pd.DataFrame(interactions, columns=['user_id', 'recipe_id', 'rating'])
        user_item_matrix = df.pivot(
            index='user_id', 
            columns='recipe_id', 
            values='rating'
        ).fillna(0)
        
        return user_item_matrix
    
    def _calculate_user_similarity(self, user_item_matrix):
        if user_item_matrix.empty:
            return pd.DataFrame()
        
        user_ids = user_item_matrix.index.tolist()
        matrix = user_item_matrix.values
        
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1, norms)
        
        normalized = matrix / norms
        similarity = np.dot(normalized, normalized.T)
        
        similarity_df = pd.DataFrame(
            similarity,
            index=user_ids,
            columns=user_ids
        )
        
        return similarity_df
    
    def find_similar_users(self, user_id, top_n=10):
        if self.cache_timestamp is None or \
           (datetime.now() - self.cache_timestamp) > self.cache_ttl:
            user_item_matrix = self._get_user_item_matrix()
            self.similarity_cache = self._calculate_user_similarity(user_item_matrix)
            self.cache_timestamp = datetime.now()
        
        if self.similarity_cache.empty:
            return []
        
        if user_id not in self.similarity_cache.index:
            return []
        
        similarities = self.similarity_cache.loc[user_id]
        similarities = similarities[similarities.index != user_id]
        similarities = similarities.sort_values(ascending=False)
        
        return [
            {'user_id': int(uid), 'similarity': float(sim)}
            for uid, sim in similarities.head(top_n).items()
        ]
    
    def get_item_based_recommendations(self, user_id, recipe_id, top_n=10):
        recipe_tags = db.session.query(
            RecipeTag.recipe_id,
            RecipeTag.tag_name
        ).filter(RecipeTag.recipe_id == recipe_id).all()
        
        if not recipe_tags:
            return []
        
        target_tags = {t.tag_name for t in recipe_tags}
        
        similar_recipes = db.session.query(
            RecipeTag.recipe_id,
            func.count(RecipeTag.tag_name).label('match_count')
        ).filter(
            RecipeTag.tag_name.in_(target_tags),
            RecipeTag.recipe_id != recipe_id
        ).group_by(RecipeTag.recipe_id).order_by(
            func.count(RecipeTag.tag_name).desc()
        ).limit(top_n).all()
        
        user_favorites = db.session.query(Favorite.recipe_id).filter(
            Favorite.user_id == user_id
        ).all()
        favorite_ids = {f.recipe_id for f in user_favorites}
        
        recommendations = []
        for recipe in similar_recipes:
            if recipe.recipe_id not in favorite_ids:
                recommendations.append({
                    'recipe_id': recipe.recipe_id,
                    'score': recipe.match_count / len(target_tags),
                    'reason': '基于相似食材和口味推荐'
                })
        
        return recommendations
    
    def get_user_based_recommendations(self, user_id, top_n=10):
        similar_users = self.find_similar_users(user_id, top_n=20)
        
        if not similar_users:
            return []
        
        similar_user_ids = [u['user_id'] for u in similar_users]
        
        user_favorites = db.session.query(Favorite.recipe_id).filter(
            Favorite.user_id == user_id
        ).all()
        favorite_ids = {f.recipe_id for f in user_favorites}
        
        recommended_recipes = db.session.query(
            Favorite.recipe_id,
            func.count(Favorite.user_id).label('recommendation_count')
        ).filter(
            Favorite.user_id.in_(similar_user_ids),
            Favorite.recipe_id.notin_(favorite_ids)
        ).group_by(Favorite.recipe_id).order_by(
            func.count(Favorite.user_id).desc()
        ).limit(top_n).all()
        
        feedback_scores = db.session.query(
            Feedback.recipe_id,
            func.avg(Feedback.rating).label('avg_rating')
        ).filter(
            Feedback.user_id.in_(similar_user_ids),
            Feedback.recipe_id.notin_(favorite_ids)
        ).group_by(Feedback.recipe_id).all()
        
        rating_scores = {f.recipe_id: f.avg_rating for f in feedback_scores}
        
        recommendations = []
        for recipe in recommended_recipes:
            avg_rating = rating_scores.get(recipe.recipe_id, 3.0)
            score = (recipe.recommendation_count / len(similar_users)) * (avg_rating / 5.0)
            
            recommendations.append({
                'recipe_id': recipe.recipe_id,
                'score': score,
                'reason': '基于相似用户的口味偏好推荐'
            })
        
        return recommendations


class AssociationRuleService:
    def get_association_recommendations(self, user_id, top_n=10):
        user_preferences = db.session.query(UserPreference).filter(
            UserPreference.user_id == user_id,
            UserPreference.preference_score > 0
        ).order_by(UserPreference.preference_score.desc()).limit(10).all()
        
        if not user_preferences:
            return []
        
        preferred_ingredients = [p.ingredient_name for p in user_preferences]
        
        rules = db.session.query(AssociationRule).filter(
            AssociationRule.antecedent.in_(preferred_ingredients),
            AssociationRule.confidence > 0.5
        ).order_by(AssociationRule.confidence.desc()).all()
        
        user_favorites = db.session.query(Favorite.recipe_id).filter(
            Favorite.user_id == user_id
        ).all()
        favorite_ids = {f.recipe_id for f in user_favorites}
        
        recommended_ingredients = {}
        for rule in rules:
            consequent = rule.consequent
            if consequent not in preferred_ingredients:
                if consequent not in recommended_ingredients:
                    recommended_ingredients[consequent] = 0
                recommended_ingredients[consequent] += rule.confidence
        
        if not recommended_ingredients:
            return []
        
        top_ingredients = sorted(
            recommended_ingredients.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:5]
        
        recommendations = []
        for ingredient, score in top_ingredients:
            recipes = db.session.query(RecipeIngredient.recipe_id).filter(
                RecipeIngredient.ingredient_name.ilike(f'%{ingredient}%'),
                RecipeIngredient.recipe_id.notin_(favorite_ids)
            ).limit(top_n // 2).all()
            
            for r in recipes:
                recommendations.append({
                    'recipe_id': r.recipe_id,
                    'score': score,
                    'reason': f'包含您可能喜欢的食材: {ingredient}'
                })
        
        return recommendations[:top_n]


collaborative_service = CollaborativeFilteringService()
association_service = AssociationRuleService()
