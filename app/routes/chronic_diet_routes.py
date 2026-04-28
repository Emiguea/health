from flask import request, jsonify
from app.routes import api_blueprint
from app.extensions import db
from app.models.recipe import Recipe, RecipeNutrition
from app.models.chronic_condition import (
    ChronicCondition, ForbiddenIngredient, ReplacementRule
)
from app.utils.response import APIResponse
from app.utils.decorators import token_required
from app.services.chronic_diet_service import chronic_diet_service


@api_blueprint.route('/diet/check-recipe/<int:recipe_id>', methods=['GET'])
@token_required
def check_recipe_safety(current_user, recipe_id):
    recipe = Recipe.query.get(recipe_id)
    
    if not recipe:
        return jsonify(APIResponse.error('食谱不存在', 404)), 404
    
    check_result = chronic_diet_service.check_recipe_for_user(recipe, current_user.id)
    
    recipe_dict = recipe.to_dict()
    if recipe.ingredients:
        recipe_dict['ingredients'] = [ing.to_dict() for ing in recipe.ingredients]
    if recipe.nutrition:
        recipe_dict['nutrition'] = recipe.nutrition.to_dict()
    
    return jsonify(APIResponse.success({
        'recipe': recipe_dict,
        'safety_check': check_result
    }))


@api_blueprint.route('/diet/check-recipe/batch', methods=['POST'])
@token_required
@validate_json(required_fields=['recipe_ids'])
def check_recipes_batch(current_user):
    data = request.get_json()
    recipe_ids = data['recipe_ids']
    
    recipes = Recipe.query.filter(Recipe.id.in_(recipe_ids)).all()
    
    results = []
    for recipe in recipes:
        check_result = chronic_diet_service.check_recipe_for_user(recipe, current_user.id)
        results.append({
            'recipe_id': recipe.id,
            'recipe_name': recipe.name,
            'is_safe': check_result['is_safe'],
            'violations': check_result.get('violations', []),
            'warnings': check_result.get('warnings', []),
            'replacements': check_result.get('replacements', [])
        })
    
    safe_count = sum(1 for r in results if r['is_safe'])
    unsafe_count = len(results) - safe_count
    
    return jsonify(APIResponse.success({
        'results': results,
        'summary': {
            'total': len(results),
            'safe': safe_count,
            'unsafe': unsafe_count
        }
    }))


@api_blueprint.route('/diet/replacements', methods=['GET'])
@token_required
def get_ingredient_replacements(current_user):
    forbidden_ingredient = request.args.get('ingredient')
    condition_code = request.args.get('condition')
    limit = request.args.get('limit', 10, type=int)
    
    if not forbidden_ingredient:
        return jsonify(APIResponse.error('缺少 ingredient 参数', 400)), 400
    
    user_conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    if condition_code:
        conditions = [c for c in user_conditions if c['condition_code'] == condition_code]
    else:
        conditions = user_conditions
    
    if not conditions:
        return jsonify(APIResponse.success({
            'message': '用户未检测到慢病风险，无特定替代需求',
            'replacements': []
        }))
    
    all_replacements = []
    for condition in conditions:
        replacements = chronic_diet_service.get_replacement_recipes(
            forbidden_ingredient=forbidden_ingredient,
            condition_code=condition['condition_code'],
            user_id=current_user.id,
            limit=limit
        )
        all_replacements.extend(replacements)
    
    return jsonify(APIResponse.success({
        'forbidden_ingredient': forbidden_ingredient,
        'replacements': all_replacements
    }))


