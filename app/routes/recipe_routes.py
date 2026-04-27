from flask import request, jsonify
from sqlalchemy import func, and_
from app.routes import api_blueprint
from app.extensions import db
from app.models.recipe import Recipe, RecipeNutrition, RecipeTag, RecipeIngredient
from app.models.recommendation import Favorite, Feedback
from app.utils.response import APIResponse
from app.utils.decorators import token_required
from app.services.hdfs_service import hdfs_service
from app.services.recommendation_engine import recommendation_engine


@api_blueprint.route('/recipes', methods=['GET'])
def get_recipes():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    search = request.args.get('search')
    cuisine_type = request.args.get('cuisine_type')
    difficulty = request.args.get('difficulty')
    
    query = Recipe.query.filter_by(is_active=True)
    
    if search:
        query = query.filter(
            Recipe.name.ilike(f'%{search}%') |
            Recipe.description.ilike(f'%{search}%')
        )
    
    if cuisine_type:
        query = query.filter(Recipe.cuisine_type == cuisine_type)
    
    if difficulty:
        query = query.filter(Recipe.difficulty == difficulty)
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    recipes = [recipe.to_dict() for recipe in pagination.items]
    
    return jsonify(APIResponse.paginate(
        recipes, page, page_size, pagination.total
    ))


@api_blueprint.route('/recipes/<int:recipe_id>', methods=['GET'])
def get_recipe_detail(recipe_id):
    recipe = Recipe.query.get(recipe_id)
    
    if not recipe:
        return jsonify(APIResponse.error('食谱不存在', 404)), 404
    
    recipe_dict = recipe.to_dict()
    
    if recipe.ingredients:
        recipe_dict['ingredients'] = [ing.to_dict() for ing in recipe.ingredients]
    
    if recipe.nutrition:
        recipe_dict['nutrition'] = recipe.nutrition.to_dict()
    
    if recipe.recipe_tags:
        recipe_dict['tags'] = [tag.tag_name for tag in recipe.recipe_tags]
    
    avg_rating = db.session.query(
        func.avg(Feedback.rating)
    ).filter(Feedback.recipe_id == recipe_id).scalar()
    recipe_dict['avg_rating'] = float(avg_rating) if avg_rating else None
    
    favorite_count = db.session.query(
        func.count(Favorite.id)
    ).filter(Favorite.recipe_id == recipe_id).scalar()
    recipe_dict['favorite_count'] = favorite_count
    
    return jsonify(APIResponse.success(recipe_dict))


@api_blueprint.route('/recipes', methods=['POST'])
@token_required
def create_recipe(current_user):
    data = request.get_json()
    
    try:
        recipe = hdfs_service.create_recipe(data)
        return jsonify(APIResponse.success(recipe.to_dict(), '食谱创建成功')), 201
    except Exception as e:
        db.session.rollback()
        return jsonify(APIResponse.error(f'创建食谱失败: {str(e)}', 500)), 500


@api_blueprint.route('/recipes/filter/nutrition', methods=['GET'])
def filter_by_nutrition():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    min_calories = request.args.get('min_calories', type=float)
    max_calories = request.args.get('max_calories', type=float)
    min_protein = request.args.get('min_protein', type=float)
    max_fat = request.args.get('max_fat', type=float)
    max_carbs = request.args.get('max_carbs', type=float)
    min_fiber = request.args.get('min_fiber', type=float)
    max_sugar = request.args.get('max_sugar', type=float)
    
    query = db.session.query(Recipe).join(RecipeNutrition)
    query = query.filter(Recipe.is_active == True)
    
    if min_calories is not None:
        query = query.filter(RecipeNutrition.calories >= min_calories)
    if max_calories is not None:
        query = query.filter(RecipeNutrition.calories <= max_calories)
    if min_protein is not None:
        query = query.filter(RecipeNutrition.protein >= min_protein)
    if max_fat is not None:
        query = query.filter(RecipeNutrition.fat <= max_fat)
    if max_carbs is not None:
        query = query.filter(RecipeNutrition.carbohydrates <= max_carbs)
    if min_fiber is not None:
        query = query.filter(RecipeNutrition.fiber >= min_fiber)
    if max_sugar is not None:
        query = query.filter(RecipeNutrition.sugar <= max_sugar)
    
    total = query.count()
    recipes = query.offset((page - 1) * page_size).limit(page_size).all()
    
    recipes_with_nutrition = []
    for recipe in recipes:
        recipe_dict = recipe.to_dict()
        if recipe.nutrition:
            recipe_dict['nutrition'] = recipe.nutrition.to_dict()
        recipes_with_nutrition.append(recipe_dict)
    
    return jsonify(APIResponse.paginate(
        recipes_with_nutrition, page, page_size, total
    ))


@api_blueprint.route('/recipes/filter/goals', methods=['GET'])
@token_required
def filter_by_goals(current_user):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    dietary_goals = current_user.dietary_goals or ''
    health_conditions = current_user.health_conditions or ''
    
    query = db.session.query(Recipe).join(RecipeNutrition)
    query = query.filter(Recipe.is_active == True)
    
    if '减肥' in dietary_goals or '减脂' in dietary_goals:
        query = query.filter(
            RecipeNutrition.calories <= 500,
            RecipeNutrition.fat <= 20
        )
    
    if '增肌' in dietary_goals:
        query = query.filter(
            RecipeNutrition.protein >= 30,
            RecipeNutrition.calories >= 400
        )
    
    if '高血压' in health_conditions:
        query = query.filter(RecipeNutrition.sodium <= 500)
    
    if '糖尿病' in health_conditions:
        query = query.filter(
            RecipeNutrition.sugar <= 10,
            RecipeNutrition.carbohydrates <= 50
        )
    
    if '高血脂' in health_conditions:
        query = query.filter(RecipeNutrition.cholesterol <= 100)
    
    total = query.count()
    recipes = query.offset((page - 1) * page_size).limit(page_size).all()
    
    recipes_with_goals = []
    for recipe in recipes:
        recipe_dict = recipe.to_dict()
        if recipe.nutrition:
            recipe_dict['nutrition'] = recipe.nutrition.to_dict()
        recipes_with_goals.append(recipe_dict)
    
    return jsonify(APIResponse.paginate(
        recipes_with_goals, page, page_size, total
    ))
