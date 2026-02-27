"""
AI Agents Module
Multi-agent system using Autogen for chess gameplay
"""

import os
import json
import chess
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from openai import OpenAI

# Note: Autogen integration is optional
# The code uses custom agent implementations with LLMChessAgent and SimpleChessAI
AUTOGEN_AVAILABLE = False

# Configuration
LLM_CONFIG = {
    "model": "gpt-4",
    "api_key": os.getenv("OPENAI_API_KEY"),
    "temperature": 0.7,
    "max_tokens": 2000
}


class ChessAgentBase:
    """Base class for chess agents"""
    
    def __init__(self, name: str, color: str, api_key: Optional[str] = None):
        self.name = name
        self.color = color  # "white" or "black"
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for this agent"""
        raise NotImplementedError
    
    def analyze_position(self, board: chess.Board) -> Dict[str, Any]:
        """Analyze current position"""
        # Material evaluation
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }
        
        material = 0
        for piece_type in piece_values:
            material += len(board.pieces(piece_type, chess.WHITE)) * piece_values[piece_type]
            material -= len(board.pieces(piece_type, chess.BLACK)) * piece_values[piece_type]
        
        return {
            "material": material,
            "is_check": board.is_check(),
            "is_checkmate": board.is_checkmate(),
            "legal_moves": len(list(board.legal_moves)),
            "turn": "White" if board.turn == chess.WHITE else "Black"
        }
    
    def select_move(self, board: chess.Board, legal_moves: List[chess.Move]) -> chess.Move:
        """Select a move from legal moves"""
        raise NotImplementedError


class StrategicPlayerWhite(ChessAgentBase):
    """Strategic AI player for White - focuses on long-term advantages"""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("Player White", "white", api_key)
    
    def get_system_prompt(self) -> str:
        return """You are Player White in a chess game. You play strategically with focus on:
- Long-term positional advantages
- Piece development and king safety
- Control of the center
- Creating tactical opportunities
- Maintaining material balance

Analyze the current position carefully and select the best move. Always respond with a valid UCI move (e.g., 'e2e4')."""


class TacticalPlayerBlack(ChessAgentBase):
    """Tactical AI player for Black - focuses on immediate opportunities"""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("Player Black", "black", api_key)
    
    def get_system_prompt(self) -> str:
        return """You are Player Black in a chess game. You play tactically with focus on:
- Exposing opponent weaknesses
- Creating immediate threats
- Capitalizing on mistakes
- Defensive precision when needed
- Dynamic piece activity

Analyze the current position carefully and select the best move. Always respond with a valid UCI move (e.g., 'e7e5')."""


class BoardProxyValidator(ChessAgentBase):
    """Board proxy agent for move validation and game state management"""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("Board Proxy", "neutral", api_key)
    
    def get_system_prompt(self) -> str:
        return """You are the Board Proxy - a validation agent for chess game state. Your responsibilities:
- Validate move legality
- Check for check/checkmate conditions
- Monitor game state (draw, stalemate, etc.)
- Ensure game rules are followed
- Provide game analysis

Always respond with valid JSON containing move validation results."""


class LLMChessAgent(ChessAgentBase):
    """LLM-powered chess agent using OpenAI API"""
    
    def __init__(self, name: str, color: str, strategy: str = "balanced", 
                 api_key: Optional[str] = None):
        super().__init__(name, color, api_key)
        self.strategy = strategy
    
    def get_system_prompt(self) -> str:
        if self.strategy == "strategic":
            return StrategicPlayerWhite.get_system_prompt(self)
        elif self.strategy == "tactical":
            return TacticalPlayerBlack.get_system_prompt(self)
        else:
            return f"""You are {self.name} in a chess game. 
Analyze the position carefully and select the best move considering:
- Material balance
- Piece activity
- King safety
- Control of key squares
- Tactical possibilities

Always respond with ONLY a valid UCI move format (e.g., 'e2e4')."""
    
    def select_move(self, board: chess.Board, legal_moves: List[chess.Move]) -> Optional[chess.Move]:
        """Select move using LLM analysis"""
        if not self.client or not legal_moves:
            # Fallback to random or first move
            return legal_moves[0] if legal_moves else None
        
        try:
            # Build position description
            position_desc = self._describe_position(board)
            legal_moves_list = list(legal_moves)
            moves_desc = "\n".join([f"{i+1}. {m.uci()}" for i, m in enumerate(legal_moves_list[:15])])
            
            prompt = f"""Current position:
{position_desc}

Legal moves (UCI format):
{moves_desc}

