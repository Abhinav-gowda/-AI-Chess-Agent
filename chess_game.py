"""
Chess Game Logic Module
Handles move validation, game state management, and board operations
"""

import chess
import chess.svg
from typing import Optional, Tuple, List
from dataclasses import dataclass
from enum import Enum


class GameState(Enum):
    """Game state enumeration"""
    IN_PROGRESS = "in_progress"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    DRAW = "draw"
    INSUFFICIENT_MATERIAL = "insufficient_material"
    THREEFOLD_REPETITION = "threefold_repetition"


@dataclass
class MoveResult:
    """Result of a move attempt"""
    success: bool
    move: Optional[chess.Move] = None
    error: Optional[str] = None
    game_state: GameState = GameState.IN_PROGRESS


class ChessGame:
    """Chess game manager with validation and state tracking"""
    
    def __init__(self):
        self.board = chess.Board()
        self.move_history: List[chess.Move] = []
        self.current_player = chess.WHITE
        
    def get_board_state(self) -> str:
        """Get current board state as FEN string"""
        return self.board.fen()
    
    def get_unicode_board(self) -> str:
        """Get Unicode representation of the board"""
        pieces = {
            'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
            'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚'
        }
        
        board_str = "  ┌───┬───┬───┬───┬───┬───┬───┬───┐\n"
        for rank in range(7, -1, -1):
            board_str += f"{rank + 1} │"
            for file in range(8):
                square = chess.square(file, rank)
                piece = self.board.piece_at(square)
                if piece:
                    symbol = pieces.get(piece.symbol(), ' ')
                    board_str += f" {symbol} │"
                else:
                    board_str += "   │"
            board_str += "\n  ├───┼───┼───┼───┼───┼───┼───┼───┤\n"
        board_str += "    a   b   c   d   e   f   g   h\n"
        
        return board_str
    
    def get_legal_moves(self) -> List[str]:
        """Get list of legal moves in UCI format"""
        return [move.uci() for move in self.board.legal_moves]
    
    def validate_move(self, move_uci: str) -> MoveResult:
        """
        Validate a move in UCI format
        Returns MoveResult with success status and details
        """
        try:
            # Parse the move
            move = chess.Move.from_uci(move_uci)
            
            # Check if move is legal
            if move not in self.board.legal_moves:
                return MoveResult(
                    success=False,
                    error=f"Illegal move: {move_uci}. Legal moves: {', '.join(self.get_legal_moves()[:10])}..."
                )
            
            # Make the move
            self.board.push(move)
            self.move_history.append(move)
            
            # Determine game state
            game_state = self._get_game_state()
            
            # Switch player
            self.current_player = not self.current_player
            
            return MoveResult(
                success=True,
                move=move,
                game_state=game_state
            )
            
        except ValueError as e:
            return MoveResult(
                success=False,
                error=f"Invalid move format: {move_uci}. Error: {str(e)}"
            )
    
    def _get_game_state(self) -> GameState:
        """Determine current game state"""
        if self.board.is_checkmate():
            return GameState.CHECKMATE
        elif self.board.is_stalemate():
            return GameState.STALEMATE
        elif self.board.is_insufficient_material():
            return GameState.INSUFFICIENT_MATERIAL
        elif self.board.halfmove_clock >= 100:
            return GameState.DRAW
        else:
            return GameState.IN_PROGRESS
    
    def is_in_check(self, color: Optional[chess.Color] = None) -> bool:
        """Check if a color is in check"""
        if color is None:
            color = self.board.turn
        return self.board.is_check()
    
    def get_check_status(self) -> str:
        """Get detailed check status"""
        if self.board.is_checkmate():
            return "CHECKMATE"
        elif self.board.is_check():
            return "CHECK"
        elif self.board.is_stalemate():
            return "STALEMATE"
        elif self.board.is_insufficient_material():
            return "DRAW - Insufficient Material"
        else:
            return "Normal"
    
    def get_board_fen(self) -> str:
        """Get FEN representation of current position"""
        return self.board.fen()
    
    def get_pgn(self) -> str:
        """Get PGN representation of game"""
        return chess.pgn.Game.from_board(self.board).accept(chess.pgn.StringExporter())
    
    def reset(self):
        """Reset the game to starting position"""
        self.board = chess.Board()
        self.move_history.clear()
        self.current_player = chess.WHITE
    
    def undo_move(self) -> bool:
        """Undo the last move"""
        if self.move_history:
            self.board.pop()
            self.move_history.pop()
            self.current_player = not self.current_player
            return True
        return False
    
    def get_game_summary(self) -> dict:
        """Get comprehensive game summary"""
        return {
            "fen": self.board.fen(),
            "turn": "White" if self.board.turn == chess.WHITE else "Black",
            "move_number": self.board.ply(),
            "half_move_clock": self.board.halfmove_clock,
            "full_move_number": self.board.fullmove_number,
            "is_check": self.board.is_check(),
            "is_game_over": self.board.is_game_over(),
            "game_status": self.get_check_status(),
            "legal_moves_count": len(list(self.board.legal_moves)),
            "move_history": [m.uci() for m in self.move_history]
        }


class MoveValidator:
    """Advanced move validation and analysis"""
    
    @staticmethod
    def is_valid_uci_format(move_uci: str) -> bool:
        """Check if move is in valid UCI format"""
        if len(move_uci) not in [4, 5]:
            return False
        
        # Check if it's a promotion move
        if len(move_uci) == 5:
            if move_uci[4] not in ['q', 'r', 'b', 'n']:
                return False
        
        # Check file and rank coordinates
        files = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']
        ranks = ['1', '2', '3', '4', '5', '6', '7', '8']
        
        return (move_uci[0] in files and move_uci[2] in files and
                move_uci[1] in ranks and move_uci[3] in ranks)
    
    @staticmethod
    def get_move_san(board: chess.Board, move_uci: str) -> str:
        """Convert UCI move to SAN (Standard Algebraic Notation)"""
        try:
            move = chess.Move.from_uci(move_uci)
            return board.san(move)
        except:
            return move_uci
    
    @staticmethod
    def analyze_position(board: chess.Board) -> dict:
        """Analyze the current position"""
        # Material count
        piece_values = {
            chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
            chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0
        }
        
        white_material = 0
        black_material = 0
        
        for piece_type in piece_values:
            white_material += len(board.pieces(piece_type, chess.WHITE)) * piece_values[piece_type]
            black_material += len(board.pieces(piece_type, chess.BLACK)) * piece_values[piece_type]
        
        return {
            "white_material": white_material,
            "black_material": black_material,
            "material_difference": white_material - black_material,
            "is_check": board.is_check(),
            "is_checkmate": board.is_checkmate(),
            "is_game_over": board.is_game_over(),
            "has_legal_moves": len(list(board.legal_moves)) > 0,
            "legal_moves": len(list(board.legal_moves))
        }
