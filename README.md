# AI Geopolitical Simulator

🌍 A simulation platform that models international relations and conflicts using game theory and AI agents.

## Features

- **Agent-based Modeling**: Each country is represented as an AI agent with its own goals and strategies
- **Game Theory**: Implements payoff matrices and decision-making based on utility functions
- **Visualization**: Interactive dashboard built with Streamlit
- **Scenario Testing**: Simulate different geopolitical scenarios and observe outcomes

## Getting Started

### Prerequisites

- Python 3.8+
- pip (Python package manager)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/boyyey/Conflict-Simulation-AI.git
   cd Conflict-Simulation-AI
   ```

2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Simulation

1. Start the Streamlit app:
   ```bash
   streamlit run visualization/streamlit_app.py
   ```

2. Open your browser and navigate to `http://localhost:8501`

3. Use the sidebar to configure and run simulations

## Project Structure

```
Conflict-Simulation-AI/
├── data/                   # Data files
│   ├── synthetic/          # Synthetic data for testing
│   └── real/               # Real-world datasets (to be added)
├── models/                 # Core simulation models
│   ├── agent.py           # Country agent implementation
│   └── environment.py     # Simulation environment
├── visualization/         # Streamlit app and visualizations
│   └── streamlit_app.py   # Main application
├── tests/                 # Unit tests
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## How It Works

1. **Agents**: Each country is modeled as an agent with resources (military, economy, stability, alliances)
2. **Decision Making**: Agents choose actions based on utility functions and game theory
3. **Simulation**: The environment updates based on agent actions and interactions
4. **Visualization**: Results are displayed in an interactive dashboard

## Example Scenarios

- **Israel-Iran Tensions**: Model the dynamics between Israel and Iran with US involvement
- **Regional Conflict**: Simulate a conflict with multiple regional players
- **Economic Sanctions**: Test the impact of economic sanctions on international relations

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Game theory and international relations research
- Streamlit for the visualization framework
- Open-source AI and data science community
