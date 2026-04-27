from flask import request, jsonify
from sqlalchemy import func
from app.routes import api_blueprint
from app.extensions import db
from app.models.recommendation import Feedback
from app.utils.response import APIResponse
from app.utils.decorators import validate_json, token_required
from app.services.recommendation_engine import recommendation_engine


@api_blueprint.route('/feedbacks', methods=['POST'])
@token_required
@validate_json(required_fields=['recipe_id', 'rating'])
def submit_feedback(current_user):
    data = request.get_json()
    recipe_id = data['recipe_id']
    rating = data['rating']
    comment = data.get('comment')
    feedback_type = data.get('feedback_type', 'general')
    
    if rating < 1 or rating > 5:
        return jsonify(APIResponse.error('评分必须在1-5之间', 400)), 400
    
    existing = Feedback.query.filter_by(
        user_id=current_user.id,
        recipe_id=recipe_id
    ).first()
    
    if existing:
        existing.rating = rating
        existing.comment = comment
        existing.feedback_type = feedback_type
        db.session.commit()
    else:
        feedback = Feedback(
            user_id=current_user.id,
            recipe_id=recipe_id,
            rating=rating,
            comment=comment,
            feedback_type=feedback_type
        )
        db.session.add(feedback)
    
    interaction_type = 'feedback_positive' if rating >= 4 else 'feedback_negative'
    recommendation_engine.update_user_preference_from_interaction(
        user_id=current_user.id,
        recipe_id=recipe_id,
        interaction_type=interaction_type,
        rating=rating
    )
    
    db.session.commit()
    
    return jsonify(APIResponse.success(None, '反馈提交成功'))


@api_blueprint.route('/feedbacks/recipe/<int:recipe_id>', methods=['GET'])
def get_recipe_feedbacks(recipe_id):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    query = Feedback.query.filter_by(recipe_id=recipe_id)
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    feedbacks = []
    for fb in pagination.items:
        fb_dict = fb.to_dict()
        if fb.user:
            fb_dict['user'] = {
                'id': fb.user.id,
                'username': fb.user.username
            }
        feedbacks.append(fb_dict)
    
    avg_rating = db.session.query(
        func.avg(Feedback.rating)
    ).filter(Feedback.recipe_id == recipe_id).scalar()
    
    rating_distribution = db.session.query(
        Feedback.rating,
        func.count(Feedback.id).label('count')
    ).filter(Feedback.recipe_id == recipe_id).group_by(Feedback.rating).all()
    
    return jsonify(APIResponse.success({
        'feedbacks': feedbacks,
        'pagination': {
            'page': page,
            'page_size': page_size,
            'total': pagination.total
        },
        'statistics': {
            'avg_rating': float(avg_rating) if avg_rating else None,
            'rating_distribution': {
                str(r.rating): r.count for r in rating_distribution
            }
        }
    }))


@api_blueprint.route('/feedbacks/my', methods=['GET'])
@token_required
def get_my_feedbacks(current_user):
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 20, type=int)
    
    query = Feedback.query.filter_by(user_id=current_user.id)
    
    pagination = query.paginate(page=page, per_page=page_size, error_out=False)
    
    feedbacks = []
    for fb in pagination.items:
        fb_dict = fb.to_dict()
        if fb.recipe:
            fb_dict['recipe'] = fb.recipe.to_dict()
        feedbacks.append(fb_dict)
    
    return jsonify(APIResponse.paginate(
        feedbacks, page, page_size, pagination.total
    ))
