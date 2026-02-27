"""
AI Chess Agent - Streamlit App
Multi-agent chess game where AI plays against AI
"""

import streamlit as st
import chess
import chess.svg
import base64
from io import BytesIO
import os
import time
from datetime import datetime
from typing import Optional

# Import local modules
from chess_game import ChessGame, MoveValidator, GameState
from ai_agents import create_agents, SimpleChessAI, LLMChessAgent

# Page configuration
st.set_page_config(
    page_title="AI Chess Game",
    page_icon="♟️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Custom CSS
st.markdown("""
<style>
    .main {
        background-color: #1e1e1e;
    }
    .stButton > button {
        background-color: #4CAF50;
        color: white;
        border-radius: 5px;
        padding: 10px 20px;
        font-size: 16px;
    }
    .stButton > button:hover {
        background-color: #45a049;
    }
    .game-status {
        padding: 15px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 18px;
        font-weight: bold;
    }
    .status-white {
        background-color: #f5f5f5;
        color: #333;
        border-left: 5px solid #fff;
    }
    .status-black {
        background-color: #333;
        color: #fff;
        border-left: 5px solid #000;
    }
    .status-check {
        background-color: #ff4444;
        color: white;
    }
    .move-history {
        max-height: 400px;
        overflow-y: auto;
        background-color: #2d2d2d;
        padding: 10px;
        border-radius: 5px;
    }
    .agent-info {
        background-color: #3d3d3d;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables"""
    if 'game' not in st.session_state:
        st.session_state.game = ChessGame()
    if 'agents' not in st.session_state:
        st.session_state.agents = None
    if 'game_history' not in st.session_state:
        st.session_state.game_history = []
    if 'auto_play' not in st.session_state:
        st.session_state.auto_play = False
    if 'thinking' not in st.session_state:
        st.session_state.thinking = False
    if 'api_key' not in st.session_state:
        st.session_state.api_key = None


def get_board_svg(board: chess.Board, size: int = 400) -> str:
    """Generate SVG representation of the board"""
    try:
        svg = chess.svg.board(
            board=board,
            size=size,
            coordinates=True,
            lastmove=board.peek() if board.move_stack else None,
            check=board.king(board.turn) if board.is_check() else None
        )
        return svg
    except Exception as e:
        st.error(f"Error generating board: {e}")
        return ""


def svg_to_base64(svg: str) -> str:
    """Convert SVG to base64 for display"""
    if svg:
        return base64.b64encode(svg.encode('utf-8')).decode('utf-8')
    return ""


def display_board(board: chess.Board, size: int = 450):
    """Display the chess board"""
    svg = get_board_svg(board, size)
    if svg:
        b64 = svg_to_base64(svg)
        st.markdown(
            f'<img src="data:image/svg+xml;base64,{b64}" style="border-radius:5px; box-shadow: 0 4px 8px rgba(0,0,0,0.3);">',
            unsafe_allow_html=True
        )


def display_unicode_board(game: ChessGame):
    """Display Unicode board representation"""
    board_str = game.get_unicode_board()
    st.markdown(
        f'<pre style="font-family: monospace; font-size: 14px; line-height: 1.2;">{board_str}</pre>',
        unsafe_allow_html=True
    )


def initialize_agents(api_key: Optional[str] = None):
    """Initialize the AI agents"""
    with st.spinner("Initializing AI agents..."):
        st.session_state.agents = create_agents(api_key)
    st.success("AI agents initialized!")


def make_ai_move():
    """Make a move with the AI"""
    game = st.session_state.game
    agents = st.session_state.agents
    
    if not agents:
        st.error("Agents not initialized!")
        return
    
    # Determine which agent to use
    current_color = "white" if game.board.turn == chess.WHITE else "black"
    agent = agents.get(current_color)
    
    if not agent:
        # Fallback to simple AI
        agent = SimpleChessAI(current_color)
    
    # Get legal moves
    legal_moves = list(game.board.legal_moves)
    
    if not legal_moves:
        return
    
    # Select move
    with st.spinner(f"{agent.name} is thinking..."):
        st.session_state.thinking = True
        
        if isinstance(agent, LLMChessAgent):
            move = agent.select_move(game.board, legal_moves)
        else:
            move = agent.select_move(game.board, legal_moves)
        
        st.session_state.thinking = False
    
    if move:
        # Validate and make the move
        result = game.validate_move(move.uci())
        
        if result.success:
            # Add to history
            move_info = {
                "move": move.uci(),
                "player": current_color,
                "timestamp": datetime.now().isoformat()
            }
            st.session_state.game_history.append(move_info)
            
            # Check for game end
            if result.game_state != GameState.IN_PROGRESS:
                st.session_state.auto_play = False
                st.balloons()
        else:
            st.error(f"Move failed: {result.error}")


def reset_game():
    """Reset the game"""
    st.session_state.game = ChessGame()
    st.session_state.game_history = []
    st.session_state.auto_play = False


def main():
    """Main application"""
    init_session_state()
    
    # Sidebar
    with st.sidebar:
        st.title("♟️ AI Chess Agent")
        st.markdown("---")
        
        # API Key input
        api_key = st.text_input(
            "OpenAI API Key",
            type="password",
            help="Enter your OpenAI API key for LLM-powered agents",
            value=st.session_state.api_key or ""
        )
        
        if api_key:
            st.session_state.api_key = api_key
            os.environ["OPENAI_API_KEY"] = api_key
        
        st.markdown("---")
        
        # Agent configuration
        st.subheader("Agent Settings")
        
        agent_type = st.radio(
            "Agent Type",
            ["Simple AI", "LLM-powered"],
            help="Simple AI uses basic heuristics. LLM-powered uses OpenAI GPT-4"
        )
        
        if st.button("Initialize Agents", type="primary"):
            if agent_type == "LLM-powered" and not api_key:
                st.error("Please enter your OpenAI API key!")
            else:
                initialize_agents(api_key if agent_type == "LLM-powered" else None)
        
        st.markdown("---")
        
        # Game controls
        st.subheader("🎮 Game Controls")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("New Game", use_container_width=True):
                reset_game()
                st.rerun()
        
        with col2:
            if st.button("Undo Move", use_container_width=True):
                if st.session_state.game.undo_move():
                    if st.session_state.game_history:
                        st.session_state.game_history.pop()
        
        st.markdown("---")
        
        # Auto-play settings
        st.subheader("⚡ Auto Play")
        
        speed = st.slider("Move delay (seconds)", 0.5, 5.0, 1.5, 0.5)
        
        if st.button("Start Auto Play", type="primary"):
            st.session_state.auto_play = True
        
        if st.button("Stop Auto Play"):
            st.session_state.auto_play = False
        
        # Display agent info
        if st.session_state.agents:
            st.markdown("---")
            st.subheader("📊 Active Agents")
            
            for name, agent in st.session_state.agents.items():
                if hasattr(agent, 'strategy'):
                    st.markdown(
                        f'<div class="agent-info">'
                        f'<b>{agent.name}</b><br>'
                        f'Strategy: {agent.strategy}'
                        f'</div>',
                        unsafe_allow_html=True
                    )
    
    # Main content
    st.title("♜ Agent White vs Agent Black ♝")
    
    # Game status
    game = st.session_state.game
    board = game.board
    
    # Status bar
    status_col1, status_col2, status_col3 = st.columns(3)
    
    with status_col1:
        turn = "⚪ White" if board.turn == chess.WHITE else "⚫ Black"
        st.markdown(f"**Current Turn:** {turn}")
    
    with status_col2:
        status = game.get_check_status()
        if "CHECK" in status:
            st.markdown(f'<div class="game-status status-check">🚨 {status}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f"**Status:** {status}")
    
    with status_col3:
        move_num = f"Move #{game.board.fullmove_number}"
        st.markdown(f"**{move_num}**")
    
    # Board display
    col_board, col_info = st.columns([2, 1])
    
    with col_board:
        display_board(board, 450)
        
        # Move buttons
        if not board.is_game_over() and st.session_state.agents:
            if st.button("🤖 Make AI Move", type="primary", use_container_width=True):
                make_ai_move()
                st.rerun()
    
    with col_info:
        # Game information
        st.subheader("📋 Game Info")
        
        # Move history
        st.markdown("**Move History:**")
        if st.session_state.game_history:
            history_text = ""
            for i, move_info in enumerate(st.session_state.game_history):
                prefix = f"{i//2 + 1}." if move_info["player"] == "white" else ""
                history_text += f"{prefix} {move_info['move']}  "
                
                if (i + 1) % 4 == 0:
                    history_text += "\n"
            
            st.text(history_text)
        else:
            st.info("No moves yet")
        
        # Legal moves
        st.markdown("---")
        st.markdown("**Legal Moves:**")
        legal_moves = game.get_legal_moves()
        
        # Create two columns for moves
        moves_per_col = len(legal_moves) // 2 + 1
        col_m1, col_m2 = st.columns(2)
        
        with col_m1:
            for move in legal_moves[:moves_per_col]:
                if st.button(move, key=f"move_{move}", use_container_width=True):
                    result = game.validate_move(move)
                    if result.success:
                        st.session_state.game_history.append({
                            "move": move,
                            "player": "white" if board.turn == chess.WHITE else "black",
                            "timestamp": datetime.now().isoformat()
                        })
                        st.rerun()
        
        with col_m2:
            for move in legal_moves[moves_per_col:]:
                if st.button(move, key=f"move_{move}", use_container_width=True):
                    result = game.validate_move(move)
                    if result.success:
                        st.session_state.game_history.append({
                            "move": move,
                            "player": "white" if board.turn == chess.WHITE else "black",
                            "timestamp": datetime.now().isoformat()
                        })
                        st.rerun()
        
        # Position analysis
        st.markdown("---")
        st.markdown("**Position Analysis:**")
        
        analysis = MoveValidator.analyze_position(board)
        
        st.markdown(f"""
        - White material: {analysis['white_material']}
        - Black material: {analysis['black_material']}
        - Difference: {analysis['material_difference']:+d}
        - Legal moves: {analysis['legal_moves']}
        """)
    
    # Auto-play loop
    if st.session_state.auto_play and not board.is_game_over():
        time.sleep(speed)
        make_ai_move()
        st.rerun()
    
    # Game over message
    if board.is_game_over():
        st.markdown("---")
        
        outcome = board.outcome()
        
        if outcome.winner == chess.WHITE:
            st.markdown('<div class="game-status" style="background-color: #4CAF50; color: white; text-align: center;">🏆 WHITE WINS!</div>', unsafe_allow_html=True)
        elif outcome.winner == chess.BLACK:
            st.markdown('<div class="game-status" style="background-color: #333; color: white; text-align: center;">🏆 BLACK WINS!</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="game-status" style="background-color: #FFA500; color: white; text-align: center;">🤝 DRAW!</div>', unsafe_allow_html=True)
        
        st.markdown(f"**Result:** {outcome.termination.name}")
        
        if st.button("Play Again", type="primary"):
            reset_game()
            st.rerun()


if __name__ == "__main__":
    main()
