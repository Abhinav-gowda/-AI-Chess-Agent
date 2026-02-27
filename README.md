# AI Chess Agent Game

A multi-agent chess game where two AI agents play against each other, built with Streamlit.

## Features

- **Multi-Agent Architecture**
  - Player White: Strategic AI focused on long-term advantages
  - Player Black: Tactical AI focused on immediate opportunities
  - Board Proxy: Validation agent for move legality and game state

- **AI Modes**
  - Simple AI: Heuristic-based move selection
  - LLM-powered: OpenAI GPT-4 for strategic decision making

- **Game Features**
  - Interactive SVG chess board
  - Real-time move validation
  - Auto-play mode for continuous AI vs AI games
  - Move history tracking
  - Position analysis (material count, legal moves)
  - Check/Checkmate/Stalemate detection

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd ai_chess_agent
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment:
```bash
copy .env.example .env
```

4. Edit `.env` and add your OpenAI API key (optional, for LLM-powered mode):
```
OPENAI_API_KEY=your_api_key_here
```

## How to Use the Website

### Step 1: Start the Application
Run the Streamlit app:
```bash
streamlit run ai_chess_agent.py
```

The app will open in your browser at **http://localhost:8501**

### Step 2: Initialize AI Agents
1. Look at the left sidebar
2. Choose agent type:
   - **Simple AI**: Uses basic heuristics (works without API key)
   - **LLM-powered**: Uses OpenAI GPT-4 (requires API key)
3. If using LLM-powered, enter your OpenAI API key in the text box
4. Click **"Initialize Agents"** button

### Step 3: Watch AI Play or Make Your Own Moves

**Option A: Watch AI vs AI**
1. Click **"Start Auto Play"** in the sidebar
2. Adjust the speed slider to control game pace (0.5 to 5 seconds)
3. Watch the AI agents play against each other
4. Click **"Stop Auto Play"** to pause

**Option B: Make Single AI Moves**
1. Click **"Make AI Move"** button below the chess board
2. The AI will analyze the position and make a move
3. Click again for the next move

**Option C: Make Your Own Moves**
1. Scroll to the "Legal Moves" section in the right panel
2. Click any move button (e.g., "e2e4", "d2d4")
3. The move will be applied to the board

### Step 4: Game Controls

- **New Game**: Resets the board to starting position
- **Undo Move**: Takes back the last move
- **Play Again**: Appears when game ends (checkmate/draw)

### Step 5: View Game Information

The right panel shows:
- **Move History**: List of all moves made
- **Position Analysis**: 
  - White/Black material count
  - Material difference
  - Number of legal moves available

### Step 6: Game End

When the game ends (checkmate, stalemate, or draw):
- A winner announcement appears
- "Play Again" button lets you start a new game

## Controls Summary

| Button | Action |
|--------|--------|
| Initialize Agents | Set up AI players |
| Make AI Move | Have AI make one move |
| Start Auto Play | Begin continuous AI vs AI |
| Stop Auto Play | Pause auto play |
| New Game | Reset to start |
| Undo Move | Take back last move |

## Project Structure

```
ai_chess_agent/
├── chess_game.py       # Chess game logic and validation
├── ai_agents.py        # AI agent implementations
├── ai_chess_agent.py   # Streamlit UI
├── requirements.txt    # Dependencies
├── .env.example       # Environment config template
└── README.md          # This file
```

## Dependencies

- streamlit >= 1.28.0
- python-chess >= 1.9.0
- openai >= 1.3.0
- autogen-agentchat >= 0.2.0
- matplotlib >= 3.7.0
- numpy >= 1.24.0

## License

MIT License

## Author

Built with Python, Streamlit, and OpenAI
