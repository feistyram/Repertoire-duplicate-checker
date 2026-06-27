# Copyright (c) 2026 LAURENCE ROBERTS. Licensed under the MIT License.

import os
import sys
import datetime
from collections import defaultdict
import chess
import chess.pgn

# Increase recursion depth safely for deep repertoire trees
sys.setrecursionlimit(20000)

def traverse_tree(node, board, player_color, repertoire_moves, position_paths, current_path):
    """
    Recursively walks the PGN variation tree using highly optimized board push/pop operations.
    """
    # Determine if it's the player's turn to make a choice at this position
    is_player_turn = (board.turn == chess.WHITE and player_color == 'white') or \
                     (board.turn == chess.BLACK and player_color == 'black')
    
    children = node.variations
    
    # We only care about positions where the user has choices stored
    if is_player_turn and children:
        # Construct a position key (exclude halfmove clock and fullmove number)
        # This allows us to perfectly catch transpositions across different games
        pos_key = " ".join(board.fen().split()[:4])
        
        for child in children:
            repertoire_moves[pos_key].add(child.move)
        
        # Save the path of moves to reconstruct this line later if it's a duplicate
        if pos_key not in position_paths:
            position_paths[pos_key] = list(current_path)
            
    # Deep dive into all variations
    for child in children:
        board.push(child.move)
        current_path.append(child.move)
        
        traverse_tree(child, board, player_color, repertoire_moves, position_paths, current_path)
        
        current_path.pop()
        board.pop()

def main():
    print("=" * 45)
    print("   CHESS REPERTOIRE DUPLICATE CHECKER   ")
    print("=" * 45)
    
    # 1. Get user perspective
    while True:
        color = input("Is this database from 'white' or 'black' perspective? ").strip().lower()
        if color in ['white', 'black']:
            break
        print("❌ Invalid entry. Please type 'white' or 'black'.")
        
    # 2. Get file path
    while True:
        pgn_path = input("Enter the path to your PGN file: ").strip()
        # Clean quotes if user dragged and dropped the file into the terminal
        pgn_path = pgn_path.strip('"').strip("'")
        if os.path.exists(pgn_path):
            break
        print("❌ File not found. Please verify the path.")
        
    print("\nParsing PGN database and mapping move choices...")
    
    repertoire_moves = defaultdict(set)
    position_paths = {}
    game_count = 0
    
    start_time = datetime.datetime.now()
    
    # Open file with 'ignore' error handling to bypass weird formatting/encoding issues
    with open(pgn_path, "r", encoding="utf-8", errors="ignore") as pgn_file:
        while True:
            game = chess.pgn.read_game(pgn_file)
            if game is None:
                break
            
            game_count += 1
            board = game.board()
            traverse_tree(game, board, color, repertoire_moves, position_paths, [])
            
    # Filter positions where the user assigned more than 1 response
    duplicates = {pos: moves for pos, moves in repertoire_moves.items() if len(moves) > 1}
    
    end_time = datetime.datetime.now()
    elapsed = (end_time - start_time).total_seconds()
    
    print(f"📊 Processed {game_count} games/studies in {elapsed:.2f} seconds.")
    
    if not duplicates:
        print("✅ Success! Your repertoire is completely clean. One response per position.")
        return
        
    print(f"⚠️ Found {len(duplicates)} positions containing duplicate player choices.")
    
    # 3. Create the duplicate report PGN file with updated dynamic naming
    date_str = datetime.datetime.now().strftime("%d%m%Y")
    output_filename = f"{color}duplicatemove{date_str}.pgn"
    
    with open(output_filename, "w", encoding="utf-8") as out_file:
        for i, (pos_key, moves) in enumerate(duplicates.items(), start=1):
            report_game = chess.pgn.Game()
            
            # Setup metadata headers
            report_game.headers["Event"] = f"Duplicate Choice #{i}"
            report_game.headers["Site"] = "Repertoire Optimizer"
            report_game.headers["Date"] = datetime.datetime.now().strftime("%Y.%m.%d")
            report_game.headers["Round"] = "-"
            report_game.headers["White"] = "My Repertoire" if color == 'white' else "Opponent"
            report_game.headers["Black"] = "Opponent" if color == 'white' else "My Repertoire"
            report_game.headers["Result"] = "*"
            
            # Reconstruct the line leading to the conflict
            path = position_paths[pos_key]
            node = report_game
            for move in path:
                node = node.add_main_variation(move)
            
            # Sort moves deterministically (e.g., e4 before d4)
            sorted_moves = sorted(list(moves), key=lambda m: m.uci())
            
            # Write first choice as main line, subsequent choices as variations
            node.add_main_variation(sorted_moves[0])
            for alt_move in sorted_moves[1:]:
                node.add_variation(alt_move)
                
            # Export the constructed conflict game to the report file
            out_file.write(str(report_game) + "\n\n")
            
    print(f"💾 Discrepancies written to: {os.path.abspath(output_filename)}")
    print("You can open this file in Hiarcs Chess Explorer Pro, SCID, ScidvsPC, or Lichess to view. And you can then update your repertoire wherever you store it.")

if __name__ == "__main__":
    main()