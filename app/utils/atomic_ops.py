from datetime import datetime
from sqlalchemy import text
from app.extensions import db
from app.models.recommendation import RecommendationCache, UserPreference


class AtomicOperations:
    
    @staticmethod
    def save_recommendations_atomic(user_id, recommendations, recommendation_type, cache_ttl):
        expires_at = datetime.now() + cache_ttl
        
        try:
            for rec in recommendations:
                stmt = text("""
                    INSERT INTO recommendation_cache 
                    (user_id, recipe_id, score, recommendation_type, reason, created_at, expires_at)
                    VALUES (:user_id, :recipe_id, :score, :recommendation_type, :reason, NOW(), :expires_at)
                    ON DUPLICATE KEY UPDATE
                    score = VALUES(score),
                    reason = VALUES(reason),
                    created_at = VALUES(created_at),
                    expires_at = VALUES(expires_at)
                """)
                
                db.session.execute(stmt, {
                    'user_id': user_id,
                    'recipe_id': rec['recipe_id'],
                    'score': rec['score'],
                    'recommendation_type': recommendation_type,
                    'reason': rec.get('reason', ''),
                    'expires_at': expires_at
                })
            
            delete_stmt = text("""
                DELETE FROM recommendation_cache 
                WHERE user_id = :user_id 
                AND recommendation_type = :recommendation_type 
                AND expires_at < NOW()
            """)
            db.session.execute(delete_stmt, {
                'user_id': user_id,
                'recommendation_type': recommendation_type
            })
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            raise e
    
    @staticmethod
    def update_user_preference_atomic(user_id, ingredient_name, score_delta, now):
        try:
            stmt = text("""
                INSERT INTO user_preferences 
                (user_id, ingredient_name, preference_score, frequency, last_interaction, created_at, updated_at)
                VALUES (:user_id, :ingredient_name, :score, 1, :last_interaction, NOW(), NOW())
                ON DUPLICATE KEY UPDATE
                preference_score = GREATEST(-5.0, LEAST(5.0, preference_score + :score_delta)),
                frequency = frequency + 1,
                last_interaction = :last_interaction,
                updated_at = NOW()
            """)
            
            db.session.execute(stmt, {
                'user_id': user_id,
                'ingredient_name': ingredient_name,
                'score': max(min(score_delta, 5.0), -5.0),
                'score_delta': score_delta,
                'last_interaction': now
            })
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            raise e
    
    @staticmethod
    def batch_update_user_preferences(user_id, ingredients_with_scores, now):
        try:
            for ingredient_name, score_delta in ingredients_with_scores:
                stmt = text("""
                    INSERT INTO user_preferences 
                    (user_id, ingredient_name, preference_score, frequency, last_interaction, created_at, updated_at)
                    VALUES (:user_id, :ingredient_name, :score, 1, :last_interaction, NOW(), NOW())
                    ON DUPLICATE KEY UPDATE
                    preference_score = GREATEST(-5.0, LEAST(5.0, preference_score + :score_delta)),
                    frequency = frequency + 1,
                    last_interaction = :last_interaction,
                    updated_at = NOW()
                """)
                
                db.session.execute(stmt, {
                    'user_id': user_id,
                    'ingredient_name': ingredient_name,
                    'score': max(min(score_delta, 5.0), -5.0),
                    'score_delta': score_delta,
                    'last_interaction': now
                })
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            raise e
    
    @staticmethod
    def add_favorite_atomic(user_id, recipe_id):
        try:
            stmt = text("""
                INSERT IGNORE INTO favorites (user_id, recipe_id, created_at)
                VALUES (:user_id, :recipe_id, NOW())
            """)
            
            result = db.session.execute(stmt, {
                'user_id': user_id,
                'recipe_id': recipe_id
            })
            
            db.session.commit()
            
            return result.rowcount > 0
            
        except Exception as e:
            db.session.rollback()
            raise e
    
    @staticmethod
    def remove_favorite_atomic(user_id, recipe_id):
        try:
            stmt = text("""
                DELETE FROM favorites 
                WHERE user_id = :user_id AND recipe_id = :recipe_id
            """)
            
            result = db.session.execute(stmt, {
                'user_id': user_id,
                'recipe_id': recipe_id
            })
            
            db.session.commit()
            
            return result.rowcount > 0
            
        except Exception as e:
            db.session.rollback()
            raise e
    
    @staticmethod
    def submit_feedback_atomic(user_id, recipe_id, rating, comment=None, feedback_type='general'):
        try:
            stmt = text("""
                INSERT INTO feedbacks 
                (user_id, recipe_id, rating, comment, feedback_type, created_at, updated_at)
                VALUES (:user_id, :recipe_id, :rating, :comment, :feedback_type, NOW(), NOW())
                ON DUPLICATE KEY UPDATE
                rating = VALUES(rating),
                comment = VALUES(comment),
                feedback_type = VALUES(feedback_type),
                updated_at = NOW()
            """)
            
            db.session.execute(stmt, {
                'user_id': user_id,
                'recipe_id': recipe_id,
                'rating': rating,
                'comment': comment,
                'feedback_type': feedback_type
            })
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            raise e
    
    @staticmethod
    def add_taste_tag_atomic(user_id, tag_name, tag_category=None, description=None, preference_score=1.0):
        try:
            tag_stmt = text("""
                INSERT IGNORE INTO taste_tags (tag_name, tag_category, description, created_at)
                VALUES (:tag_name, :tag_category, :description, NOW())
            """)
            db.session.execute(tag_stmt, {
                'tag_name': tag_name,
                'tag_category': tag_category,
                'description': description
            })
            
            get_tag_stmt = text("""
                SELECT id FROM taste_tags WHERE tag_name = :tag_name
            """)
            tag_result = db.session.execute(get_tag_stmt, {'tag_name': tag_name})
            tag_row = tag_result.fetchone()
            
            if not tag_row:
                db.session.rollback()
                return None
            
            tag_id = tag_row[0]
            
            user_tag_stmt = text("""
                INSERT INTO user_taste_tags 
                (user_id, tag_id, preference_score, created_at)
                VALUES (:user_id, :tag_id, :preference_score, NOW())
                ON DUPLICATE KEY UPDATE
                preference_score = VALUES(preference_score)
            """)
            
            db.session.execute(user_tag_stmt, {
                'user_id': user_id,
                'tag_id': tag_id,
                'preference_score': preference_score
            })
            
            db.session.commit()
            return tag_id
            
        except Exception as e:
            db.session.rollback()
            raise e


atomic_ops = AtomicOperations()
