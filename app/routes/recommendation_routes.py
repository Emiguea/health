from flask import request, jsonify
from app.routes import api_blueprint
from app.utils.response import APIResponse
from app.utils.decorators import token_required
from app.services.recommendation_engine import recommendation_engine
from app.services.recommendation_service import collaborative_service


@api_blueprint.route('/recommendations', methods=['GET'])
@token_required
def get_personalized_recommendations(current_user):
    use_cache = request.args.get('use_cache', 'true').lower() == 'true'
    
    recommendations = recommendation_engine.get_personalized_recommendations(
        user_id=current_user.id,
        use_cache=use_cache
    )
    
    return jsonify(APIResponse.success({
        'recommendations': recommendations,
        'count': len(recommendations)
    }))


@api_blueprint.route('/recommendations/similar-users', methods=['GET'])
@token_required
def get_similar_users_recommendations(current_user):
    top_n = request.args.get('top_n', 10, type=int)
    
    similar_users = collaborative_service.find_similar_users(
        user_id=current_user.id,
        top_n=top_n
    )
    
    recommendations = recommendation_engine.get_similar_users_recommendations(
        user_id=current_user.id,
        top_n=top_n
    )
    
    return jsonify(APIResponse.success({
        'similar_users': similar_users,
        'recommendations': recommendations
    }))


@api_blueprint.route('/recommendations/recipe/<int:recipe_id>', methods=['GET'])
@token_required
def get_similar_recipes(current_user, recipe_id):
    top_n = request.args.get('top_n', 10, type=int)
    
    similar_recipes = collaborative_service.get_item_based_recommendations(
        user_id=current_user.id,
        recipe_id=recipe_id,
        top_n=top_n
    )
    
    return jsonify(APIResponse.success({
        'similar_recipes': similar_recipes,
        'based_on_recipe_id': recipe_id
    }))


@api_blueprint.route('/recommendations/refresh', methods=['POST'])
@token_required
def refresh_recommendations(current_user):
    recommendations = recommendation_engine.get_personalized_recommendations(
        user_id=current_user.id,
        use_cache=False
    )
    
    return jsonify(APIResponse.success({
        'message': '推荐结果已刷新',
        'recommendations': recommendations
    }))


@api_blueprint.route('/recommendations/preferences', methods=['GET'])
@token_required
def get_user_preferences(current_user):
    from app.models.recommendation import UserPreference
    
    preferences = UserPreference.query.filter_by(
        user_id=current_user.id
    ).order_by(UserPreference.preference_score.desc()).limit(20).all()
    
    return jsonify(APIResponse.success({
        'preferences': [p.to_dict() for p in preferences]
    }))