Select the BEST move for {'White' if self.color == 'white' else 'Black'} and respond with ONLY the UCI move (e.g., 'e2e4')."""
            
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": self.get_system_prompt()},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=100
            )
            
            # Parse the response
            move_str = response.choices[0].message.content.strip()
            
            # Validate the move
            for move in legal_moves:
                if move.uci() == move_str:
                    return move
            
            # If invalid, try to find partial match
            for move in legal_moves:
                if move.uci().startswith(move_str[:4]):
                    return move
            
            return legal_moves[0]  # Fallback
            
        except Exception as e:
            print(f"Error in LLM move selection: {e}")
            return legal_moves[0] if legal_moves else None
    
    def _describe_position(self, board: chess.Board) -> str:
        """Create a text description of the position"""
        # Basic position info
        lines = [
            f"Turn: {'White' if board.turn == chess.WHITE else 'Black'}",
            f"Move number: {board.fullmove_number}",
            f"Legal moves: {len(list(board.legal_moves))}",
        ]
        
        if board.is_check():
            lines.append("STATUS: CHECK!")
        
        # Piece positions
        piece_symbols = {
            chess.PAWN: 'P', chess.KNIGHT: 'N', chess.BISHOP: 'B',
            chess.ROOK: 'R', chess.QUEEN: 'Q', chess.KING: 'K'
        }
        
        lines.append("\nPiece positions:")
        for color in [chess.WHITE, chess.BLACK]:
            color_name = "White" if color == chess.WHITE else "Black"
            pieces = []
            for piece_type in [chess.KING, chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN]:
                squares = board.pieces(piece_type, color)
                if squares:
                    for sq in squares:
                        file = chess.square_file(sq)
                        rank = chess.square_rank(sq)
                        pieces.append(f"{piece_symbols[piece_type]}{chr(97+file)}{rank+1}")
            if pieces:
                lines.append(f"  {color_name}: {', '.join(pieces)}")
        
        return "\n".join(lines)


class SimpleChessAI:
    """Simple fallback AI using basic heuristics"""
    
    def __init__(self, color: str):
        self.color = color
        self.piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100
        }
    
    def select_move(self, board: chess.Board, legal_moves: List[chess.Move]) -> chess.Move:
        """Select best move using simple evaluation"""
        best_move = None
        best_score = float('-inf') if self._is_white() else float('inf')
        
        for move in legal_moves:
            score = self._evaluate_move(board, move)
            
            if self._is_white():
                if score > best_score:
                    best_score = score
                    best_move = move
            else:
                if score < best_score:
                    best_score = score
                    best_move = move
        
        return best_move or legal_moves[0]
    
    def _is_white(self) -> bool:
        return self.color.lower() == "white"
    
    def _evaluate_move(self, board: chess.Board, move: chess.Move) -> float:
        """Evaluate a move"""
        score = 0
        
        # Capture value
        if board.is_capture(move):
            captured = board.piece_at(move.to_square)
            if captured:
                score += self.piece_values.get(captured.piece_type, 0) * 10
        
        # Check bonus
        board.push(move)
        if board.is_check():
            score += 5
        board.pop()
        
        # Center control bonus
        center_squares = [chess.E4, chess.D4, chess.E5, chess.D5]
        if move.to_square in center_squares:
            score += 2
        
        # Development bonus (knights and bishops from starting position)
        if move.from_square in [chess.B1, chess.G1, chess.C1, chess.F1]:
            if board.turn == chess.WHITE:
                if move.to_square in [chess.C3, chess.F3, chess.D2]:
                    score += 1
            else:
                if move.to_square in [chess.C6, chess.F6, chess.D7]:
                    score += 1
        
        # Random factor for variety
        import random
        score += random.uniform(-0.5, 0.5)
        
        return score


def create_agents(api_key: Optional[str] = None) -> Dict[str, Any]:
    """Create and configure all chess agents"""
    agents = {}
    
    # Try to use LLM agents if API key is available
    if api_key or os.getenv("OPENAI_API_KEY"):
        try:
            agents['white'] = LLMChessAgent(
                name="Player White",
                color="white",
                strategy="strategic",
                api_key=api_key
            )
            agents['black'] = LLMChessAgent(
                name="Player Black",
                color="black",
                strategy="tactical",
                api_key=api_key
            )
            agents['proxy'] = BoardProxyValidator(api_key=api_key)
            print("LLM-powered agents initialized")
        except Exception as e:
            print(f"Failed to initialize LLM agents: {e}")
            agents = {}
    
    # Fallback to simple AI
    if not agents:
        agents['white'] = SimpleChessAI("white")
        agents['black'] = SimpleChessAI("black")
        print("Simple AI agents initialized")
    
    return agents
