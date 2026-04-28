from flask import Blueprint

api_blueprint = Blueprint('api', __name__)

from app.routes.user_routes import *
from app.routes.recipe_routes import *
from app.routes.recommendation_routes import *
from app.routes.preference_routes import *
from app.routes.favorite_routes import *
from app.routes.feedback_routes import *
from app.routes.health_data_routes import *
from app.routes.chronic_diet_routes import *
