from datetime import datetime
from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))
    height = db.Column(db.Float)
    weight = db.Column(db.Float)
    dietary_goals = db.Column(db.String(255))
    health_conditions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    taste_tags = db.relationship('UserTasteTag', backref='user', lazy='dynamic', 
                                  cascade='all, delete-orphan')
    favorites = db.relationship('Favorite', backref='user', lazy='dynamic',
                                cascade='all, delete-orphan')
    feedbacks = db.relationship('Feedback', backref='user', lazy='dynamic',
                                 cascade='all, delete-orphan')
    user_preferences = db.relationship('UserPreference', backref='user', lazy='dynamic',
                                        cascade='all, delete-orphan')
    recommendations = db.relationship('RecommendationCache', backref='user', lazy='dynamic',
                                       cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'age': self.age,
            'gender': self.gender,
            'height': self.height,
            'weight': self.weight,
            'dietary_goals': self.dietary_goals,
            'health_conditions': self.health_conditions,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class TasteTag(db.Model):
    __tablename__ = 'taste_tags'
    
    id = db.Column(db.Integer, primary_key=True)
    tag_name = db.Column(db.String(50), unique=True, nullable=False)
    tag_category = db.Column(db.String(50))
    description = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user_tags = db.relationship('UserTasteTag', backref='tag', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'tag_name': self.tag_name,
            'tag_category': self.tag_category,
            'description': self.description
        }


class UserTasteTag(db.Model):
    __tablename__ = 'user_taste_tags'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    tag_id = db.Column(db.Integer, db.ForeignKey('taste_tags.id'), nullable=False)
    preference_score = db.Column(db.Float, default=1.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'tag_id'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'tag_id': self.tag_id,
            'preference_score': self.preference_score,
            'tag_name': self.tag.tag_name if self.tag else None,
            'tag_category': self.tag.tag_category if self.tag else None
        }
