from datetime import datetime
from app.extensions import db


class UserHealthData(db.Model):
    __tablename__ = 'user_health_data'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    systolic_bp = db.Column(db.Float)
    diastolic_bp = db.Column(db.Float)
    
    fasting_blood_glucose = db.Column(db.Float)
    postprandial_blood_glucose = db.Column(db.Float)
    hba1c = db.Column(db.Float)
    
    uric_acid = db.Column(db.Float)
    
    total_cholesterol = db.Column(db.Float)
    triglycerides = db.Column(db.Float)
    hdl_cholesterol = db.Column(db.Float)
    ldl_cholesterol = db.Column(db.Float)
    
    serum_creatinine = db.Column(db.Float)
    egfr = db.Column(db.Float)
    
    bmi = db.Column(db.Float)
    waist_circumference = db.Column(db.Float)
    
    has_hypertension = db.Column(db.Boolean, default=False)
    has_diabetes = db.Column(db.Boolean, default=False)
    has_hyperlipidemia = db.Column(db.Boolean, default=False)
    has_gout = db.Column(db.Boolean, default=False)
    has_ckd = db.Column(db.Boolean, default=False)
    
    hypertension_grade = db.Column(db.String(20))
    diabetes_type = db.Column(db.String(20))
    ckd_stage = db.Column(db.String(20))
    
    measurement_date = db.Column(db.Date)
    data_source = db.Column(db.String(50))
    notes = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_user_health_user', 'user_id'),
        db.Index('idx_user_health_created', 'created_at'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'systolic_bp': self.systolic_bp,
            'diastolic_bp': self.diastolic_bp,
            'fasting_blood_glucose': self.fasting_blood_glucose,
            'postprandial_blood_glucose': self.postprandial_blood_glucose,
            'hba1c': self.hba1c,
            'uric_acid': self.uric_acid,
            'total_cholesterol': self.total_cholesterol,
            'triglycerides': self.triglycerides,
            'hdl_cholesterol': self.hdl_cholesterol,
            'ldl_cholesterol': self.ldl_cholesterol,
            'serum_creatinine': self.serum_creatinine,
            'egfr': self.egfr,
            'bmi': self.bmi,
            'waist_circumference': self.waist_circumference,
            'has_hypertension': self.has_hypertension,
            'has_diabetes': self.has_diabetes,
            'has_hyperlipidemia': self.has_hyperlipidemia,
            'has_gout': self.has_gout,
            'has_ckd': self.has_ckd,
            'hypertension_grade': self.hypertension_grade,
            'diabetes_type': self.diabetes_type,
            'ckd_stage': self.ckd_stage,
            'measurement_date': self.measurement_date.isoformat() if self.measurement_date else None,
            'data_source': self.data_source,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'risk_assessment': self.get_risk_assessment()
        }
    
    def get_risk_assessment(self):
        risks = []
        
        if self.has_hypertension or (self.systolic_bp and self.systolic_bp >= 140) or (self.diastolic_bp and self.diastolic_bp >= 90):
            risks.append({
                'condition': 'hypertension',
                'level': 'high' if self.systolic_bp and self.systolic_bp >= 160 else 'medium',
                'description': '血压偏高，需要低钠饮食'
            })
        
        if self.has_diabetes or (self.fasting_blood_glucose and self.fasting_blood_glucose >= 7.0) or (self.hba1c and self.hba1c >= 6.5):
            risks.append({
                'condition': 'diabetes',
                'level': 'high' if self.fasting_blood_glucose and self.fasting_blood_glucose >= 11.1 else 'medium',
                'description': '血糖偏高，需要低糖饮食'
            })
        
        if self.has_gout or (self.uric_acid and self.uric_acid > 420):
            risks.append({
                'condition': 'gout',
                'level': 'high' if self.uric_acid and self.uric_acid > 540 else 'medium',
                'description': '尿酸偏高，需要低嘌呤饮食'
            })
        
        if self.has_hyperlipidemia or (self.total_cholesterol and self.total_cholesterol > 5.2) or (self.triglycerides and self.triglycerides > 1.7):
            risks.append({
                'condition': 'hyperlipidemia',
                'level': 'high' if self.total_cholesterol and self.total_cholesterol > 6.2 else 'medium',
                'description': '血脂偏高，需要低脂饮食'
            })
        
        if self.bmi and self.bmi >= 28:
            risks.append({
                'condition': 'obesity',
                'level': 'high',
                'description': '体重超标，需要控制热量摄入'
            })
        elif self.bmi and self.bmi >= 24:
            risks.append({
                'condition': 'overweight',
                'level': 'medium',
                'description': '体重偏轻度偏高，建议控制饮食'
            })
        
        return risks


