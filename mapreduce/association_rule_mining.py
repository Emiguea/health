from mrjob.job import MRJob
from mrjob.step import MRStep
import json
from itertools import combinations
from collections import defaultdict


class MRAssociationRuleMining(MRJob):
    
    def configure_args(self):
        super(MRAssociationRuleMining, self).configure_args()
        self.add_passthru_arg('--min-support', type=float, default=0.1,
                              help='Minimum support threshold')
        self.add_passthru_arg('--min-confidence', type=float, default=0.5,
                              help='Minimum confidence threshold')
        self.add_passthru_arg('--min-lift', type=float, default=1.0,
                              help='Minimum lift threshold')
    
    def steps(self):
        return [
            MRStep(mapper=self.mapper_get_transactions,
                   combiner=self.combiner_count_items),
            MRStep(reducer=self.reducer_find_frequent_items),
            MRStep(mapper=self.mapper_generate_pairs,
                   reducer=self.reducer_count_pairs),
            MRStep(reducer=self.reducer_generate_rules)
        ]
    
    def __init__(self, *args, **kwargs):
        super(MRAssociationRuleMining, self).__init__(*args, **kwargs)
        self.frequent_items = {}
        self.transaction_count = 0
    
    def mapper_get_transactions(self, _, line):
        try:
            data = json.loads(line)
            ingredients = data.get('ingredients', [])
            
            if ingredients and len(ingredients) >= 2:
                ingredients = sorted(set(ingredients))
                self.increment_counter('association', 'transactions', 1)
                
                for ingredient in ingredients:
                    yield ingredient, 1
                
                yield None, {'ingredients': ingredients}
                
        except json.JSONDecodeError:
            pass
    
    def combiner_count_items(self, key, values):
        if key is None:
            for value in values:
                yield None, value
        else:
            yield key, sum(values)
    
    def reducer_find_frequent_items(self, key, values):
        if key is None:
            transactions = []
            for value in values:
                if isinstance(value, dict) and 'ingredients' in value:
                    transactions.append(value['ingredients'])
            
            self.transaction_count = len(transactions)
            self.increment_counter('association', 'total_transactions', self.transaction_count)
            
            for transaction in transactions:
                yield None, {'transaction': transaction}
        else:
            item = key
            count = sum(values)
            support = count / self.options.min_support if hasattr(self, 'options') else count
            
            self.frequent_items[item] = count
            
            yield item, {
                'count': count,
                'support': count
            }
    
    def mapper_generate_pairs(self, key, value):
        if key is None:
            transaction = value.get('transaction', [])
            if len(transaction) >= 2:
                for item_pair in combinations(sorted(transaction), 2):
                    yield item_pair, 1
                
                for item in transaction:
                    yield ('single', item), 1
    
    def reducer_count_pairs(self, key, values):
        if isinstance(key, tuple) and len(key) == 2:
            if key[0] == 'single':
                item = key[1]
                count = sum(values)
                yield ('single', item), count
            else:
                item_a, item_b = key
                count = sum(values)
                yield ('pair', (item_a, item_b)), count
    
    def reducer_generate_rules(self, key, values):
        pair_counts = {}
        single_counts = {}
        
        for key_tuple, count in values:
            if key_tuple[0] == 'pair':
                pair_counts[key_tuple[1]] = count
            elif key_tuple[0] == 'single':
                single_counts[key_tuple[1]] = count
        
        total_transactions = max(single_counts.values()) if single_counts else 1
        
        for (item_a, item_b), pair_count in pair_counts.items():
            if item_a in single_counts and item_b in single_counts:
                support = pair_count / total_transactions
                
                confidence_ab = pair_count / single_counts[item_a] if single_counts[item_a] > 0 else 0
                confidence_ba = pair_count / single_counts[item_b] if single_counts[item_b] > 0 else 0
                
                support_b = single_counts[item_b] / total_transactions if total_transactions > 0 else 0
                lift_ab = confidence_ab / support_b if support_b > 0 else 0
                
                support_a = single_counts[item_a] / total_transactions if total_transactions > 0 else 0
                lift_ba = confidence_ba / support_a if support_a > 0 else 0
                
                if (support >= self.options.min_support and 
                    confidence_ab >= self.options.min_confidence and
                    lift_ab >= self.options.min_lift):
                    yield item_a, {
                        'consequent': item_b,
                        'support': support,
                        'confidence': confidence_ab,
                        'lift': lift_ab,
                        'antecedent_count': single_counts[item_a],
                        'consequent_count': single_counts[item_b],
                        'pair_count': pair_count
                    }
                
                if (support >= self.options.min_support and 
                    confidence_ba >= self.options.min_confidence and
                    lift_ba >= self.options.min_lift and
                    item_a != item_b):
                    yield item_b, {
                        'consequent': item_a,
                        'support': support,
                        'confidence': confidence_ba,
                        'lift': lift_ba,
                        'antecedent_count': single_counts[item_b],
                        'consequent_count': single_counts[item_a],
                        'pair_count': pair_count
                    }


if __name__ == '__main__':
    MRAssociationRuleMining.run()
