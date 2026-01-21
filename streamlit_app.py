import streamlit as st
import random
import time
import requests
import json
import math

# ==========================================
# 0. CONFIG & THEME
# ==========================================
st.set_page_config(page_title="FIFO Tic-Tac-Toe Ultimate", page_icon="🎮", layout="centered")

st.markdown("""
    <style>
    .stApp { background-color: #1e1e2e; }
    h1, h2, h3, p, span, label, div { color: #cdd6f4 !important; font-family: 'Segoe UI'; }
    .stButton>button {
        background-color: #313244; color: white; border: none;
        border-radius: 8px; font-size: 24px; height: 80px; width: 100%;
        transition: 0.3s;
    }
    .stButton>button:hover { background-color: #45475a; color: #89b4fa; border: 1px solid #89b4fa; }
    .stSelectbox > div > div { background-color: #313244; color: white; }
    .stTextInput>div>div>input { background-color: #313244; color: white; }
    </style>
""", unsafe_allow_html=True)

# Constants
PLAYER_X = 'X'
PLAYER_O = 'O'
EMPTY = ' '

# --- CLOUD NETWORKING SETUP ---
BASE_URL = "https://keyvalue.immanuel.co/api/KeyVal/GetValue/"
POST_URL = "https://keyvalue.immanuel.co/api/KeyVal/UpdateValue/"
APP_ID = "mnnit_tictactoe_final_" 

# ==========================================
# 1. GAME LOGIC (BRAIN)
# ==========================================
class GameLogic:
    def __init__(self, n):
        self.n = n
        self.total_cells = n * n
        self.board = [EMPTY] * self.total_cells
        # Helper lists for AI (not strictly used in cloud state but good for local)
        self.move_queues = {PLAYER_X: [], PLAYER_O: []}

    def check_winner(self, board, player):
        n = self.n
        # Rows
        for r in range(n):
            if all(board[r*n + c] == player for c in range(n)): return True
        # Cols
        for c in range(n):
            if all(board[r*n + c] == player for r in range(n)): return True
        # Diags
        if all(board[i*n + i] == player for i in range(n)): return True
        if all(board[i*n + (n-1-i)] == player for i in range(n)): return True
        return False

    def get_valid_moves(self, board):
        return [i for i, x in enumerate(board) if x == EMPTY]

    def minimax(self, board, d, is_max, alpha, beta, max_d, player_sign, opp_sign):
        # Check terminal states
        if self.check_winner(board, opp_sign): return 1000 - d
        if self.check_winner(board, player_sign): return -1000 + d
        if d >= max_d or not self.get_valid_moves(board): return 0

        moves = self.get_valid_moves(board)
        
        if is_max:
            max_eval = -math.inf
            for move in moves:
                board[move] = opp_sign
                eval = self.minimax(board, d+1, False, alpha, beta, max_d, player_sign, opp_sign)
                board[move] = EMPTY
                max_eval = max(max_eval, eval)
                alpha = max(alpha, eval)
                if beta <= alpha: break
            return max_eval
        else:
            min_eval = math.inf
            for move in moves:
                board[move] = player_sign
                eval = self.minimax(board, d+1, True, alpha, beta, max_d, player_sign, opp_sign)
                board[move] = EMPTY
                min_eval = min(min_eval, eval)
                beta = min(beta, eval)
                if beta <= alpha: break
            return min_eval

    def best_move_ai(self, board, difficulty):
        valid_moves = self.get_valid_moves(board)
        if not valid_moves: return None
        
        # Easy: Random
        if difficulty == 'EASY': return random.choice(valid_moves)

        # Hard/Medium: Minimax
        best_val = -math.inf
        best_move = None
        depth = 2 if difficulty == 'MEDIUM' else 4
        
        # Center bias
        center = len(board) // 2
        valid_moves.sort(key=lambda x: abs(x - center))

        for move in valid_moves:
            board[move] = PLAYER_O # AI is usually 'O' in local
            val = self.minimax(board, 0, False, -math.inf, math.inf, depth, PLAYER_X, PLAYER_O)
            board[move] = EMPTY
            if val > best_val:
                best_val = val
                best_move = move
        return best_move

# ==========================================
# 2. STATE MANAGEMENT
# ==========================================
if 'board' not in st.session_state:
    st.session_state.board = []
    st.session_state.turn = PLAYER_X
    st.session_state.game_mode = "MENU" # MENU, PLAYING_LOCAL, PLAYING_ONLINE
    st.session_state.sub_mode = "AI"    # AI, FRIEND
    st.session_state.my_role = PLAYER_X # Only relevant for Online
    st.session_state.n = 3
    st.session_state.move_queue_x = []
    st.session_state.move_queue_o = []
    st.session_state.room_id = ""
    st.session_state.difficulty = "HARD"
    st.session_state.p1_name = "Player 1"
    st.session_state.p2_name = "AI"

