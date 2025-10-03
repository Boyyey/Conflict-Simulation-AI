import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import yaml
from datetime import datetime, timedelta
import os
import sys
from pathlib import Path
import json
from typing import Dict, List, Optional, Any

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.agent import CountryAgent, ResourceWeights, ActionType
from models.environment import ConflictEnvironment, WorldEvent

# Set page config for better mobile support and aesthetics
st.set_page_config(
    page_title="🌍 Geopolitical Simulator",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main {
        max-width: 1200px;
        padding: 2rem;
    }
    .header {
        color: #1E3A8A;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8F9FA;
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
    }
    .country-card {
        border-left: 4px solid #4A90E2;
        padding: 1rem;
        margin-bottom: 1rem;
        background-color: #F8F9FA;
        border-radius: 0 8px 8px 0;
    }
    .event-card {
        border-left: 4px solid #FF6B6B;
        padding: 0.75rem;
        margin: 0.5rem 0;
        background-color: #FFF5F5;
        border-radius: 0 8px 8px 0;
    }
    .positive {
        color: #10B981;
    }
    .negative {
        color: #EF4444;
    }
    .neutral {
        color: #6B7280;
    }
</style>
""", unsafe_allow_html=True)

# Helper functions
def load_country_data() -> Dict[str, Dict]:
    """Load country data from config file."""
    config_path = Path(__file__).parent.parent / "config" / "simulation_config.yaml"
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config.get('countries', {})

# Set page config
st.set_page_config(
    page_title="AI Geopolitical Simulator",
    page_icon="🌍",
    layout="wide"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main {
        max-width: 1200px;
        padding: 2rem;
    }
    .header {
        color: #1E3A8A;
        margin-bottom: 1.5rem;
    }
    .metric-card {
        background-color: #F8F9FA;
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 5px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state for simulation
if 'simulation' not in st.session_state:
    st.session_state.simulation = None
if 'history' not in st.session_state:
    st.session_state.history = {}
if 'current_step' not in st.session_state:
    st.session_state.current_step = 0
if 'paused' not in st.session_state:
    st.session_state.paused = True
if 'simulation_speed' not in st.session_state:
    st.session_state.simulation_speed = 1  # 1x speed by default
if 'selected_countries' not in st.session_state:
    st.session_state.selected_countries = ['USA', 'China', 'Russia', 'Israel', 'Iran']
if 'view_mode' not in st.session_state:
    st.session_state.view_mode = 'overview'  # 'overview' or 'country_detail'
if 'selected_country' not in st.session_state:
    st.session_state.selected_country = 'USA'

# Sidebar for configuration
with st.sidebar:
    st.title("🌍 Simulation Controls")
    
    # Load country data
    country_data = load_country_data()
    all_countries = list(country_data.keys())
    
    st.header("🔧 Configuration")
    
    # Scenario selection
    scenario = st.selectbox(
        "Select Scenario",
        ["Custom Setup", "Middle East Tensions", "Global Powers", "Economic Crisis", "Rising Tensions"]
    )
    
    # Country selection
    st.subheader("Select Countries")
    selected_countries = st.multiselect(
        "Choose countries to include",
        options=all_countries,
        default=st.session_state.selected_countries,
        key="country_selector"
    )
    
    # Simulation controls
    st.subheader("Simulation Controls")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Initialize"):
            initialize_simulation(selected_countries)
    with col2:
        if st.button("🔄 Reset"):
            reset_simulation()
    
    # Simulation speed
    st.slider("Simulation Speed", 0.5, 5.0, 1.0, 0.5, key="simulation_speed")
    
    # View mode
    view_mode = st.radio(
        "View Mode",
        ["🌐 Overview", "📊 Country Detail", "📈 Trends", "🌍 Map View"],
        key="view_mode_radio"
    )
    
    # If in country detail mode, let user select a country
    if view_mode == "📊 Country Detail":
        st.session_state.selected_country = st.selectbox(
            "Select Country",
            selected_countries,
            index=selected_countries.index(st.session_state.selected_country) 
            if st.session_state.selected_country in selected_countries else 0
        )
    
    # Display simulation info
    if st.session_state.simulation:
        st.markdown("---")
        st.subheader("Simulation Info")
        st.caption(f"Current Date: {st.session_state.simulation.date.strftime('%Y-%m-%d')}")
        st.caption(f"Time Step: {st.session_state.current_step}")
        
        # Active events
        active_events = [
            e for e in st.session_state.simulation.global_vents 
            if e.active and e.is_active(st.session_state.current_step)
        ]
        if active_events:
            st.markdown("#### Active Events")
            for event in active_events:
                st.warning(f"⚠️ {event.name}")

# Initialize simulation
def initialize_simulation(selected_countries: List[str]):
    """Initialize the simulation with selected countries."""
    country_data = load_country_data()
    countries = {}
    
    for name in selected_countries:
        if name in country_data:
            data = country_data[name]
            countries[name] = CountryAgent(
                name=name,
                resources=data.get('resources', {}),
                weights=ResourceWeights(**data.get('weights', {}))
            )
    
    if not countries:
        st.error("No valid countries selected!")
        return
    
    try:
        config_path = Path(__file__).parent.parent / "config" / "simulation_config.yaml"
        st.session_state.simulation = ConflictEnvironment(countries, str(config_path))
        st.session_state.history = {name: [] for name in countries}
        st.session_state.current_step = 0
        st.session_state.paused = True
        st.success(f"Simulation initialized with {len(countries)} countries!")
    except Exception as e:
        st.error(f"Error initializing simulation: {str(e)}")

# Reset simulation
def reset_simulation():
    """Reset the simulation to its initial state."""
    if 'simulation' in st.session_state and st.session_state.simulation:
        st.session_state.simulation.reset()
        st.session_state.history = {name: [] for name in st.session_state.simulation.countries}
        st.session_state.current_step = 0
        st.session_state.paused = True
        st.experimental_rerun()

# Run simulation step
def run_simulation_step():
    """Run a single step of the simulation."""
    if st.session_state.simulation and not st.session_state.paused:
        try:
            actions = st.session_state.simulation.step()
            st.session_state.current_step += 1
            
            # Update history
            state = st.session_state.simulation.get_state()
            for name, data in state.items():
                st.session_state.history[name].append({
                    'step': st.session_state.current_step,
                    'date': data['date'],
                    'resources': data['resources'],
                    'relationships': data['relationships'],
                    'active_events': data['active_events']
                })
            
            # Limit history size for performance
            max_history = 100
            for name in st.session_state.history:
                if len(st.session_state.history[name]) > max_history:
                    st.session_state.history[name] = st.session_state.history[name][-max_history:]
            
            # Rerun to update the UI
            st.experimental_rerun()
            
        except Exception as e:
            st.error(f"Error running simulation step: {str(e)}")
            st.session_state.paused = True

# Main content
st.title("🌍 AI Geopolitical Simulator")
st.markdown("*Simulating international relations and conflicts using game theory and AI*")

# Simulation status and controls
if st.session_state.simulation:
    # Simulation controls
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        if st.session_state.paused:
            if st.button("▶️ Play"):
                st.session_state.paused = False
                st.experimental_rerun()
        else:
            if st.button("⏸️ Pause"):
                st.session_state.paused = True
                st.experimental_rerun()
    
    with col2:
        if st.button("⏭️ Step"):
            run_simulation_step()
    
    with col3:
        st.progress(min(st.session_state.current_step % 100, 100) / 100, 
                   text=f"Step: {st.session_state.current_step} • "
                       f"Date: {st.session_state.simulation.date.strftime('%Y-%m')}")
    
    # Display active events
    active_events = [
        e for e in st.session_state.simulation.global_events 
        if e.active and e.is_active(st.session_state.current_step)
    ]
    
    if active_events:
        st.warning("### 🌟 Active Global Events")
        for event in active_events:
            with st.expander(f"⚠️ {event.name}"):
                st.write(f"**Duration:** Steps {event.start_step}-{event.end_step}")
                st.write(f"**Affected Countries:** {', '.join(event.affected_countries)}")
                st.json(event.effects)
    
    # Main content based on view mode
    view_mode = st.session_state.view_mode_radio if 'view_mode_radio' in st.session_state else "🌐 Overview"
    
    if view_mode == "🌐 Overview":
        render_overview()
    elif view_mode == "📊 Country Detail":
        render_country_detail()
    elif view_mode == "📈 Trends":
        render_trends()
    elif view_mode == "🌍 Map View":
        render_map_view()
        
    # Auto-advance simulation if not paused
    if not st.session_state.paused:
        st.session_state._last_run = time.time()
        st.experimental_rerun()
        
else:
    # Show welcome/instructions if no simulation has been run
    st.markdown("""
    ## Welcome to the AI Geopolitical Simulator
    
    This tool simulates international relations and conflicts using game theory and AI agents. 
    
    ### Getting Started:
    1. Select countries to include in the simulation from the sidebar
    2. Click 'Initialize' to set up the environment
    3. Use the controls to run, pause, or step through the simulation
    4. Explore different views to analyze the results
    
    ### Key Features:
    - Simulate interactions between countries with realistic AI decision-making
    - Track military, economic, and diplomatic metrics over time
    - Respond to global events and crises
    - Visualize relationships and alliances on an interactive map
    - Analyze trends and predict future scenarios
    
    ### Sample Scenarios:
    - **Middle East Tensions:** Simulate the complex relationships between Israel, Iran, and their neighbors
    - **Global Powers:** Model the strategic competition between the US, China, and Russia
    - **Economic Crisis:** Explore how economic downturns affect international relations
    - **Rising Tensions:** Test escalation scenarios and conflict prevention strategies
    """)

# Render the overview dashboard
def render_overview():
    """Render the main overview dashboard."""
    st.header("🌐 Global Overview")
    
    # Display key metrics for each country
    if st.session_state.simulation:
        # Get current state
        state = st.session_state.simulation.get_state()
        
        # Create metrics for each country
        for name, data in state.items():
            with st.expander(f"**{name}** - {data['date']}", expanded=True):
                cols = st.columns(4)
                
                # Military
                with cols[0]:
                    military = data['resources']['military']
                    st.metric("💂 Military", f"{military*100:.0f}", 
                             delta=None, help="Military strength (0-100)")
                
                # Economy
                with cols[1]:
                    economy = data['resources']['economy']
                    st.metric("💵 Economy", f"{economy*100:.0f}", 
                             delta=None, help="Economic strength (0-100)")
                
                # Stability
                with cols[2]:
                    stability = data['resources']['stability']
                    st.metric("🏛️ Stability", f"{stability*100:.0f}", 
                             delta=None, help="Political stability (0-100)")
                
                # Alliances
                with cols[3]:
                    alliances = data['resources']['alliances']
                    st.metric("🤝 Alliances", f"{alliances*100:.0f}", 
                             delta=None, help="Alliance strength (0-100)")
                
                # Show relationships
                st.markdown("##### Key Relationships")
                rel_cols = st.columns(3)
                rel_count = 0
                
                for other, rel in data['relationships'].items():
                    if rel > 0.6 or rel < 0.4:  # Show significant relationships
                        with rel_cols[rel_count % 3]:
                            rel_pct = f"{rel*100:.0f}%"
                            if rel > 0.7:
                                st.markdown(f"🤝 **{other}**: <span class='positive'>{rel_pct}</span>", 
                                           unsafe_allow_html=True)
                            elif rel > 0.5:
                                st.markdown(f"👋 {other}: {rel_pct}")
                            elif rel > 0.3:
                                st.markdown(f"😐 {other}: {rel_pct}")
                            else:
                                st.markdown(f"⚠️ **{other}**: <span class='negative'>{rel_pct}</span>", 
                                          unsafe_allow_html=True)
                        rel_count += 1
                
                # Show recent actions
                if 'last_actions' in data and data['last_actions']:
                    st.markdown("##### Recent Actions")
                    for action in data['last_actions'][-3:]:  # Show last 3 actions
                        action_text = f"{action[0].replace('_', ' ').title()}"
                        if action[1]:
                            action_text += f" → {action[1]}"
                        st.caption(f"• {action_text}")
                
                st.markdown("---")

# Render country detail view
def render_country_detail():
    """Render detailed view for the selected country."""
    if not st.session_state.simulation:
        return
    
    country_name = st.session_state.selected_country
    state = st.session_state.simulation.get_state()
    
    if country_name not in state:
        st.warning(f"No data available for {country_name}")
        return
    
    country_data = state[country_name]
    
    st.header(f"🏛️ {country_name}")
    
    # Main metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("💂 Military", f"{country_data['resources']['military']*100:.0f}")
    with col2:
        st.metric("💵 Economy", f"{country_data['resources']['economy']*100:.0f}")
    with col3:
        st.metric("🏛️ Stability", f"{country_data['resources']['stability']*100:.0f}")
    with col4:
        st.metric("🤝 Alliances", f"{country_data['resources']['alliances']*100:.0f}")
    
    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["Relationships", "Resources", "Actions"])
    
    with tab1:
        # Relationship network
        st.subheader("Diplomatic Relationships")
        
        # Sort relationships by strength
        relationships = sorted(
            country_data['relationships'].items(), 
            key=lambda x: abs(x[1] - 0.5),  # Sort by how far from neutral
            reverse=True
        )
        
        # Display top relationships
        for other, rel in relationships[:5]:  # Show top 5
            rel_pct = f"{rel*100:.0f}%"
            rel_col, action_col = st.columns([3, 1])
            
            with rel_col:
                if rel > 0.7:
                    st.markdown(f"🤝 **{other}**: <span class='positive'>{rel_pct}</span>", 
                               unsafe_allow_html=True)
                elif rel > 0.5:
                    st.markdown(f"👋 {other}: {rel_pct}")
                elif rel > 0.3:
                    st.markdown(f"😐 {other}: {rel_pct}")
                else:
                    st.markdown(f"⚠️ **{other}**: <span class='negative'>{rel_pct}</span>", 
                               unsafe_allow_html=True)
            
            with action_col:
                if st.button(f"Details", key=f"rel_{other}"):
                    st.session_state.selected_country = other
                    st.experimental_rerun()
        
        # Relationship history chart
        if st.session_state.history:
            st.subheader("Relationship Trends")
            
            # Prepare data for plotting
            rel_data = []
            for step in range(st.session_state.current_step + 1):
                for country in st.session_state.history:
                    if step < len(st.session_state.history[country]) and \
                       country_name in st.session_state.history[country][step]['relationships']:
                        rel = st.session_state.history[country][step]['relationships'][country_name]
                        rel_data.append({
                            'Step': step,
                            'Country': country,
                            'Relationship': rel * 100  # Convert to percentage
                        })
            
            if rel_data:
                df = pd.DataFrame(rel_data)
                fig = px.line(
                    df, 
                    x='Step', 
                    y='Relationship', 
                    color='Country',
                    title=f"{country_name}'s Relationships Over Time",
                    labels={'Relationship': 'Relationship Strength (%)'}
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        # Resource breakdown
        st.subheader("Resource Allocation")
        
        # Resource pie chart
        resources = {
            'Military': country_data['resources']['military'],
            'Economy': country_data['resources']['economy'],
            'Stability': country_data['resources']['stability'],
            'Alliances': country_data['resources']['alliances'],
            'Technology': country_data['resources'].get('technology', 0),
            'Intelligence': country_data['resources'].get('intelligence', 0)
        }
        
        fig = px.pie(
            names=list(resources.keys()),
            values=list(resources.values()),
            title="Resource Distribution"
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Resource trends over time
        if st.session_state.history and country_name in st.session_state.history:
            st.subheader("Resource Trends")
            
            # Prepare data for plotting
            res_data = []
            for step, data in enumerate(st.session_state.history[country_name]):
                res_data.append({
                    'Step': step,
                    'Military': data['resources']['military'] * 100,
                    'Economy': data['resources']['economy'] * 100,
                    'Stability': data['resources']['stability'] * 100,
                    'Alliances': data['resources']['alliances'] * 100
                })
            
            if res_data:
                df = pd.DataFrame(res_data)
                fig = px.line(
                    df, 
                    x='Step', 
                    y=['Military', 'Economy', 'Stability', 'Alliances'],
                    title=f"{country_name}'s Resources Over Time"
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        # Recent actions
        st.subheader("Recent Actions")
        
        if 'last_actions' in country_data and country_data['last_actions']:
            for action in reversed(country_data['last_actions']):
                action_text = f"{action[0].replace('_', ' ').title()}"
                if action[1]:
                    action_text += f" → {action[1]}"
                st.markdown(f"- **{action_text}**")
        else:
            st.info("No recent actions to display.")
        
        # Action history chart
        if st.session_state.history and country_name in st.session_state.history:
            st.subheader("Action History")
            
            # Count actions by type
            action_counts = {}
            for data in st.session_state.history[country_name]:
                if 'actions' in data:
                    for action in data['actions']:
                        action_type = action[0]
                        action_counts[action_type] = action_counts.get(action_type, 0) + 1
            
            if action_counts:
                fig = px.bar(
                    x=list(action_counts.keys()),
                    y=list(action_counts.values()),
                    labels={'x': 'Action Type', 'y': 'Count'},
                    title=f"{country_name}'s Actions by Type"
                )
                st.plotly_chart(fig, use_container_width=True)

# Render trends view
def render_trends():
    """Render the trends and analytics view."""
    st.header("📈 Trends and Analytics")
    
    if not st.session_state.simulation or not st.session_state.history:
        st.warning("No simulation data available. Please run the simulation first.")
        return
    
    # Get all available metrics
    metrics = ['military', 'economy', 'stability', 'alliances', 'technology', 'intelligence']
    
    # Metric selector
    selected_metric = st.selectbox(
        "Select Metric to Visualize",
        metrics,
        format_func=lambda x: x.capitalize()
    )
    
    # Prepare data for plotting
    plot_data = []
    
    for country, history in st.session_state.history.items():
        for step, data in enumerate(history):
            if selected_metric in data['resources']:
                plot_data.append({
                    'Step': step,
                    'Country': country,
                    'Value': data['resources'][selected_metric] * 100,  # Convert to percentage
                    'Date': data.get('date', str(step))
                })
    
    if not plot_data:
        st.warning(f"No {selected_metric} data available.")
        return
    
    # Create line chart
    df = pd.DataFrame(plot_data)
    
    # Allow selecting specific countries
    all_countries = df['Country'].unique()
    selected_countries = st.multiselect(
        "Select Countries",
        options=all_countries,
        default=all_countries[:min(5, len(all_countries))],  # Show first 5 by default
        key=f"trend_countries_{selected_metric}"
    )
    
    if not selected_countries:
        st.warning("Please select at least one country.")
        return
    
    # Filter data
    filtered_df = df[df['Country'].isin(selected_countries)]
    
    # Create plot
    fig = px.line(
        filtered_df,
        x='Step',
        y='Value',
        color='Country',
        title=f"{selected_metric.capitalize()} Over Time",
        labels={'Value': f"{selected_metric.capitalize()} (%)"},
        hover_data=['Date']
    )
    
    # Customize layout
    fig.update_layout(
        xaxis_title="Simulation Step",
        yaxis_title=f"{selected_metric.capitalize()} (%)",
        legend_title="Country",
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add some statistics
    st.subheader("Statistics")
    
    # Calculate statistics for each selected country
    stats = []
    for country in selected_countries:
        country_data = filtered_df[filtered_df['Country'] == country]
        if not country_data.empty:
            stats.append({
                'Country': country,
                'Current': f"{country_data['Value'].iloc[-1]:.1f}%",
                'Min': f"{country_data['Value'].min():.1f}%",
                'Max': f"{country_data['Value'].max():.1f}%",
                'Change': f"{(country_data['Value'].iloc[-1] - country_data['Value'].iloc[0]):+.1f}%"
            })
    
    if stats:
        st.table(pd.DataFrame(stats).set_index('Country'))
    
    # Correlation analysis
    if len(selected_countries) > 1:
        st.subheader("Correlation Analysis")
        
        # Pivot data for correlation
        pivot_df = filtered_df.pivot(index='Step', columns='Country', values='Value')
        corr_matrix = pivot_df.corr()
        
        # Display correlation heatmap
        fig = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            title="Correlation Between Countries"
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Interpretation
        st.markdown("""
        **Interpreting Correlations:**
        - Values close to 1: Strong positive correlation (countries' metrics move together)
        - Values close to -1: Strong negative correlation (metrics move in opposite directions)
        - Values near 0: Weak or no correlation
        """)

# Render map view
def render_map_view():
    """Render the interactive map view."""
    st.header("🌍 Global Relations Map")
    
    if not st.session_state.simulation:
        st.warning("No simulation data available. Please run the simulation first.")
        return
    
    # Load country coordinates (simplified for this example)
    country_coords = {
        'USA': (37.0902, -95.7129),
        'China': (35.8617, 104.1954),
        'Russia': (61.5240, 105.3188),
        'UK': (55.3781, -3.4360),
        'Germany': (51.1657, 10.4515),
        'France': (46.2276, 2.2137),
        'Israel': (31.0461, 34.8516),
        'Iran': (32.4279, 53.6880),
        'Saudi Arabia': (23.8859, 45.0792),
        'UAE': (23.4241, 53.8478),
        'Japan': (36.2048, 138.2529),
        'South Korea': (35.9078, 127.7669),
        'India': (20.5937, 78.9629),
        'Pakistan': (30.3753, 69.3451),
        'Turkey': (38.9637, 35.2433),
        'Brazil': (-14.2350, -51.9253),
        'Canada': (56.1304, -106.3468)
    }
    
    # Get current state
    state = st.session_state.simulation.get_state()
    
    # Prepare node and edge data for the network graph
    nodes = []
    edges = []
    
    # Add nodes (countries)
    for country, data in state.items():
        if country in country_coords:
            # Determine node size based on economy
            economy = data['resources']['economy']
            node_size = 10 + (economy * 30)  # Scale size based on economy
            
            # Determine node color based on stability
            stability = data['resources']['stability']
            color = f"rgb({int((1 - stability) * 255)}, {int(stability * 200)}, 100)"
            
            nodes.append({
                'id': country,
                'lat': country_coords[country][0],
                'lon': country_coords[country][1],
                'size': node_size,
                'color': color,
                'economy': economy,
                'stability': stability,
                'military': data['resources']['military'],
                'alliances': data['resources']['alliances']
            })
    
    # Add edges (relationships)
    for country, data in state.items():
        if country in country_coords:
            for other, rel in data['relationships'].items():
                if other in country_coords and abs(rel - 0.5) > 0.2:  # Only show significant relationships
                    edges.append({
                        'source': country,
                        'target': other,
                        'value': abs(rel - 0.5) * 2,  # Normalize to 0-1
                        'type': 'ally' if rel > 0.5 else 'adversary'
                    })
    
    # Create map using Plotly
    fig = go.Figure()
    
    # Add edges (lines between countries)
    for edge in edges:
        source = next((n for n in nodes if n['id'] == edge['source']), None)
        target = next((n for n in nodes if n['id'] == edge['target']), None)
        
        if source and target:
            fig.add_trace(
                go.Scattergeo(
                    lon=[source['lon'], target['lon']],
                    lat=[source['lat'], target['lat']],
                    mode='lines',
                    line=dict(
                        width=edge['value'] * 5,  # Scale line width by relationship strength
                        color='green' if edge['type'] == 'ally' else 'red',
                        dash='solid' if edge['value'] > 0.7 else 'dash'
                    ),
                    opacity=0.7,
                    showlegend=False,
                    hoverinfo='none'
                )
            )
    
    # Add nodes (countries)
    for node in nodes:
        fig.add_trace(
            go.Scattergeo(
                lon=[node['lon']],
                lat=[node['lat']],
                mode='markers+text',
                text=node['id'],
                textposition="top center",
                marker=dict(
                    size=node['size'],
                    color=node['color'],
                    opacity=0.8,
                    line=dict(width=1, color='black')
                ),
                name=node['id'],
                customdata=[[
                    node['economy'],
                    node['stability'],
                    node['military'],
                    node['alliances']
                ]],
                hovertemplate=""
                    <b>%{text}</b><br><br>
                    Economy: %{customdata[0]:.0f}%<br>
                    Stability: %{customdata[1]:.0f}%<br>
                    Military: %{customdata[2]:.0f}%<br>
                    Alliances: %{customdata[3]:.0f}%
                    <extra></extra>
                """
            )
        )
    
    # Update layout
    fig.update_geos(
        projection_type="natural earth",
        showcountries=True,
        countrycolor="Black",
        showocean=True,
        oceancolor="LightBlue",
        showlakes=True,
        lakecolor="LightBlue",
        showland=True,
        landcolor="WhiteSmoke",
        showframe=False
    )
    
    fig.update_layout(
        title='Global Relations Map',
        geo=dict(
            showframe=False,
            showcoastlines=True,
            projection_scale=1.5,
            center=dict(lat=30, lon=0)
        ),
        showlegend=False,
        height=700,
        margin=dict(l=0, r=0, t=30, b=0)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Add legend and explanation
    st.markdown("""
    ### Map Legend
    - **Node Size**: Represents economic strength
    - **Node Color**: 
      - More green = More stable
      - More red = Less stable
    - **Green Lines**: Positive relationships (alliances, trade)
    - **Red Lines**: Negative relationships (tensions, conflicts)
    - **Line Thickness**: Strength of the relationship
    
    Hover over a country to see detailed metrics.
    """)

# Display current state
if st.session_state.simulation and st.session_state.current_step > 0:
    st.header("Simulation Results")
    
    # Create tabs for different visualizations
    tab1, tab2, tab3 = st.tabs(["Current State", "Resource Trends", "Action Log"])
    
    with tab1:
        st.subheader("Current Country Metrics")
        
        # Create metrics for each country
        current_state = st.session_state.history[st.session_state.current_step]['state']
        
        # Display metrics in columns
        for country, data in current_state.items():
            with st.expander(f"{country} - Current Status"):
                cols = st.columns(4)
                with cols[0]:
                    st.metric("Military Power", f"{data['resources']['military']*100:.1f}%")
                with cols[1]:
                    st.metric("Economic Strength", f"{data['resources']['economy']*100:.1f}%")
                with cols[2]:
                    st.metric("Stability", f"{data['resources']['stability']*100:.1f}%")
                with cols[3]:
                    st.metric("Alliances", f"{data['resources']['alliances']*100:.1f}%")
                
                # Show recent actions
                if data['last_actions']:
                    st.write("Recent Actions:")
                    for action in data['last_actions']:
                        st.write(f"- {action[0]} → {action[1] if action[1] else 'Global'}")
    
    with tab2:
        st.subheader("Resource Trends Over Time")
        
        # Prepare data for plotting
        metrics = ['military', 'economy', 'stability', 'alliances']
        data = []
        
        for step, step_data in st.session_state.history.items():
            for country, state in step_data['state'].items():
                for metric in metrics:
                    data.append({
                        'Step': step,
                        'Country': country,
                        'Metric': metric.capitalize(),
                        'Value': state['resources'][metric]
                    })
        
        if data:
            df = pd.DataFrame(data)
            
            # Create a plot for each metric
            for metric in metrics:
                st.write(f"### {metric.capitalize()} Over Time")
                fig = px.line(
                    df[df['Metric'] == metric.capitalize()],
                    x='Step',
                    y='Value',
                    color='Country',
                    title=f"{metric.capitalize()} by Country"
                )
                st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.subheader("Action Log")
        log_entries = []
        
        for step in range(1, st.session_state.current_step + 1):
            actions = st.session_state.history[step]['actions']
            for country, country_actions in actions.items():
                for action, target in country_actions:
                    if action != 'no_action':
                        log_entries.append({
                            'Step': step,
                            'Country': country,
                            'Action': action.replace('_', ' ').title(),
                            'Target': target if target else 'N/A'
                        })
        
        if log_entries:
            log_df = pd.DataFrame(log_entries)
            st.dataframe(
                log_df,
                column_config={
                    'Step': 'Step',
                    'Country': 'Country',
                    'Action': 'Action',
                    'Target': 'Target'
                },
                hide_index=True,
                use_container_width=True
            )
        else:
            st.info("No actions recorded yet. Run the simulation to see actions.")

else:
    # Show welcome/instructions if no simulation has been run
    st.markdown("""
    ## Welcome to the AI Geopolitical Simulator
    
    This tool simulates international relations and conflicts using game theory and AI agents. 
    
    ### Getting Started:
    1. Use the sidebar to configure your simulation scenario
    2. Click 'Initialize Simulation' to set up the environment
    3. Adjust the number of time steps
    4. Click 'Run Simulation' to see the results
    
    ### Key Features:
    - Simulate interactions between countries
    - Track military, economic, and diplomatic metrics
    - Visualize trends over time
    - Analyze action logs
    
    ### Current Scenario:
    The simulation includes four key players in the Middle East: Israel, Iran, USA, and UAE. 
    Each country has different priorities and will make decisions based on their strategic interests.
    """)

# Add footer
st.markdown("---")
st.markdown("""
*AI Geopolitical Simulator* - A research tool for understanding international relations through simulation.

*Disclaimer: This is a simplified simulation for educational and research purposes only.*
""")
