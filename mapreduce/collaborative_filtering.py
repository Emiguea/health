from mrjob.job import MRJob
from mrjob.step import MRStep
import json
import math
from collections import defaultdict


class MRCollaborativeFiltering(MRJob):
    
    def steps(self):
        return [
            MRStep(mapper=self.mapper_extract_ratings,
                   reducer=self.reducer_group_by_user),
            MRStep(mapper=self.mapper_item_pairs,
                   reducer=self.reducer_calculate_similarity),
            MRStep(reducer=self.reducer_generate_recommendations)
        ]
    
    def mapper_extract_ratings(self, _, line):
        try:
            data = json.loads(line)
            
            user_id = data.get('user_id')
            recipe_id = data.get('recipe_id')
            rating = data.get('rating')
            interaction_type = data.get('interaction_type')
            
            if not user_id or not recipe_id:
                return
            
            if rating is None:
                if interaction_type == 'favorite':
                    rating = 5.0
                elif interaction_type == 'view':
                    rating = 3.0
                else:
                    rating = 3.0
            
            yield user_id, {
                'recipe_id': recipe_id,
                'rating': rating
            }
            
        except json.JSONDecodeError:
            pass
    
    def reducer_group_by_user(self, user_id, values):
        user_ratings = []
        
        for value in values:
            user_ratings.append({
                'recipe_id': value['recipe_id'],
                'rating': value['rating']
            })
        
        if len(user_ratings) >= 1:
            ratings_dict = {r['recipe_id']: r['rating'] for r in user_ratings}
            mean_rating = sum(r['rating'] for r in user_ratings) / len(user_ratings)
            
            yield 'all_users', {
                'user_id': user_id,
                'ratings': ratings_dict,
                'mean_rating': mean_rating
            }
    
    def mapper_item_pairs(self, key, value):
        if key == 'all_users':
            user_id = value['user_id']
            ratings = value['ratings']
            mean_rating = value['mean_rating']
            
            recipe_ids = sorted(ratings.keys())
            
            for i, recipe_a in enumerate(recipe_ids):
                rating_a = ratings[recipe_a]
                normalized_a = rating_a - mean_rating
                
                yield recipe_a, {
                    'type': 'rating',
                    'user_id': user_id,
                    'rating': rating_a,
                    'normalized': normalized_a
                }
                
                for recipe_b in recipe_ids[i+1:]:
                    rating_b = ratings[recipe_b]
                    normalized_b = rating_b - mean_rating
                    
                    pair_key = tuple(sorted([recipe_a, recipe_b]))
                    
                    yield pair_key, {
                        'type': 'pair',
                        'user_id': user_id,
                        'rating_a': rating_a,
                        'rating_b': rating_b,
                        'normalized_a': normalized_a,
                        'normalized_b': normalized_b
                    }
    
    def reducer_calculate_similarity(self, key, values):
        if isinstance(key, tuple):
            recipe_a, recipe_b = key
            
            dot_product = 0.0
            norm_a = 0.0
            norm_b = 0.0
            common_users = 0
            
            for value in values:
                if value.get('type') == 'pair':
                    norm_a += value['normalized_a'] ** 2
                    norm_b += value['normalized_b'] ** 2
                    dot_product += value['normalized_a'] * value['normalized_b']
                    common_users += 1
            
            if common_users >= 2:
                denominator = math.sqrt(norm_a) * math.sqrt(norm_b)
                
                if denominator > 0:
                    similarity = dot_product / denominator
                    similarity = max(min(similarity, 1.0), -1.0)
                    
                    yield recipe_a, {
                        'type': 'similarity',
                        'other_recipe': recipe_b,
                        'similarity': similarity,
                        'common_users': common_users
                    }
                    
                    yield recipe_b, {
                        'type': 'similarity',
                        'other_recipe': recipe_a,
                        'similarity': similarity,
                        'common_users': common_users
                    }
        else:
            recipe_id = key
            
            user_ratings = []
            similar_items = []
            
            for value in values:
                if value.get('type') == 'rating':
                    user_ratings.append({
                        'user_id': value['user_id'],
                        'rating': value['rating']
                    })
                elif value.get('type') == 'similarity':
                    similar_items.append({
                        'other_recipe': value['other_recipe'],
                        'similarity': value['similarity'],
                        'common_users': value['common_users']
                    })
            
            if similar_items:
                similar_items.sort(key=lambda x: x['similarity'], reverse=True)
                
                for rating in user_ratings:
                    user_id = rating['user_id']
                    user_rating = rating['rating']
                    
                    for similar in similar_items[:10]:
                        if similar['similarity'] > 0:
                            yield user_id, {
                                'recipe_id': similar['other_recipe'],
                                'similarity': similar['similarity'],
                                'user_rating': user_rating,
                                'rated_recipe': recipe_id
                            }
    
    def reducer_generate_recommendations(self, user_id, values):
        recommendations = defaultdict(lambda: {
            'weighted_sum': 0.0,
            'similarity_sum': 0.0,
            'supporting_recipes': []
        })
        
        for value in values:
            recipe_id = value['recipe_id']
            similarity = value['similarity']
            user_rating = value['user_rating']
            rated_recipe = value['rated_recipe']
            
            rec = recommendations[recipe_id]
            rec['weighted_sum'] += similarity * user_rating
            rec['similarity_sum'] += abs(similarity)
            rec['supporting_recipes'].append({
                'recipe_id': rated_recipe,
                'similarity': similarity,
                'rating': user_rating
            })
        
        final_recommendations = []
        
        for recipe_id, rec in recommendations.items():
            if rec['similarity_sum'] > 0:
                predicted_rating = rec['weighted_sum'] / rec['similarity_sum']
                
                final_recommendations.append({
                    'recipe_id': recipe_id,
                    'predicted_rating': predicted_rating,
                    'confidence': rec['similarity_sum'] / len(rec['supporting_recipes']) if rec['supporting_recipes'] else 0,
                    'supporting_count': len(rec['supporting_recipes'])
                })
        
        final_recommendations.sort(key=lambda x: x['predicted_rating'], reverse=True)
        
        yield user_id, {
            'recommendations': final_recommendations[:20]
        }


if __name__ == '__main__':
    MRCollaborativeFiltering.run()
