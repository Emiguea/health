from flask import request, jsonify
from sqlalchemy import func
from app.routes import api_blueprint
from app.extensions import db
from app.models.recommendation import Favorite, UserPreference
from app.utils.response import APIResponse
from app.utils.decorators import token_required
from app.services.recommendation_engine import recommendation_engine


@api_blueprint.route('/favorites', methods=['GET'])
@token_required
def get_favorites(current_user):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    query = Favorite.query.filter_by(user_id=current_user.id)
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    favorites = []
    for fav in pagination.items:
        fav_dict = fav.to_dict()
        if fav.recipe:
            fav_dict['recipe'] = fav.recipe.to_dict()
            if fav.recipe.nutrition:
                fav_dict['recipe']['nutrition'] = fav.recipe.nutrition.to_dict()
        favorites.append(fav_dict)
    
    return jsonify(APIResponse.paginate(
        favorites, page, page_size, pagination.total
    ))


@api_blueprint.route('/favorites/<int:recipe_id>', methods=['POST'])
@token_required
def add_favorite(current_user, recipe_id):
    existing = Favorite.query.filter_by(
        user_id=current_user.id,
        recipe_id=recipe_id
    ).first()
    
    if existing:
        return jsonify(APIResponse.error('已收藏该食谱', 400)), 400
    
    favorite = Favorite(
        user_id=current_user.id,
        recipe_id=recipe_id
    )
    db.session.add(favorite)
    
    recommendation_engine.update_user_preference_from_interaction(
        user_id=current_user.id,
        recipe_id=recipe_id,
        interaction_type='favorite'
    )
    
    db.session.commit()
    
    return jsonify(APIResponse.success(favorite.to_dict(), '收藏成功')), 201


@api_blueprint.route('/favorites/<int:recipe_id>', methods=['DELETE'])
@token_required
def remove_favorite(current_user, recipe_id):
    favorite = Favorite.query.filter_by(
        user_id=current_user.id,
        recipe_id=recipe_id
    ).first()
    
    if not favorite:
        return jsonify(APIResponse.error('未收藏该食谱', 404)), 404
    
    db.session.delete(favorite)
    db.session.commit()
    
    return jsonify(APIResponse.success(None, '取消收藏成功'))


@api_blueprint.route('/favorites/check/<int:recipe_id>', methods=['GET'])
@token_required
def check_favorite(current_user, recipe_id):
    existing = Favorite.query.filter_by(
        user_id=current_user.id,
        recipe_id=recipe_id
    ).first()
    
    return jsonify(APIResponse.success({
        'is_favorite': existing is not None
    }))
