from datetime import datetime
from app.extensions import db


class Favorite(db.Model):
    __tablename__ = 'favorites'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'recipe_id'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'recipe_id': self.recipe_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'recipe': self.recipe.to_dict() if self.recipe else None
        }


class Feedback(db.Model):
    __tablename__ = 'feedbacks'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    feedback_type = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'recipe_id'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'recipe_id': self.recipe_id,
            'rating': self.rating,
            'comment': self.comment,
            'feedback_type': self.feedback_type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'recipe': self.recipe.to_dict() if self.recipe else None
        }


class RecommendationCache(db.Model):
    __tablename__ = 'recommendation_cache'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)
    score = db.Column(db.Float, nullable=False)
    recommendation_type = db.Column(db.String(50))
    reason = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'recipe_id', 'recommendation_type'),
        db.Index('idx_user_created', 'user_id', 'created_at'),
        db.Index('idx_expires_at', 'expires_at')
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'recipe_id': self.recipe_id,
            'score': self.score,
            'recommendation_type': self.recommendation_type,
            'reason': self.reason,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'recipe': self.recipe.to_dict() if self.recipe else None
        }


class UserPreference(db.Model):
    __tablename__ = 'user_preferences'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    ingredient_name = db.Column(db.String(100), nullable=False)
    preference_score = db.Column(db.Float, default=0.0)
    frequency = db.Column(db.Integer, default=0)
    last_interaction = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'ingredient_name'),
        db.Index('idx_user_ingredient', 'user_id', 'ingredient_name')
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'ingredient_name': self.ingredient_name,
            'preference_score': self.preference_score,
            'frequency': self.frequency,
            'last_interaction': self.last_interaction.isoformat() if self.last_interaction else None
        }


class AssociationRule(db.Model):
    __tablename__ = 'association_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    antecedent = db.Column(db.String(200), nullable=False)
    consequent = db.Column(db.String(200), nullable=False)
    support = db.Column(db.Float)
    confidence = db.Column(db.Float)
    lift = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_antecedent', 'antecedent'),
        db.Index('idx_confidence', 'confidence')
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'antecedent': self.antecedent,
            'consequent': self.consequent,
            'support': self.support,
            'confidence': self.confidence,
            'lift': self.lift
        }