class ChronicCondition(db.Model):
    __tablename__ = 'chronic_conditions'
    
    id = db.Column(db.Integer, primary_key=True)
    condition_code = db.Column(db.String(50), unique=True, nullable=False)
    condition_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))
    
    description = db.Column(db.Text)
    dietary_guidelines = db.Column(db.Text)
    key_restrictions = db.Column(db.Text)
    recommended_foods = db.Column(db.Text)
    
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    forbidden_ingredients = db.relationship('ForbiddenIngredient', backref='condition', lazy='dynamic',
                                               cascade='all, delete-orphan')
    restricted_nutrients = db.relationship('RestrictedNutrient', backref='condition', lazy='dynamic',
                                             cascade='all, delete-orphan')
    replacement_rules = db.relationship('ReplacementRule', backref='condition', lazy='dynamic',
                                         cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'condition_code': self.condition_code,
            'condition_name': self.condition_name,
            'category': self.category,
            'description': self.description,
            'dietary_guidelines': self.dietary_guidelines,
            'key_restrictions': self.key_restrictions,
            'recommended_foods': self.recommended_foods,
            'is_active': self.is_active,
            'sort_order': self.sort_order
        }


class ForbiddenIngredient(db.Model):
    __tablename__ = 'forbidden_ingredients'
    
    id = db.Column(db.Integer, primary_key=True)
    condition_id = db.Column(db.Integer, db.ForeignKey('chronic_conditions.id'), nullable=False)
    
    ingredient_name = db.Column(db.String(100), nullable=False)
    ingredient_category = db.Column(db.String(50))
    
    restriction_level = db.Column(db.String(20), default='forbidden')
    reason = db.Column(db.Text)
    
    alternative_ingredients = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('condition_id', 'ingredient_name'),
        db.Index('idx_forbidden_ingredient', 'ingredient_name'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'condition_id': self.condition_id,
            'ingredient_name': self.ingredient_name,
            'ingredient_category': self.ingredient_category,
            'restriction_level': self.restriction_level,
            'reason': self.reason,
            'alternative_ingredients': self.alternative_ingredients,
            'condition_code': self.condition.condition_code if self.condition else None
        }


class RestrictedNutrient(db.Model):
    __tablename__ = 'restricted_nutrients'
    
    id = db.Column(db.Integer, primary_key=True)
    condition_id = db.Column(db.Integer, db.ForeignKey('chronic_conditions.id'), nullable=False)
    
    nutrient_name = db.Column(db.String(50), nullable=False)
    
    max_daily = db.Column(db.Float)
    max_per_meal = db.Column(db.Float)
    unit = db.Column(db.String(20))
    
    restriction_reason = db.Column(db.Text)
    tips = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('condition_id', 'nutrient_name'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'condition_id': self.condition_id,
            'nutrient_name': self.nutrient_name,
            'max_daily': self.max_daily,
            'max_per_meal': self.max_per_meal,
            'unit': self.unit,
            'restriction_reason': self.restriction_reason,
            'tips': self.tips
        }


class ReplacementRule(db.Model):
    __tablename__ = 'replacement_rules'
    
    id = db.Column(db.Integer, primary_key=True)
    condition_id = db.Column(db.Integer, db.ForeignKey('chronic_conditions.id'), nullable=False)
    
    forbidden_ingredient = db.Column(db.String(100), nullable=False)
    forbidden_category = db.Column(db.String(50))
    
    replacement_ingredient = db.Column(db.String(100), nullable=False)
    replacement_recipe_tags = db.Column(db.Text)
    
    priority = db.Column(db.Integer, default=0)
    replacement_reason = db.Column(db.Text)
    
    example_recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_replacement_forbidden', 'forbidden_ingredient'),
        db.Index('idx_replacement_recipe', 'example_recipe_id'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'condition_id': self.condition_id,
            'forbidden_ingredient': self.forbidden_ingredient,
            'forbidden_category': self.forbidden_category,
            'replacement_ingredient': self.replacement_ingredient,
            'replacement_recipe_tags': self.replacement_recipe_tags,
            'priority': self.priority,
            'replacement_reason': self.replacement_reason,
            'example_recipe_id': self.example_recipe_id,
            'condition_code': self.condition.condition_code if self.condition else None
        }


class UserConditionOverride(db.Model):
    __tablename__ = 'user_condition_overrides'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    condition_code = db.Column(db.String(50), nullable=False)
    
    override_type = db.Column(db.String(20))
    ingredient_name = db.Column(db.String(100))
    custom_restriction = db.Column(db.String(20))
    notes = db.Column(db.Text)
    
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_user_override', 'user_id', 'condition_code'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'condition_code': self.condition_code,
            'override_type': self.override_type,
            'ingredient_name': self.ingredient_name,
            'custom_restriction': self.custom_restriction,
            'notes': self.notes,
            'is_active': self.is_active
        }
