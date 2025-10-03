from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random
from pathlib import Path
from .agent import CountryAgent, ActionType
import yaml

class WorldEvent:
    def __init__(self, name: str, start_step: int, end_step: int, 
                 affected_countries: List[str], effects: Dict[str, Any]):
        self.name = name
        self.start_step = start_step
        self.end_step = end_step
        self.affected_countries = affected_countries
        self.effects = effects
        self.active = False
        
    def is_active(self, current_step: int) -> bool:
        return self.start_step <= current_step <= self.end_step

class ConflictEnvironment:
    def __init__(self, countries: Dict[str, CountryAgent], config_path: Optional[str] = None):
        self.countries = countries
        self.timestep = 0
        self.date = datetime(2023, 1, 1)  # Starting date
        self.history = {name: [] for name in countries}
        self.global_events = []
        self.config = self._load_config(config_path)
        
        # Initialize relationships between countries
        self._initialize_relationships()
        
        # Load real-world data if available
        self.real_world_data = self._load_real_world_data()
        
        # Schedule global events
        self._schedule_events()
        
    def _load_config(self, config_path: Optional[str] = None) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        default_config = {
            'simulation': {
                'steps_per_year': 12,
                'start_date': '2023-01-01',
                'base_resource_change': {
                    'economy': 0.01,
                    'stability': 0.005,
                    'technology': 0.003
                }
            },
            'action_effects': {
                'diplomacy': {
                    'resource_changes': {'alliances': 0.1},
                    'relationship_impact': 0.1
                },
                'military_buildup': {
                    'resource_changes': {'military': 0.15, 'economy': -0.05},
                    'relationship_impact': -0.05
                },
                'sanctions': {
                    'resource_changes': {'economy': -0.1},
                    'target_effects': {'economy': -0.2, 'stability': -0.1},
                    'relationship_impact': -0.3
                },
                'cyber_attack': {
                    'target_effects': {'stability': -0.15, 'intelligence': -0.1},
                    'relationship_impact': -0.4
                },
                'trade_agreement': {
                    'resource_changes': {'economy': 0.1},
                    'relationship_impact': 0.15
                },
                'alliance_formation': {
                    'resource_changes': {'alliances': 0.2, 'military': 0.1},
                    'relationship_impact': 0.2
                },
                'espionage': {
                    'resource_changes': {'intelligence': 0.15},
                    'target_effects': {'intelligence': -0.05},
                    'relationship_impact': -0.5
                }
            },
            'regions': {
                'middle_east': ['Israel', 'Iran', 'Saudi Arabia', 'UAE', 'Egypt', 'Turkey'],
                'europe': ['Germany', 'France', 'UK', 'Russia'],
                'asia': ['China', 'India', 'Japan', 'South Korea'],
                'americas': ['USA', 'Canada', 'Brazil']
            },
            'historical_relationships': {
                ('Israel', 'Iran'): 0.1,
                ('USA', 'Israel'): 0.9,
                ('USA', 'Iran'): 0.1,
                ('Russia', 'USA'): 0.3,
                ('China', 'USA'): 0.4
            }
        }
        
        if config_path and Path(config_path).exists():
            with open(config_path, 'r') as f:
                return {**default_config, **yaml.safe_load(f)}
        return default_config
    
    def _initialize_relationships(self):
        """Initialize relationships between countries based on config."""
        for country in self.countries.values():
            country.relationships = {}
            
        # Set initial relationships
        for (c1, c2), rel in self.config.get('historical_relationships', {}).items():
            if c1 in self.countries and c2 in self.countries:
                self.countries[c1].relationships[c2] = rel
                self.countries[c2].relationships[c1] = rel
                
        # Set neutral relationships for any remaining pairs
        country_names = list(self.countries.keys())
        for i, c1 in enumerate(country_names):
            for c2 in country_names[i+1:]:
                if c2 not in self.countries[c1].relationships:
                    # Countries in the same region have better starting relations
                    same_region = any(
                        c1 in region and c2 in region 
                        for region in self.config.get('regions', {}).values()
                    )
                    base_relation = 0.6 if same_region else 0.4
                    
                    # Add some randomness
                    self.countries[c1].relationships[c2] = max(0.1, min(0.9, 
                        base_relation + random.uniform(-0.2, 0.2)))
                    self.countries[c2].relationships[c1] = self.countries[c1].relationships[c2]
    
    def _load_real_world_data(self) -> Dict[str, Any]:
        """Load real-world data for more accurate simulations."""
        # In a real implementation, this would load data from external sources
        # For now, we'll return some placeholder data
        return {
            'gdp_data': {},
            'military_spending': {},
            'trade_flows': {},
            'population': {}
        }
    
    def _schedule_events(self):
        """Schedule global events that will affect the simulation."""
        # Example events - in a real implementation, these could be loaded from a config
        self.global_events = [
            WorldEvent(
                name="Global Recession",
                start_step=6,
                end_step=18,
                affected_countries=list(self.countries.keys()),
                effects={
                    'resource_changes': {'economy': -0.3, 'stability': -0.1},
                    'relationship_impact': -0.1  # Increased tensions during hard times
                }
            ),
            WorldEvent(
                name="Oil Price Shock",
                start_step=12,
                end_step=24,
                affected_countries=[c for c in self.countries if c in [
                    'USA', 'Russia', 'Saudi Arabia', 'Iran', 'UAE'
                ]],
                effects={
                    'resource_changes': {'economy': 0.2 if c in ['Russia', 'Saudi Arabia', 'Iran', 'UAE'] else -0.1 
                                      for c in self.countries}
                }
            )
        ]
    
    def _apply_global_events(self):
        """Apply effects of any active global events."""
        for event in self.global_events:
            if event.is_active(self.timestep) and not event.active:
                print(f"\n🌍 Event Started: {event.name}")
                event.active = True
            
            if event.active and event.is_active(self.timestep):
                for country_name in event.affected_countries:
                    if country_name in self.countries:
                        country = self.countries[country_name]
                        
                        # Apply resource changes
                        if 'resource_changes' in event.effects:
                            changes = event.effects['resource_changes']
                            if isinstance(changes, dict) and country_name in changes:
                                # Country-specific changes
                                country.update_resources({
                                    'economy': changes[country_name] * 0.5,
                                    'stability': changes[country_name] * 0.3
                                })
                            elif isinstance(changes, dict):
                                # General changes
                                country.update_resources(changes)
                        
                        # Apply relationship impacts
                        if 'relationship_impact' in event.effects:
                            impact = event.effects['relationship_impact']
                            for other_name in country.relationships:
                                country.update_relationship(other_name, impact * 0.1)
            
            elif event.active and not event.is_active(self.timestep):
                print(f"\n🌍 Event Ended: {event.name}")
                event.active = False
    
    def update_relations(self, actor: CountryAgent, target: CountryAgent, action: ActionType):
        """Update relations between countries based on actions taken."""
        action_config = self.config['action_effects'].get(action.value, {})
        
        # Update relationships
        if 'relationship_impact' in action_config:
            impact = action_config['relationship_impact']
            
            # Bilateral impact (stronger)
            actor.update_relationship(target.name, impact)
            target.update_relationship(actor.name, impact * 0.8)  # Slightly less impact in return
            
            # Regional impact (weaker)
            for country in self.countries.values():
                if country.name != actor.name and country.name != target.name:
                    # Countries in the same region care more about each other's relationships
                    same_region = any(
                        actor.name in region and country.name in region
                        for region in self.config.get('regions', {}).values()
                    )
                    if same_region:
                        country.update_relationship(actor.name, impact * 0.3)
                        country.update_relationship(target.name, -impact * 0.2)
        
        # Apply direct resource changes to actor
        if 'resource_changes' in action_config:
            actor.update_resources(action_config['resource_changes'])
            
        # Apply effects to target
        if 'target_effects' in action_config:
            target.update_resources(action_config['target_effects'])
    
    def step(self) -> Dict[str, List[Tuple[str, str]]]:
        """Run one step of the simulation."""
        # Apply global events
        self._apply_global_events()
        
        # Apply base resource changes (e.g., economic growth, technological progress)
        self._apply_base_changes()
        
        actions_taken = {name: [] for name in self.countries}
        
        # Each country takes an action
        for name, country in self.countries.items():
            # Update possible actions based on current state
            possible_actions = self._get_possible_actions(country)
            
            # Consider each other country as a potential target
            for target_name, target in self.countries.items():
                if target_name == name:
                    continue
                
                # Skip actions with very low probability to improve performance
                if random.random() < 0.7:  # 30% chance to skip non-essential interactions
                    continue
                
                # Choose an action towards this target
                action = country.choose_action(possible_actions, target)
                
                # Only log meaningful actions
                if action != ActionType.NO_ACTION:
                    actions_taken[name].append((action.value, target_name))
                    
                    # Update relations and resources
                    self.update_relations(country, target, action)
                    
                    # Calculate reward for reinforcement learning
                    reward = self._calculate_reward(country, target, action)
                    new_state = country.get_state_representation(target)
                    country.learn_from_experience(reward, new_state)
                    
                    # Log the action
                    self.history[name].append({
                        'timestep': self.timestep,
                        'date': self.date.strftime('%Y-%m-%d'),
                        'action': action.value,
                        'target': target_name,
                        'resources': country.resources.copy(),
                        'relationships': country.relationships.copy()
                    })
        
        # Update simulation time
        self.timestep += 1
        self.date += timedelta(days=30)  # Assume each step is a month
        
        return actions_taken
    
    def _get_possible_actions(self, country: CountryAgent) -> List[str]:
        """Get possible actions for a country based on its current state."""
        possible_actions = [ActionType.NO_ACTION]
        
        # Basic actions always available
        possible_actions.extend([
            ActionType.DIPLOMACY,
            ActionType.MILITARY_BUILDUP,
            ActionType.TRADE_AGREEMENT
        ])
        
        # More aggressive actions require certain conditions
        if country.resources['military'] > 0.3:
            possible_actions.append(ActionType.SANCTIONS)
            
        if country.resources['technology'] > 0.5:
            possible_actions.append(ActionType.CYBER_ATTACK)
            
        if country.resources['intelligence'] > 0.4:
            possible_actions.append(ActionType.ESPIONAGE)
            
        if any(rel > 0.6 for rel in country.relationships.values()):
            possible_actions.append(ActionType.ALLIANCE_FORMATION)
        
        return possible_actions
    
    def _calculate_reward(self, actor: CountryAgent, target: CountryAgent, action: ActionType) -> float:
        """Calculate reward for reinforcement learning."""
        reward = 0.0
        action_config = self.config['action_effects'].get(action.value, {})
        
        # Base reward for taking any action (encourage exploration)
        reward += 0.01
        
        # Resource-based rewards
        if 'resource_changes' in action_config:
            for resource, change in action_config['resource_changes'].items():
                reward += change * actor.weights.__getattribute__(resource)
        
        # Relationship-based rewards
        if 'relationship_impact' in action_config:
            rel_change = action_config['relationship_impact']
            if rel_change > 0:
                # Positive relationship changes are good with allies, bad with adversaries
                current_rel = actor.relationships.get(target.name, 0.5)
                reward += rel_change * (current_rel - 0.5) * 2  # Scale to [-1, 1]
        
        # Stability is generally good
        reward += actor.resources['stability'] * 0.1
        
        return reward
    
    def _apply_base_changes(self):
        """Apply base resource changes that happen each turn."""
        base_changes = self.config['simulation']['base_resource_change']
        for country in self.countries.values():
            # Apply base changes
            country.update_resources({
                'economy': base_changes['economy'] * (0.9 + random.random() * 0.2),  # Some randomness
                'stability': base_changes['stability'] * (0.8 + random.random() * 0.4),
                'technology': base_changes['technology'] * (0.9 + random.random() * 0.2)
            })
    
    def get_state(self) -> Dict[str, Dict]:
        """Get the current state of all countries."""
        state = {}
        for name, agent in self.countries.items():
            # Get relationships with other countries
            relationships = {
                other_name: agent.relationships.get(other_name, 0.5)
                for other_name in self.countries
                if other_name != name
            }
            
            # Get active events affecting this country
            active_events = [
                event.name for event in self.global_events 
                if event.active and name in event.affected_countries
            ]
            
            state[name] = {
                'resources': agent.resources.copy(),
                'relationships': relationships,
                'last_actions': agent.action_history[-5:] if agent.action_history else [],
                'active_events': active_events,
                'date': self.date.strftime('%Y-%m-%d')
            }
        
        return state
    
    def reset(self):
        """Reset the environment to initial state."""
        self.timestep = 0
        self.date = datetime.strptime(
            self.config['simulation']['start_date'], 
            '%Y-%m-%d'
        )
        self.history = {name: [] for name in self.countries}
        
        # Reset countries
        for country in self.countries.values():
            country.action_history = []
            country.relationships = {}
        
        # Re-initialize relationships
        self._initialize_relationships()
        
        # Reschedule events
        self._schedule_events()
    
    def get_country_metrics(self) -> pd.DataFrame:
        """Get current metrics for all countries as a DataFrame."""
        data = []
        for name, country in self.countries.items():
            row = {'country': name}
            row.update(country.resources)
            row['alliance_strength'] = sum(
                rel for other, rel in country.relationships.items() 
                if rel > 0.6  # Only count strong relationships
            )
            data.append(row)
        
        return pd.DataFrame(data)