# ==========================================
# 3. HELPER FUNCTIONS
# ==========================================
def reset_game(n):
    st.session_state.board = [EMPTY] * (n*n)
    st.session_state.turn = PLAYER_X
    st.session_state.move_queue_x = []
    st.session_state.move_queue_o = []
    st.session_state.n = n

def send_to_cloud(room_id, data):
    url = f"{POST_URL}{APP_ID}{room_id}/{json.dumps(data)}"
    try: requests.post(url)
    except: pass

def fetch_from_cloud(room_id):
    url = f"{BASE_URL}{APP_ID}{room_id}"
    try:
        r = requests.get(url, timeout=1)
        if r.status_code == 200: return json.loads(r.text)
    except: pass
    return None

def check_win_global(board, n):
    logic = GameLogic(n)
    if logic.check_winner(board, PLAYER_X): return PLAYER_X
    if logic.check_winner(board, PLAYER_O): return PLAYER_O
    return None

def make_move_logic(idx, player):
    # Update Board
    st.session_state.board[idx] = player
    
    # FIFO Logic
    queue = st.session_state.move_queue_x if player == PLAYER_X else st.session_state.move_queue_o
    queue.append(idx)
    
    if len(queue) > st.session_state.n:
        removed = queue.pop(0)
        st.session_state.board[removed] = EMPTY
        
    # Save back to state
    if player == PLAYER_X: st.session_state.move_queue_x = queue
    else: st.session_state.move_queue_o = queue