@api_blueprint.route('/diet/safe-recipes', methods=['GET'])
@token_required
def get_safe_recipes(current_user):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    search = request.args.get('search')
    cuisine_type = request.args.get('cuisine_type')
    
    user_conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    if not user_conditions:
        query = Recipe.query.filter(Recipe.is_active == True)
        if search:
            query = query.filter(
                Recipe.name.ilike(f'%{search}%') |
                Recipe.description.ilike(f'%{search}%')
            )
        if cuisine_type:
            query = query.filter(Recipe.cuisine_type == cuisine_type)
        
        pagination = query.paginate(page=page, per_page=page_size, error_out=False)
        recipes = [r.to_dict() for r in pagination.items]
        
        return jsonify(APIResponse.paginate(recipes, page, page_size, pagination.total))
    
    query = Recipe.query.filter(Recipe.is_active == True)
    if search:
        query = query.filter(
            Recipe.name.ilike(f'%{search}%') |
            Recipe.description.ilike(f'%{search}%')
        )
    if cuisine_type:
        query = query.filter(Recipe.cuisine_type == cuisine_type)
    
    all_recipes = query.limit(100).all()
    
    safe_recipes = []
    unsafe_recipes = []
    
    for recipe in all_recipes:
        check = chronic_diet_service.check_recipe_for_user(recipe, current_user.id)
        recipe_dict = recipe.to_dict()
        recipe_dict['nutrition'] = recipe.nutrition.to_dict() if recipe.nutrition else None
        
        if check['is_safe']:
            safe_recipes.append({
                'recipe': recipe_dict,
                'safety_check': check
            })
        else:
            unsafe_recipes.append({
                'recipe': recipe_dict,
                'safety_check': check
            })
    
    total = len(safe_recipes)
    start = (page - 1) * page_size
    end = start + page_size
    paginated = safe_recipes[start:end]
    
    return jsonify(APIResponse.success({
        'safe_recipes': paginated,
        'unsafe_samples': unsafe_recipes[:5],
        'user_conditions': user_conditions,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': total,
            'total_pages': (total + page_size - 1) // page_size
        },
        'stats': {
            'safe_count': len(safe_recipes),
            'unsafe_count': len(unsafe_recipes),
            'checked_count': len(all_recipes)
        }
    }))


@api_blueprint.route('/diet/plan', methods=['GET'])
@token_required
def get_diet_plan(current_user):
    days = request.args.get('days', 7, type=int)
    
    user_conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    if not user_conditions:
        return jsonify(APIResponse.success({
            'message': '用户未检测到慢病风险，建议均衡饮食',
            'user_conditions': []
        }))
    
    diet_plan = chronic_diet_service.generate_diet_plan_for_user(
        user_id=current_user.id,
        days=days
    )
    
    return jsonify(APIResponse.success(diet_plan))


@api_blueprint.route('/diet/summary', methods=['GET'])
@token_required
def get_diet_summary(current_user):
    summary = chronic_diet_service.get_dietary_summary(current_user.id)
    
    return jsonify(APIResponse.success(summary))


@api_blueprint.route('/diet/unsafe-recipes', methods=['GET'])
@token_required
def get_unsafe_recipes_examples(current_user):
    user_conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    if not user_conditions:
        return jsonify(APIResponse.success({
            'message': '用户未检测到慢病风险，无禁忌食谱',
            'examples': []
        }))
    
    all_recipes = Recipe.query.filter(Recipe.is_active == True).limit(50).all()
    
    unsafe_examples = []
    
    for recipe in all_recipes:
        check = chronic_diet_service.check_recipe_for_user(recipe, current_user.id)
        
        if not check['is_safe']:
            recipe_dict = recipe.to_dict()
            recipe_dict['nutrition'] = recipe.nutrition.to_dict() if recipe.nutrition else None
            
            unsafe_examples.append({
                'recipe': recipe_dict,
                'violations': check.get('violations', []),
                'replacements': check.get('replacements', [])
            })
            
            if len(unsafe_examples) >= 10:
                break
    
    return jsonify(APIResponse.success({
        'user_conditions': user_conditions,
        'unsafe_examples': unsafe_examples,
        'count': len(unsafe_examples)
    }))


@api_blueprint.route('/diet/nutrient-limits', methods=['GET'])
@token_required
def get_nutrient_limits(current_user):
    user_conditions = chronic_diet_service.get_user_conditions(current_user.id)
    
    if not user_conditions:
        return jsonify(APIResponse.success({
            'message': '用户未检测到慢病风险，建议参考一般膳食指南',
            'limits': []
        }))
    
    from app.models.chronic_condition import ChronicCondition, RestrictedNutrient
    
    condition_codes = [c['condition_code'] for c in user_conditions]
    db_conditions = ChronicCondition.query.filter(
        ChronicCondition.condition_code.in_(condition_codes)
    ).all()
    
    nutrient_limits = []
    for condition in db_conditions:
        nutrients = RestrictedNutrient.query.filter_by(
            condition_id=condition.id
        ).all()
        
        for nut in nutrients:
            nutrient_limits.append({
                'condition_code': condition.condition_code,
                'condition_name': condition.condition_name,
                'nutrient_name': nut.nutrient_name,
                'max_daily': nut.max_daily,
                'max_per_meal': nut.max_per_meal,
                'unit': nut.unit,
                'reason': nut.restriction_reason,
                'tips': nut.tips
            })
    
    return jsonify(APIResponse.success({
        'user_conditions': user_conditions,
        'nutrient_limits': nutrient_limits
    }))
