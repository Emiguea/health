from mrjob.job import MRJob
from mrjob.step import MRStep
import json
from collections import defaultdict


class MRUserPreferenceAnalysis(MRJob):
    
    def steps(self):
        return [
            MRStep(mapper=self.mapper_extract_interactions,
                   reducer=self.reducer_aggregate_preferences),
            MRStep(reducer=self.reducer_calculate_scores)
        ]
    
    def mapper_extract_interactions(self, _, line):
        try:
            data = json.loads(line)
            
            user_id = data.get('user_id')
            recipe_id = data.get('recipe_id')
            interaction_type = data.get('interaction_type')
            rating = data.get('rating')
            ingredients = data.get('ingredients', [])
            
            if not user_id or not ingredients:
                return
            
            score_multiplier = {
                'view': 0.1,
                'favorite': 0.5,
                'feedback_positive': 0.8,
                'feedback_negative': -0.3
            }
            
            base_score = score_multiplier.get(interaction_type, 0.1)
            
            if rating and interaction_type == 'feedback_positive':
                base_score = base_score * (rating / 5.0)
            elif rating and interaction_type == 'feedback_negative':
                base_score = base_score * ((6 - rating) / 5.0)
            
            for ingredient in ingredients:
                yield (user_id, ingredient), {
                    'score': base_score,
                    'count': 1
                }
                
        except json.JSONDecodeError:
            pass
    
    def reducer_aggregate_preferences(self, key, values):
        user_id, ingredient = key
        total_score = 0.0
        total_count = 0
        
        for value in values:
            total_score += value.get('score', 0)
            total_count += value.get('count', 0)
        
        yield user_id, {
            'ingredient': ingredient,
            'score': total_score,
            'count': total_count
        }
    
    def reducer_calculate_scores(self, user_id, values):
        preferences = []
        
        for value in values:
            preferences.append(value)
        
        if preferences:
            total_count = sum(p['count'] for p in preferences)
            
            for pref in preferences:
                normalized_score = pref['score'] / max(total_count, 1)
                normalized_score = max(min(normalized_score, 5.0), -5.0)
                
                yield user_id, {
                    'ingredient': pref['ingredient'],
                    'preference_score': normalized_score,
                    'frequency': pref['count'],
                    'raw_score': pref['score']
                }


if __name__ == '__main__':
    MRUserPreferenceAnalysis.run()