# ==========================================
# 4. MAIN UI FLOW
# ==========================================
def main():
    st.title("FIFO TIC-TAC-TOE ⚡")

    # ----------------------------------------
    # SCENE 1: MAIN MENU
    # ----------------------------------------
    if st.session_state.game_mode == "MENU":
        st.write("### Choose Game Mode")
        
        mode_choice = st.radio("Select Mode:", ["🤖 Play vs AI", "🤝 Play vs Local Friend", "🌍 Play Online (Multiplayer)"])
        
        st.write("---")
        
        # --- INPUTS BASED ON SELECTION ---
        col1, col2 = st.columns(2)
        with col1:
            n_val = st.selectbox("Grid Size", [3, 4, 5])
            
        if mode_choice == "🤖 Play vs AI":
            with col2:
                diff = st.selectbox("Difficulty", ["EASY", "MEDIUM", "HARD"], index=2)
            if st.button("🚀 Start Game", use_container_width=True):
                reset_game(n_val)
                st.session_state.game_mode = "PLAYING_LOCAL"
                st.session_state.sub_mode = "AI"
                st.session_state.difficulty = diff
                st.session_state.p1_name = "You"
                st.session_state.p2_name = "AI"
                st.rerun()

        elif mode_choice == "🤝 Play vs Local Friend":
            with col2:
                p2 = st.text_input("Friend's Name", "Player 2")
            if st.button("🚀 Start Game", use_container_width=True):
                reset_game(n_val)
                st.session_state.game_mode = "PLAYING_LOCAL"
                st.session_state.sub_mode = "FRIEND"
                st.session_state.p1_name = "Player 1"
                st.session_state.p2_name = p2
                st.rerun()

        elif mode_choice == "🌍 Play Online (Multiplayer)":
            with col2:
                room_code = st.text_input("Enter Room Code (Unique)", "").strip()
            
            c1, c2 = st.columns(2)
            with c1:
                if st.button("🔥 Create Room (Host)", use_container_width=True):
                    if room_code:
                        reset_game(n_val)
                        st.session_state.game_mode = "PLAYING_ONLINE"
                        st.session_state.room_id = room_code
                        st.session_state.my_role = PLAYER_X
                        # Initial Cloud Push
                        data = {
                            "board": st.session_state.board, "turn": PLAYER_X,
                            "qx": [], "qo": [], "ts": time.time(), "n": n_val
                        }
                        send_to_cloud(room_code, data)
                        st.rerun()
                    else: st.error("Enter a Room Code!")
            
            with c2:
                if st.button("🚀 Join Room", use_container_width=True):
                    if room_code:
                        # Fetch N from cloud or assume default
                        st.session_state.room_id = room_code
                        st.session_state.game_mode = "PLAYING_ONLINE"
                        st.session_state.my_role = PLAYER_O
                        # Fetch initial state to set N
                        init_data = fetch_from_cloud(room_code)
                        if init_data:
                            st.session_state.n = init_data.get("n", 3)
                            st.session_state.board = init_data.get("board", [EMPTY]*(st.session_state.n**2))
                        st.rerun()
                    else: st.error("Enter a Room Code!")

        st.info("💡 **FIFO Rule:** If board is full (N pieces), placing a new one removes your oldest piece!")

    # ----------------------------------------
    # SCENE 2: GAMEPLAY (LOCAL & ONLINE)
    # ----------------------------------------
    else:
        # --- HEADER ---
        p1 = st.session_state.p1_name if st.session_state.game_mode == "PLAYING_LOCAL" else "Player X"
        p2 = st.session_state.p2_name if st.session_state.game_mode == "PLAYING_LOCAL" else "Player O"
        
        # Turn Display
        turn_msg = f"{p1}'s Turn (X)" if st.session_state.turn == PLAYER_X else f"{p2}'s Turn (O)"
        
        # ONLINE POLLING
        if st.session_state.game_mode == "PLAYING_ONLINE":
            # Show Role
            st.caption(f"You are Player {st.session_state.my_role} | Room: {st.session_state.room_id}")
            if st.session_state.turn != st.session_state.my_role:
                st.warning(f"⏳ Waiting for Opponent...")
                time.sleep(1.5)
                data = fetch_from_cloud(st.session_state.room_id)
                if data and data.get("turn") == st.session_state.my_role:
                    st.session_state.board = data["board"]
                    st.session_state.move_queue_x = data["qx"]
                    st.session_state.move_queue_o = data["qo"]
                    st.session_state.turn = st.session_state.my_role
                    st.session_state.n = data.get("n", 3)
                    st.rerun()
            else:
                st.success("🟢 Your Turn!")
        else:
            st.markdown(f"<h3 style='text-align:center; color:#fab387'>{turn_msg}</h3>", unsafe_allow_html=True)

        # --- BOARD RENDER ---
        n = st.session_state.n
        winner = check_win_global(st.session_state.board, n)

        if winner:
            st.balloons()
            win_text = f"🏆 {p1 if winner == PLAYER_X else p2} WINS!"
            st.markdown(f"<h1 style='text-align:center; color:#a6e3a1'>{win_text}</h1>", unsafe_allow_html=True)
            if st.button("⬅ Back to Menu"):
                st.session_state.game_mode = "MENU"
                st.rerun()
        else:
            # Draw Grid
            for i in range(n):
                cols = st.columns(n)
                for j in range(n):
                    idx = i*n + j
                    val = st.session_state.board[idx]
                    label = val if val != EMPTY else " "
                    
                    with cols[j]:
                        # Disabled Logic
                        is_disabled = (val != EMPTY)
                        if st.session_state.game_mode == "PLAYING_ONLINE":
                            if st.session_state.turn != st.session_state.my_role: is_disabled = True
                        
                        if st.button(label, key=f"btn_{idx}", disabled=is_disabled, use_container_width=True):
                            # --- MOVE HANDLING ---
                            make_move_logic(idx, st.session_state.turn)
                            
                            # Switch Turn locally
                            next_t = PLAYER_O if st.session_state.turn == PLAYER_X else PLAYER_X
                            st.session_state.turn = next_t
                            
                            # If Online -> Push to Cloud
                            if st.session_state.game_mode == "PLAYING_ONLINE":
                                d = {
                                    "board": st.session_state.board,
                                    "turn": next_t,
                                    "qx": st.session_state.move_queue_x,
                                    "qo": st.session_state.move_queue_o,
                                    "ts": time.time(),
                                    "n": n
                                }
                                send_to_cloud(st.session_state.room_id, d)
                                st.rerun()

                            # If Local AI -> Trigger AI
                            elif st.session_state.sub_mode == "AI" and next_t == PLAYER_O:
                                # Small delay for realism
                                with st.spinner("AI is thinking..."):
                                    logic = GameLogic(n)
                                    ai_move = logic.best_move_ai(st.session_state.board, st.session_state.difficulty)
                                    if ai_move is not None:
                                        make_move_logic(ai_move, PLAYER_O)
                                        st.session_state.turn = PLAYER_X
                                st.rerun()
                                
                            # If Local Friend -> Just Rerun to update UI
                            else:
                                st.rerun()

        st.write("---")
        if st.button("⬅ Quit to Menu"):
            st.session_state.game_mode = "MENU"
            st.rerun()

if __name__ == "__main__":
    main()
