from datetime import datetime
from typing import List, Dict, Tuple, Optional
from sqlalchemy import func, or_
from app.extensions import db
from app.models.recipe import Recipe, RecipeIngredient, RecipeNutrition, RecipeTag
from app.models.chronic_condition import (
    UserHealthData, ChronicCondition, ForbiddenIngredient,
    RestrictedNutrient, ReplacementRule, UserConditionOverride
)


class ChronicDietService:
    
    CONDITIONS_CONFIG = {
        'hypertension': {
            'name': '高血压',
            'category': '心血管',
            'blood_pressure_threshold': {'systolic': 140, 'diastolic': 90},
            'key_restrictions': ['高钠', '高胆固醇', '酒精'],
            'dietary_guidelines': '限制钠盐摄入，每日不超过5克；增加钾摄入；控制总热量和脂肪'
        },
        'diabetes': {
            'name': '糖尿病',
            'category': '代谢',
            'glucose_threshold': {'fasting': 7.0, 'postprandial': 11.1, 'hba1c': 6.5},
            'key_restrictions': ['高糖', '精制碳水', '高升糖指数'],
            'dietary_guidelines': '控制碳水化合物总量，选择低GI食物；定时定量；控制脂肪摄入'
        },
        'gout': {
            'name': '痛风/高尿酸血症',
            'category': '代谢',
            'uric_acid_threshold': 420,
            'key_restrictions': ['高嘌呤', '酒精', '高果糖'],
            'dietary_guidelines': '限制高嘌呤食物；增加水分摄入；控制体重；避免酒精'
        },
        'hyperlipidemia': {
            'name': '高脂血症',
            'category': '心血管',
            'lipid_thresholds': {
                'total_cholesterol': 5.2,
                'triglycerides': 1.7,
                'ldl': 3.4
            },
            'key_restrictions': ['高胆固醇', '高脂肪', '反式脂肪'],
            'dietary_guidelines': '限制饱和脂肪和胆固醇；增加膳食纤维；选择健康脂肪'
        },
        'ckd': {
            'name': '慢性肾病',
            'category': '肾脏',
            'egfr_threshold': 60,
            'key_restrictions': ['高蛋白', '高钠', '高钾', '高磷'],
            'dietary_guidelines': '优质低蛋白饮食；控制钠钾磷摄入；充足热量'
        }
    }
    
    def get_user_conditions(self, user_id: int) -> List[Dict]:
        health_data = UserHealthData.query.filter_by(
            user_id=user_id
        ).order_by(UserHealthData.created_at.desc()).first()
        
        conditions = []
        
        if not health_data:
            return conditions
        
        detected_conditions = self._detect_conditions_from_health_data(health_data)
        
        for condition_code in detected_conditions:
            condition_info = self.CONDITIONS_CONFIG.get(condition_code, {})
            
            db_condition = ChronicCondition.query.filter_by(
                condition_code=condition_code
            ).first()
            
            conditions.append({
                'condition_code': condition_code,
                'condition_name': condition_info.get('name', condition_code),
                'category': condition_info.get('category'),
                'detected': True,
                'user_declared': getattr(health_data, f'has_{condition_code}', False),
                'restrictions': self._get_condition_restrictions(condition_code, db_condition),
                'guidelines': condition_info.get('dietary_guidelines')
            })
        
        return conditions
    
    def _detect_conditions_from_health_data(self, health_data: UserHealthData) -> List[str]:
        conditions = []
        
        if health_data.has_hypertension:
            conditions.append('hypertension')
        elif health_data.systolic_bp and health_data.systolic_bp >= 140:
            conditions.append('hypertension')
        elif health_data.diastolic_bp and health_data.diastolic_bp >= 90:
            conditions.append('hypertension')
        
        if health_data.has_diabetes:
            conditions.append('diabetes')
        elif health_data.fasting_blood_glucose and health_data.fasting_blood_glucose >= 7.0:
            conditions.append('diabetes')
        elif health_data.hba1c and health_data.hba1c >= 6.5:
            conditions.append('diabetes')
        
        if health_data.has_gout:
            conditions.append('gout')
        elif health_data.uric_acid and health_data.uric_acid > 420:
            conditions.append('gout')
        
        if health_data.has_hyperlipidemia:
            conditions.append('hyperlipidemia')
        elif health_data.total_cholesterol and health_data.total_cholesterol > 5.2:
            conditions.append('hyperlipidemia')
        elif health_data.triglycerides and health_data.triglycerides > 1.7:
            conditions.append('hyperlipidemia')
        
        if health_data.has_ckd:
            conditions.append('ckd')
        elif health_data.egfr and health_data.egfr < 60:
            conditions.append('ckd')
        
        return list(set(conditions))
    
    def _get_condition_restrictions(self, condition_code: str, db_condition: ChronicCondition) -> List[Dict]:
        restrictions = []
        
        if db_condition:
            forbidden = ForbiddenIngredient.query.filter_by(
                condition_id=db_condition.id
            ).all()
            
            for ing in forbidden:
                restrictions.append({
                    'type': 'ingredient',
                    'ingredient_name': ing.ingredient_name,
                    'ingredient_category': ing.ingredient_category,
                    'restriction_level': ing.restriction_level,
                    'reason': ing.reason,
                    'alternatives': ing.alternative_ingredients
                })
            
            nutrients = RestrictedNutrient.query.filter_by(
                condition_id=db_condition.id
            ).all()
            
            for nut in nutrients:
                restrictions.append({
                    'type': 'nutrient',
                    'nutrient_name': nut.nutrient_name,
                    'max_daily': nut.max_daily,
                    'max_per_meal': nut.max_per_meal,
                    'unit': nut.unit,
                    'reason': nut.restriction_reason
                })
        
        return restrictions
    
    def check_recipe_for_user(self, recipe: Recipe, user_id: int) -> Dict:
        user_conditions = self.get_user_conditions(user_id)
        
        if not user_conditions:
            return {
                'is_safe': True,
                'warnings': [],
                'violations': [],
                'user_conditions': []
            }
        
        violations = []
        warnings = []
        
        recipe_ingredients = [
            ing.ingredient_name for ing in recipe.ingredients
        ] if recipe.ingredients else []
        
        recipe_tags = [
            tag.tag_name for tag in recipe.recipe_tags
        ] if recipe.recipe_tags else []
        
        recipe_nutrition = recipe.nutrition
        
        for condition in user_conditions:
            condition_code = condition['condition_code']
            
            db_condition = ChronicCondition.query.filter_by(
                condition_code=condition_code
            ).first()
            
            if db_condition:
                forbidden_ings = ForbiddenIngredient.query.filter_by(
                    condition_id=db_condition.id
                ).all()
                
                for forbidden in forbidden_ings:
                    for ingredient in recipe_ingredients:
                        if self._ingredient_matches(ingredient, forbidden.ingredient_name):
                            violation = {
                                'condition': condition_code,
                                'condition_name': condition['condition_name'],
                                'type': 'ingredient',
                                'violating_ingredient': ingredient,
                                'forbidden_ingredient': forbidden.ingredient_name,
                                'restriction_level': forbidden.restriction_level,
                                'reason': forbidden.reason,
                                'severity': 'high' if forbidden.restriction_level == 'forbidden' else 'medium'
                            }
                            
                            if forbidden.restriction_level == 'forbidden':
                                violations.append(violation)
                            else:
                                warnings.append(violation)
                
                restricted_nutrients = RestrictedNutrient.query.filter_by(
                    condition_id=db_condition.id
                ).all()
                
                if recipe_nutrition:
                    for nutrient in restricted_nutrients:
                        nutrient_value = self._get_nutrient_value(recipe_nutrition, nutrient.nutrient_name)
                        
                        if nutrient_value is not None and nutrient.max_per_meal:
                            if nutrient_value > nutrient.max_per_meal:
                                violations.append({
                                    'condition': condition_code,
                                    'condition_name': condition['condition_name'],
                                    'type': 'nutrient',
                                    'nutrient_name': nutrient.nutrient_name,
                                    'actual_value': nutrient_value,
                                    'max_limit': nutrient.max_per_meal,
                                    'unit': nutrient.unit,
                                    'severity': 'high'
                                })
        
        is_safe = len(violations) == 0
        
        replacements = []
        if not is_safe:
            for violation in violations:
                if violation['type'] == 'ingredient':
                    replacement = self._find_replacement(
                        violation['violating_ingredient'],
                        violation['condition']
                    )
                    if replacement:
                        replacements.append({
                            'violation': violation,
                            'replacement': replacement
                        })
        
        return {
            'is_safe': is_safe,
            'violations': violations,
            'warnings': warnings,
            'replacements': replacements,
            'user_conditions': user_conditions
        }
    
    def _ingredient_matches(self, ingredient: str, pattern: str) -> bool:
        ingredient_lower = ingredient.lower()
        pattern_lower = pattern.lower()
        
        if pattern_lower in ingredient_lower:
            return True
        
        if ingredient_lower in pattern_lower:
            return True
        
        return False
    
    def _get_nutrient_value(self, nutrition: RecipeNutrition, nutrient_name: str) -> Optional[float]:
        nutrient_map = {
            'calories': 'calories',
            'protein': 'protein',
            'fat': 'fat',
            'carbohydrates': 'carbohydrates',
            'carbs': 'carbohydrates',
            'sodium': 'sodium',
            'cholesterol': 'cholesterol',
            'sugar': 'sugar',
            'fiber': 'fiber'
        }
        
        attr_name = nutrient_map.get(nutrient_name.lower())
        if attr_name and hasattr(nutrition, attr_name):
            return getattr(nutrition, attr_name)
        
        return None
    
    def _find_replacement(self, forbidden_ingredient: str, condition_code: str) -> Optional[Dict]:
        db_condition = ChronicCondition.query.filter_by(
            condition_code=condition_code
        ).first()
        
        if not db_condition:
            return None
        
        replacements = ReplacementRule.query.filter_by(
            condition_id=db_condition.id
        ).filter(
            or_(
                ReplacementRule.forbidden_ingredient.ilike(f'%{forbidden_ingredient}%'),
                ReplacementRule.forbidden_category.ilike(f'%{forbidden_ingredient}%')
            )
        ).order_by(ReplacementRule.priority.desc()).all()
        
        for replacement in replacements:
            example_recipe = None
            if replacement.example_recipe_id:
                recipe = Recipe.query.get(replacement.example_recipe_id)
                if recipe:
                    example_recipe = recipe.to_dict()
            
            return {
                'forbidden_ingredient': replacement.forbidden_ingredient,
                'replacement_ingredient': replacement.replacement_ingredient,
                'replacement_reason': replacement.replacement_reason,
                'replacement_recipe_tags': replacement.replacement_recipe_tags,
                'example_recipe': example_recipe
            }
        
        return None
    
    def filter_safe_recipes_for_user(self, user_id: int, recipes: List[Recipe]) -> Tuple[List[Recipe], List[Dict]]:
        safe_recipes = []
        unsafe_recipes = []
        
        for recipe in recipes:
            check_result = self.check_recipe_for_user(recipe, user_id)
            
            if check_result['is_safe']:
                safe_recipes.append(recipe)
            else:
                unsafe_recipes.append({
                    'recipe': recipe.to_dict(),
                    'check_result': check_result
                })
        
        return safe_recipes, unsafe_recipes
    
    def get_replacement_recipes(self, forbidden_ingredient: str, condition_code: str, 
                                  user_id: int = None, limit: int = 10) -> List[Dict]:
        db_condition = ChronicCondition.query.filter_by(
            condition_code=condition_code
        ).first()
        
        if not db_condition:
            return []
        
        replacement_rules = ReplacementRule.query.filter_by(
            condition_id=db_condition.id
        ).filter(
            or_(
                ReplacementRule.forbidden_ingredient.ilike(f'%{forbidden_ingredient}%'),
                ReplacementRule.forbidden_category.ilike(f'%{forbidden_ingredient}%')
            )
        ).order_by(ReplacementRule.priority.desc()).all()
        
        if not replacement_rules:
            return []
        
        all_replacements = []
        
        for rule in replacement_rules:
            replacements = {
                'rule': rule.to_dict(),
                'recipes': []
            }
            
            query = Recipe.query.filter(Recipe.is_active == True)
            
            if rule.replacement_recipe_tags:
                tags = [t.strip() for t in rule.replacement_recipe_tags.split(',')]
                query = query.filter(
                    Recipe.recipe_tags.any(RecipeTag.tag_name.in_(tags))
                )
            
            if user_id:
                pass
            
            recipes = query.limit(limit).all()
            
            for recipe in recipes:
                check_result = self.check_recipe_for_user(recipe, user_id) if user_id else None
                
                replacements['recipes'].append({
                    'recipe': recipe.to_dict(),
                    'is_safe': check_result['is_safe'] if check_result else None,
                    'nutrition': recipe.nutrition.to_dict() if recipe.nutrition else None
                })
            
            if rule.example_recipe_id:
                example_recipe = Recipe.query.get(rule.example_recipe_id)
                if example_recipe:
                    replacements['example_recipe'] = example_recipe.to_dict()
            
            all_replacements.append(replacements)
        
        return all_replacements
    
    def generate_diet_plan_for_user(self, user_id: int, days: int = 7) -> Dict:
        user_conditions = self.get_user_conditions(user_id)
        
        if not user_conditions:
            return {
                'message': '用户未检测到慢病风险，无需特殊饮食计划',
                'user_conditions': []
            }
        
        all_forbidden = []
        all_restrictions = []
        
        for condition in user_conditions:
            for restriction in condition.get('restrictions', []):
                if restriction['type'] == 'ingredient':
                    all_forbidden.append({
                        'ingredient': restriction['ingredient_name'],
                        'condition': condition['condition_name'],
                        'level': restriction['restriction_level']
                    })
                elif restriction['type'] == 'nutrient':
                    all_restrictions.append({
                        'nutrient': restriction['nutrient_name'],
                        'limit': restriction.get('max_per_meal'),
                        'condition': condition['condition_name']
                    })
        
        safe_recipes_query = Recipe.query.filter(Recipe.is_active == True)
        
        if user_conditions:
            condition_codes = [c['condition_code'] for c in user_conditions]
            db_conditions = ChronicCondition.query.filter(
                ChronicCondition.condition_code.in_(condition_codes)
            ).all()
            
            if db_conditions:
                condition_ids = [c.id for c in db_conditions]
                forbidden_ings = ForbiddenIngredient.query.filter(
                    ForbiddenIngredient.condition_id.in_(condition_ids),
                    ForbiddenIngredient.restriction_level == 'forbidden'
                ).all()
                
                forbidden_names = [f.ingredient_name for f in forbidden_ings]
                
                if forbidden_names:
                    pass
        
        all_safe_recipes = safe_recipes_query.limit(50).all()
        
        verified_safe = []
        for recipe in all_safe_recipes:
            check = self.check_recipe_for_user(recipe, user_id)
            if check['is_safe']:
                verified_safe.append({
                    'recipe': recipe.to_dict(),
                    'nutrition': recipe.nutrition.to_dict() if recipe.nutrition else None
                })
        
        diet_plan = {
            'user_conditions': user_conditions,
            'forbidden_ingredients': all_forbidden,
            'nutrient_restrictions': all_restrictions,
            'guidelines': [c.get('guidelines') for c in user_conditions if c.get('guidelines')],
            'safe_recipes_available': len(verified_safe),
            'sample_days': []
        }
        
        import random
        meal_types = ['breakfast', 'lunch', 'dinner', 'snack']
        
        for day in range(1, days + 1):
            day_plan = {
                'day': day,
                'meals': []
            }
            
            for meal_type in meal_types:
                if verified_safe:
                    recipe = random.choice(verified_safe)
                    day_plan['meals'].append({
                        'meal_type': meal_type,
                        'recipe': recipe['recipe'],
                        'nutrition': recipe.get('nutrition')
                    })
            
            diet_plan['sample_days'].append(day_plan)
        
        return diet_plan
    
    def get_dietary_summary(self, user_id: int) -> Dict:
        user_conditions = self.get_user_conditions(user_id)
        
        if not user_conditions:
            return {
                'has_conditions': False,
                'message': '用户未检测到慢病风险，饮食建议以均衡营养为主'
            }
        
        all_forbidden = []
        all_recommended = []
        all_guidelines = []
        
        for condition in user_conditions:
            condition_info = self.CONDITIONS_CONFIG.get(condition['condition_code'], {})
            all_guidelines.append({
                'condition': condition['condition_name'],
                'guideline': condition_info.get('dietary_guidelines')
            })
            
            for restriction in condition.get('restrictions', []):
                if restriction['type'] == 'ingredient' and restriction['restriction_level'] == 'forbidden':
                    all_forbidden.append({
                        'ingredient': restriction['ingredient_name'],
                        'category': restriction.get('ingredient_category'),
                        'condition': condition['condition_name'],
                        'reason': restriction.get('reason')
                    })
        
        return {
            'has_conditions': True,
            'user_conditions': user_conditions,
            'forbidden_ingredients': all_forbidden,
            'dietary_guidelines': all_guidelines,
            'recommended_alternatives': self._get_recommended_alternatives(user_conditions)
        }
    
    def _get_recommended_alternatives(self, user_conditions: List[Dict]) -> List[Dict]:
        alternatives = []
        
        condition_codes = [c['condition_code'] for c in user_conditions]
        db_conditions = ChronicCondition.query.filter(
            ChronicCondition.condition_code.in_(condition_codes)
        ).all()
        
        if not db_conditions:
            return alternatives
        
        condition_ids = [c.id for c in db_conditions]
        
        replacement_rules = ReplacementRule.query.filter(
            ReplacementRule.condition_id.in_(condition_ids)
        ).order_by(ReplacementRule.priority.desc()).all()
        
        for rule in replacement_rules:
            condition = next((c for c in user_conditions 
                            if c['condition_code'] == rule.condition.condition_code), None)
            
            alternatives.append({
                'forbidden': rule.forbidden_ingredient,
                'replacement': rule.replacement_ingredient,
                'condition': condition['condition_name'] if condition else None,
                'reason': rule.replacement_reason
            })
        
        return alternatives


chronic_diet_service = ChronicDietService()
