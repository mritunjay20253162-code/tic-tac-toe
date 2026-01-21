import streamlit as st
import random
import time
import requests
import json

# ==========================================
# 0. CONFIG & THEME
# ==========================================
st.set_page_config(page_title="Cloud Tic-Tac-Toe", page_icon="⚡", layout="centered")

# Custom Cyberpunk CSS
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
    .stTextInput>div>div>input { background-color: #313244; color: white; }
    </style>
""", unsafe_allow_html=True)

# --- CLOUD NETWORKING (JSONBIN.IO SUBSTITUTE) ---
# Hum ek free key-value store use karenge taaki bina database setup kiye multiplayer chale.
# Service: keyvalue.immanuel.co (Free, No Auth required for simple projects)
BASE_URL = "https://keyvalue.immanuel.co/api/KeyVal/GetValue/"
POST_URL = "https://keyvalue.immanuel.co/api/KeyVal/UpdateValue/"
# Note: For a serious production app, use Firebase. For college project, this allows instant play.
APP_ID = "mnnit_project_tictactoe_" # Prefix to avoid collision

def send_move_to_cloud(room_id, board_data):
    # Data bhejna
    url = f"https://keyvalue.immanuel.co/api/KeyVal/UpdateValue/{APP_ID}{room_id}/{json.dumps(board_data)}"
    try:
        requests.post(url)
    except:
        pass

def get_game_from_cloud(room_id):
    # Data mangwana
    url = f"https://keyvalue.immanuel.co/api/KeyVal/GetValue/{APP_ID}{room_id}"
    try:
        resp = requests.get(url, timeout=2)
        if resp.status_code == 200:
            return json.loads(resp.text)
    except:
        return None
    return None

# ==========================================
# 1. GAME LOGIC
# ==========================================
PLAYER_X = 'X'
PLAYER_O = 'O'
EMPTY = ' '

def check_winner(board, n):
    # Rows, Cols, Diags
    lines = []
    # Rows
    for r in range(n): lines.append([board[r*n + c] for c in range(n)])
    # Cols
    for c in range(n): lines.append([board[r*n + c] for r in range(n)])
    # Diags
    lines.append([board[i*n + i] for i in range(n)])
    lines.append([board[i*n + (n-1-i)] for i in range(n)])
    
    for line in lines:
        if all(x == PLAYER_X for x in line): return PLAYER_X
        if all(x == PLAYER_O for x in line): return PLAYER_O
    return None

# ==========================================
# 2. STATE MANAGEMENT
# ==========================================
if 'board' not in st.session_state:
    st.session_state.board = [EMPTY] * 9
    st.session_state.turn = PLAYER_X
    st.session_state.my_role = None # 'X' or 'O'
    st.session_state.room_id = ""
    st.session_state.game_mode = "MENU" # MENU, PLAYING
    st.session_state.n = 3
    st.session_state.msg = ""
    st.session_state.move_queue_x = []
    st.session_state.move_queue_o = []

# ==========================================
# 3. UI FUNCTIONS
# ==========================================
def reset_game(n):
    st.session_state.board = [EMPTY] * (n*n)
    st.session_state.turn = PLAYER_X
    st.session_state.move_queue_x = []
    st.session_state.move_queue_o = []
    st.session_state.msg = ""

def handle_click(i):
    # Sirf tab click maano jab meri baari ho
    if st.session_state.turn != st.session_state.my_role:
        st.toast("⏳ Not your turn!")
        return
    
    if st.session_state.board[i] != EMPTY:
        return

    # 1. Local Update
    st.session_state.board[i] = st.session_state.my_role
    
    # FIFO Logic
    queue = st.session_state.move_queue_x if st.session_state.my_role == PLAYER_X else st.session_state.move_queue_o
    queue.append(i)
    if len(queue) > st.session_state.n:
        removed = queue.pop(0)
        st.session_state.board[removed] = EMPTY

    # Turn Switch
    next_turn = PLAYER_O if st.session_state.my_role == PLAYER_X else PLAYER_X
    
    # 2. Cloud Update
    data = {
        "board": st.session_state.board,
        "turn": next_turn,
        "qx": st.session_state.move_queue_x,
        "qo": st.session_state.move_queue_o,
        "last_move": time.time() # timestamp to force update
    }
    send_move_to_cloud(st.session_state.room_id, data)
    st.session_state.turn = next_turn
    st.rerun()

# ==========================================
# 4. MAIN APP
# ==========================================
def main():
    st.title("FIFO TIC-TAC-TOE (Online) 🌍")

    # --- MENU SCREEN ---
    if st.session_state.game_mode == "MENU":
        st.markdown("### 📡 Multiplayer Setup")
        
        name = st.text_input("Enter Your Name", "Player 1")
        room = st.text_input("Create/Enter Room Code (e.g., MNNIT123)", "").strip()
        n_size = st.selectbox("Grid Size", [3, 4, 5])
        
        col1, col2 = st.columns(2)
        
        # CREATE ROOM
        with col1:
            if st.button("🔥 Create Game (Host)", use_container_width=True):
                if not room:
                    st.error("Enter a Room Code!")
                else:
                    st.session_state.room_id = room
                    st.session_state.my_role = PLAYER_X
                    st.session_state.n = n_size
                    st.session_state.game_mode = "PLAYING"
                    reset_game(n_size)
                    # Initial Push
                    data = {
                        "board": st.session_state.board,
                        "turn": PLAYER_X,
                        "qx": [], "qo": [],
                        "last_move": time.time()
                    }
                    send_move_to_cloud(room, data)
                    st.rerun()

        # JOIN ROOM
        with col2:
            if st.button("🚀 Join Game", use_container_width=True):
                if not room:
                    st.error("Enter a Room Code!")
                else:
                    st.session_state.room_id = room
                    st.session_state.my_role = PLAYER_O
                    st.session_state.n = n_size # Assuming user knows size, or we fetch from cloud
                    st.session_state.game_mode = "PLAYING"
                    st.rerun()
        
        st.info("💡 **How to play:** Create a unique Room Code. Share it with your friend. One creates, other joins.")

    # --- GAME SCREEN ---
    elif st.session_state.game_mode == "PLAYING":
        
        # --- AUTO REFRESH / POLLING LOGIC ---
        # Agar meri baari nahi hai, toh cloud check karte raho
        if st.session_state.turn != st.session_state.my_role:
            time.sleep(1) # Thoda wait taaki spam na ho
            cloud_data = get_game_from_cloud(st.session_state.room_id)
            
            if cloud_data:
                # Update Local State from Cloud
                if cloud_data.get("turn") == st.session_state.my_role:
                    st.session_state.board = cloud_data["board"]
                    st.session_state.move_queue_x = cloud_data["qx"]
                    st.session_state.move_queue_o = cloud_data["qo"]
                    st.session_state.turn = st.session_state.my_role
                    st.rerun() # Refresh UI to show new move
                else:
                    st.empty() # Hack to keep script running/refreshing slightly
                    st.rerun()

        # --- UI HEADER ---
        role_color = "#89b4fa" if st.session_state.my_role == PLAYER_X else "#f38ba8"
        st.markdown(f"<h2 style='text-align:center; color:{role_color}'>You are Player {st.session_state.my_role}</h2>", unsafe_allow_html=True)
        
        if st.session_state.turn == st.session_state.my_role:
            st.success("🟢 YOUR TURN!")
        else:
            st.warning("🔴 WAITING FOR OPPONENT...")

        # --- BOARD ---
        n = st.session_state.n
        winner = check_winner(st.session_state.board, n)

        if winner:
            st.balloons()
            st.markdown(f"<h1 style='text-align:center; color:#a6e3a1'>🏆 PLAYER {winner} WINS! 🏆</h1>", unsafe_allow_html=True)
            if st.button("⬅ Back to Menu"):
                st.session_state.game_mode = "MENU"
                st.rerun()
        else:
            # Grid Drawing
            for i in range(n):
                cols = st.columns(n)
                for j in range(n):
                    idx = i*n + j
                    val = st.session_state.board[idx]
                    label = val if val != EMPTY else " "
                    
                    with cols[j]:
                        # Disable button if not my turn or taken
                        disabled = (st.session_state.turn != st.session_state.my_role) or (val != EMPTY)
                        if st.button(label, key=f"btn_{idx}", use_container_width=True, disabled=disabled):
                            handle_click(idx)

        st.markdown("---")
        st.caption(f"Room Code: {st.session_state.room_id} | FIFO Rule Active")

if __name__ == "__main__":
    main()