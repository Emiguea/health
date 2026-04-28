from datetime import datetime, timedelta
from flask import current_app
from app.extensions import db
from app.models.user import User, UserTasteTag
from app.models.recipe import Recipe, RecipeNutrition
from app.models.recommendation import (
    RecommendationCache, UserPreference, Feedback, Favorite
)
from app.services.recommendation_service import (
    collaborative_service, association_service
)


class RecommendationEngine:
    def __init__(self):
        self.cache_ttl = int(current_app.config.get('RECOMMENDATION_CACHE_TTL', 3600))
        self.recommendation_count = int(current_app.config.get('RECOMMENDATION_COUNT', 10))
    
    def _get_cached_recommendations(self, user_id, recommendation_type=None):
        cutoff_time = datetime.now() - timedelta(seconds=self.cache_ttl)
        
        query = RecommendationCache.query.filter(
            RecommendationCache.user_id == user_id,
            RecommendationCache.created_at >= cutoff_time
        )
        
        if recommendation_type:
            query = query.filter(
                RecommendationCache.recommendation_type == recommendation_type
            )
        
        return query.order_by(RecommendationCache.score.desc()).all()
    
    def _save_recommendations_to_cache(self, user_id, recommendations, recommendation_type):
        cutoff_time = datetime.now() - timedelta(seconds=self.cache_ttl)
        RecommendationCache.query.filter(
            RecommendationCache.user_id == user_id,
            RecommendationCache.recommendation_type == recommendation_type,
            RecommendationCache.created_at < cutoff_time
        ).delete()
        
        for rec in recommendations:
            existing = RecommendationCache.query.filter_by(
                user_id=user_id,
                recipe_id=rec['recipe_id'],
                recommendation_type=recommendation_type
            ).first()
            
            if existing:
                existing.score = rec['score']
                existing.reason = rec.get('reason')
                existing.created_at = datetime.now()
            else:
                cache_item = RecommendationCache(
                    user_id=user_id,
                    recipe_id=rec['recipe_id'],
                    score=rec['score'],
                    recommendation_type=recommendation_type,
                    reason=rec.get('reason'),
                    expires_at=datetime.now() + timedelta(seconds=self.cache_ttl)
                )
                db.session.add(cache_item)
        
        db.session.commit()
    
    def get_personalized_recommendations(self, user_id, use_cache=True):
        if use_cache:
            cached = self._get_cached_recommendations(user_id, 'personalized')
            if cached and len(cached) >= self.recommendation_count:
                return [
                    {
                        'recipe_id': c.recipe_id,
                        'score': c.score,
                        'reason': c.reason,
                        'recipe': c.recipe.to_dict() if c.recipe else None
                    }
                    for c in cached[:self.recommendation_count]
                ]
        
        user_based = collaborative_service.get_user_based_recommendations(
            user_id, top_n=self.recommendation_count * 2
        )
        
        association_based = association_service.get_association_recommendations(
            user_id, top_n=self.recommendation_count * 2
        )
        
        preference_based = self._get_preference_based_recommendations(
            user_id, top_n=self.recommendation_count * 2
        )
        
        merged_scores = {}
        
        for rec in user_based:
            if rec['recipe_id'] not in merged_scores:
                merged_scores[rec['recipe_id']] = {
                    'score': 0,
                    'reasons': []
                }
            merged_scores[rec['recipe_id']]['score'] += rec['score'] * 0.4
            merged_scores[rec['recipe_id']]['reasons'].append(rec['reason'])
        
        for rec in association_based:
            if rec['recipe_id'] not in merged_scores:
                merged_scores[rec['recipe_id']] = {
                    'score': 0,
                    'reasons': []
                }
            merged_scores[rec['recipe_id']]['score'] += rec['score'] * 0.3
            merged_scores[rec['recipe_id']]['reasons'].append(rec['reason'])
        
        for rec in preference_based:
            if rec['recipe_id'] not in merged_scores:
                merged_scores[rec['recipe_id']] = {
                    'score': 0,
                    'reasons': []
                }
            merged_scores[rec['recipe_id']]['score'] += rec['score'] * 0.3
            merged_scores[rec['recipe_id']]['reasons'].append(rec['reason'])
        
        sorted_recipes = sorted(
            merged_scores.items(),
            key=lambda x: x[1]['score'],
            reverse=True
        )[:self.recommendation_count]
        
        recommendations = []
        for recipe_id, data in sorted_recipes:
            recipe = Recipe.query.get(recipe_id)
            recommendations.append({
                'recipe_id': recipe_id,
                'score': data['score'],
                'reason': '；'.join(data['reasons']) if data['reasons'] else '个性化推荐',
                'recipe': recipe.to_dict() if recipe else None
            })
        
        if recommendations:
            self._save_recommendations_to_cache(user_id, recommendations, 'personalized')
        
        return recommendations
    
    def _get_preference_based_recommendations(self, user_id, top_n=10):
        user_taste_tags = db.session.query(UserTasteTag).filter(
            UserTasteTag.user_id == user_id,
            UserTasteTag.preference_score > 0
        ).order_by(UserTasteTag.preference_score.desc()).all()
        
        if not user_taste_tags:
            return []
        
        user_favorites = db.session.query(Favorite.recipe_id).filter(
            Favorite.user_id == user_id
        ).all()
        favorite_ids = {f.recipe_id for f in user_favorites}
        
        recommendations = []
        for taste_tag in user_taste_tags:
            tag_name = taste_tag.tag.tag_name if taste_tag.tag else None
            if not tag_name:
                continue
            
            recipes = db.session.query(Recipe).filter(
                Recipe.tags.any(tag_name=tag_name),
                Recipe.id.notin_(favorite_ids)
            ).limit(top_n // 2).all()
            
            for recipe in recipes:
                recommendations.append({
                    'recipe_id': recipe.id,
                    'score': taste_tag.preference_score,
                    'reason': f'符合您喜欢的口味: {tag_name}'
                })
        
        return sorted(recommendations, key=lambda x: x['score'], reverse=True)[:top_n]
    
    def get_similar_users_recommendations(self, user_id, top_n=10):
        similar_users = collaborative_service.find_similar_users(user_id, top_n=5)
        
        if not similar_users:
            return []
        
        similar_user_ids = [u['user_id'] for u in similar_users]
        
        user_favorites = db.session.query(Favorite.recipe_id).filter(
            Favorite.user_id == user_id
        ).all()
        favorite_ids = {f.recipe_id for f in user_favorites}
        
        popular_recipes = db.session.query(
            Favorite.recipe_id,
            func.count(Favorite.user_id).label('popularity')
        ).filter(
            Favorite.user_id.in_(similar_user_ids),
            Favorite.recipe_id.notin_(favorite_ids)
        ).group_by(Favorite.recipe_id).order_by(
            func.count(Favorite.user_id).desc()
        ).limit(top_n).all()
        
        recommendations = []
        for recipe in popular_recipes:
            full_recipe = Recipe.query.get(recipe.recipe_id)
            recommendations.append({
                'recipe_id': recipe.recipe_id,
                'popularity': recipe.popularity,
                'recipe': full_recipe.to_dict() if full_recipe else None,
                'reason': '相似用户群体中热门推荐'
            })
        
        return recommendations
    
    def update_user_preference_from_interaction(self, user_id, recipe_id, interaction_type, rating=None):
        recipe = Recipe.query.get(recipe_id)
        if not recipe:
            return
        
        ingredients = [ing.ingredient_name for ing in recipe.ingredients]
        
        score_multiplier = {
            'view': 0.1,
            'favorite': 0.5,
            'feedback_positive': 0.8,
            'feedback_negative': -0.3
        }
        
        base_score = score_multiplier.get(interaction_type, 0.1)
        if rating and interaction_type == 'feedback_positive':
            base_score = base_score * (rating / 5.0)
        elif rating and interaction_type == 'feedback_negative':
            base_score = base_score * ((6 - rating) / 5.0)
        
        for ingredient in ingredients:
            preference = UserPreference.query.filter_by(
                user_id=user_id,
                ingredient_name=ingredient
            ).first()
            
            if preference:
                preference.preference_score = max(
                    min(preference.preference_score + base_score, 5.0),
                    -5.0
                )
                preference.frequency += 1
                preference.last_interaction = datetime.now()
            else:
                new_preference = UserPreference(
                    user_id=user_id,
                    ingredient_name=ingredient,
                    preference_score=base_score,
                    frequency=1,
                    last_interaction=datetime.now()
                )
                db.session.add(new_preference)
        
        db.session.commit()


recommendation_engine = RecommendationEngine()
