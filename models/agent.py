import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
import random
from collections import defaultdict

class ActionType(Enum):
    DIPLOMACY = "diplomacy"
    MILITARY_BUILDUP = "military_buildup"
    SANCTIONS = "sanctions"
    CYBER_ATTACK = "cyber_attack"
    TRADE_AGREEMENT = "trade_agreement"
    ALLIANCE_FORMATION = "alliance_formation"
    ESPIONAGE = "espionage"
    NO_ACTION = "no_action"

@dataclass
class ResourceWeights:
    military: float = 0.4
    economy: float = 0.3
    stability: float = 0.2
    alliances: float = 0.1
    technology: float = 0.1
    intelligence: float = 0.1

class CountryAgent:
    def __init__(self, name: str, resources: Dict[str, float], weights: Optional[ResourceWeights] = None):
        self.name = name
        self.resources = {
            'military': resources.get('military', 0.0),
            'economy': resources.get('economy', 0.0),
            'stability': resources.get('stability', 1.0),
            'alliances': resources.get('alliances', 0.0),
            'technology': resources.get('technology', 0.0),
            'intelligence': resources.get('intelligence', 0.0),
            'energy': resources.get('energy', 0.5),  # Energy resources
            'population': resources.get('population', 0.5)  # Population size/health
        }
        self.weights = weights or ResourceWeights()
        self.action_history = []
        self.relationships = {}  # Track relationships with other countries
        self.policy = self._initialize_policy()
        self.q_table = defaultdict(lambda: np.zeros(len(ActionType)))  # For Q-learning
        self.learning_rate = 0.1
        self.discount_factor = 0.95
        self.exploration_rate = 0.3
        self.previous_state = None
        self.previous_action = None
        
    def _initialize_policy(self) -> Dict[str, float]:
        """Initialize the policy for action selection."""
        return {
            ActionType.DIPLOMACY: 0.2,
            ActionType.MILITARY_BUILDUP: 0.2,
            ActionType.SANCTIONS: 0.15,
            ActionType.CYBER_ATTACK: 0.1,
            ActionType.TRADE_AGREEMENT: 0.15,
            ActionType.ALLIANCE_FORMATION: 0.1,
            ActionType.ESPIONAGE: 0.05,
            ActionType.NO_ACTION: 0.05
        }

    def get_state_representation(self, target: Optional['CountryAgent'] = None) -> str:
        """Convert current state to a string representation for Q-learning."""
        if not target:
            return f"{self.name}_general"
        
        # Create a simplified state representation
        rel_status = "allied" if self.relationships.get(target.name, 0) > 0.7 else "neutral" if self.relationships.get(target.name, 0) > 0.3 else "hostile"
        mil_diff = "stronger" if self.resources['military'] > target.resources['military'] * 1.2 else "weaker"
        return f"{self.name}_{target.name}_{rel_status}_{mil_diff}"

    def learn_from_experience(self, reward: float, new_state: str):
        """Update Q-values based on the reward received from the last action."""
        if self.previous_state is None or self.previous_action is None:
            return
            
        old_value = self.q_table[self.previous_state][self.previous_action.value]
        next_max = np.max(self.q_table[new_state])
        new_value = (1 - self.learning_rate) * old_value + self.learning_rate * (reward + self.discount_factor * next_max)
        self.q_table[self.previous_state][self.previous_action.value] = new_value

    def calculate_utility(self, action: ActionType, target: Optional['CountryAgent'] = None) -> float:
        """Calculate the utility of taking a given action."""
        base_utility = 0.0
        
        if action == ActionType.DIPLOMACY:
            base_utility = (self.weights.alliances * 0.7 + 
                          self.weights.economy * 0.3)
            if target:
                base_utility *= (1 + self.relationships.get(target.name, 0))
                
        elif action == ActionType.MILITARY_BUILDUP:
            base_utility = (self.weights.military * 0.7 + 
                          self.weights.stability * 0.3)
            if target and self.relationships.get(target.name, 0) < 0.3:
                base_utility *= 1.2  # More likely to build military if relations are poor
                
        elif action == ActionType.SANCTIONS:
            if target:
                target_vulnerability = (1 - target.resources['economy']) * 0.5 + \
                                     (1 - target.resources['stability']) * 0.5
                base_utility = (self.weights.economy * 0.4 + 
                              target_vulnerability * 0.6)
                
        elif action == ActionType.CYBER_ATTACK:
            if target:
                target_vulnerability = (1 - target.resources['technology']) * 0.5 + \
                                     (1 - target.resources['intelligence']) * 0.5
                base_utility = (self.weights.military * 0.5 + 
                              target_vulnerability * 0.5)
                
        elif action == ActionType.TRADE_AGREEMENT:
            if target:
                economic_compatibility = 1 - abs(self.resources['economy'] - target.resources['economy'])
                base_utility = (self.weights.economy * 0.8 + 
                              economic_compatibility * 0.2) * (1 + self.relationships.get(target.name, 0))
                
        elif action == ActionType.ALLIANCE_FORMATION:
            if target and self.relationships.get(target.name, 0) > 0.6:
                shared_threats = sum(1 for c, rel in self.relationships.items() 
                                   if rel < 0.3 and c in target.relationships and target.relationships[c] < 0.3)
                base_utility = (self.weights.alliances * 0.7 + 
                              (shared_threats * 0.3)) * self.relationships.get(target.name, 0)
                
        elif action == ActionType.ESPIONAGE:
            if target and target.resources['intelligence'] < 0.7:
                base_utility = (self.weights.intelligence * 0.6 + 
                              (1 - target.resources['intelligence']) * 0.4)
        
        # Add some randomness to prevent deterministic behavior
        base_utility *= random.uniform(0.9, 1.1)
        return max(0, min(1, base_utility))
    
    def choose_action(self, possible_actions: List[ActionType], target: Optional['CountryAgent'] = None) -> ActionType:
        """Choose an action using an epsilon-greedy policy."""
        if not possible_actions:
            return ActionType.NO_ACTION
            
        # Convert string actions to ActionType if needed
        possible_actions = [ActionType(action) if isinstance(action, str) else action 
                           for action in possible_actions]
        
        # Epsilon-greedy action selection
        if random.random() < self.exploration_rate:
            # Exploration: choose randomly
            chosen_action = random.choice(possible_actions)
        else:
            # Exploitation: choose based on policy and Q-values
            state = self.get_state_representation(target)
            action_values = {}
            
            for action in possible_actions:
                # Combine policy-based and learned Q-values
                policy_weight = 0.7  # How much to weight the policy vs learned values
                q_value = self.q_table[state][action.value]
                policy_value = self.policy.get(action, 0.1)
                action_values[action] = (policy_weight * policy_value + 
                                       (1 - policy_weight) * q_value)
            
            # Choose action with highest combined value
            chosen_action = max(action_values.items(), key=lambda x: x[1])[0]
        
        # Store for learning
        self.previous_state = self.get_state_representation(target)
        self.previous_action = chosen_action
        
        # Log the action
        self.action_history.append((chosen_action.value, target.name if target else None))
        return chosen_action
    
    def update_resources(self, resource_changes: Dict[str, float]):
        """Update the agent's resources based on action outcomes."""
        for resource, change in resource_changes.items():
            if resource in self.resources:
                self.resources[resource] = max(0, min(1, self.resources[resource] + change))
    
    def update_relationship(self, other_country: str, change: float):
        """Update relationship with another country."""
        if other_country not in self.relationships:
            self.relationships[other_country] = 0.5  # Neutral starting point
        
        # Apply change with some resistance to extreme values
        current = self.relationships[other_country]
        if change > 0:
            # Diminishing returns for positive changes
            self.relationships[other_country] = min(1.0, current + change * (1 - current * 0.8))
        else:
            # Resistance to negative changes when relationship is good
            resistance = current * 0.5
            self.relationships[other_country] = max(0.0, current + change * (1 - resistance))
    
    def get_relationship_status(self, other_country: str) -> str:
        """Get the relationship status with another country."""
        rel = self.relationships.get(other_country, 0.5)
        if rel > 0.7:
            return "ally"
        elif rel > 0.4:
            return "friendly"
        elif rel > 0.2:
            return "neutral"
        elif rel > 0.0:
            return "tense"
        else:
            return "hostile"

# Example usage
if __name__ == "__main__":
    israel = CountryAgent(
        "Israel",
        {'military': 0.8, 'economy': 0.7, 'stability': 0.9, 'alliances': 0.9},
        ResourceWeights(military=0.5, economy=0.2, stability=0.2, alliances=0.1)
    )
    
    iran = CountryAgent(
        "Iran",
        {'military': 0.7, 'economy': 0.4, 'stability': 0.6, 'alliances': 0.5},
        ResourceWeights(military=0.4, economy=0.3, stability=0.2, alliances=0.1)
    )
    
    possible_actions = ['diplomacy', 'military_buildup', 'sanctions', 'cyber_attack']
    action = israel.choose_action(possible_actions, iran)
    print(f"{israel.name} chooses to: {action}")
