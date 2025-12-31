import streamlit as st
import uuid
import ollama
from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# --- 1. PAGE CONFIG & STYLING ---
st.set_page_config(page_title="Code GenAi", layout="wide", page_icon="🤖")
# Custom CSS to match the reference image and fix the layout
st.markdown("""
    <style>
    /* Main Background and Text */
    .stApp { background-color: #1e1e2e; color: #cdd6f4; }
    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: #181825;
        border-right: 1px solid #313244;
        min-width: 260px;
    }


    /* Chat Bubble Styling */
    .stChatMessage { padding: 1rem; border-radius: 15px; margin-bottom: 10px; }
    [data-testid="stChatMessageUser"] {
        background-color: #313244 !important;
        flex-direction: row-reverse;
        text-align: right;
    }
            

    [data-testid="stChatMessageAssistant"] {
        background-color: #45475a !important;
    }

    /* Input Bar Fixing */
    .stChatInputContainer {
        padding-bottom: 20px;
        background-color: transparent !important;
    }
            

       /* Buttons */
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        background-color: #313244;
        color: white;
        border: 1px solid #45475a;
        transition: 0.3s;
    }
            

    .stButton>button:hover {
        border-color: #89b4fa;
        color: #89b4fa;
    }
            

    </style>
        
    """, unsafe_allow_html=True)

# --- 2. SESSION STATE INITIALIZATION ---
if "chats" not in st.session_state:
    # { chat_id: { "name": str, "messages": [ {role, content} ] } }
    default_id = str(uuid.uuid4())
    st.session_state.chats = {default_id: {"name": "Chat 1", "messages": []}}
    st.session_state.current_chat_id = default_id

# --- 3. HELPER FUNCTIONS ---
def get_models():
    """Fetches local Ollama models dynamically."""
    try:
        models_info = ollama.list()
        return [m['name'] for m in models_info['models']]
    except Exception:
        return ["llama3:latest"]

# --- 4. SIDEBAR (HISTORY & OCR) ---
with st.sidebar:
    st.title("🤖 Code GenAi")

    # New Chat Button
    if st.button("＋ New Chat"):
        new_id = str(uuid.uuid4())
        chat_count = len(st.session_state.chats) + 1
        st.session_state.chats[new_id] = {"name": f"Chat {chat_count}", "messages": []}
        st.session_state.current_chat_id = new_id
        st.rerun()

    st.write("---")
    st.subheader("Chat History")
    for cid, data in st.session_state.chats.items():
        # Highlight active chat
        btn_type = "primary" if cid == st.session_state.current_chat_id else "secondary"
        if st.button(data["name"], key=cid):
            st.session_state.current_chat_id = cid
            st.rerun()

    st.write("---")
    st.subheader("OCR Support")
    uploaded_file = st.file_uploader("", type=["png", "jpg", "jpeg"])

    extracted_text = ""
    if uploaded_file:
        img = Image.open(uploaded_file)
        st.image(img, caption="Reference Image", use_column_width=True)
        with st.spinner("Reading image..."):
            extracted_text = pytesseract.image_to_string(img)
            if extracted_text:
                st.success("Text captured!")
            else:
                st.warning("No text found.")

# --- 5. TOP NAV (MODEL SELECT) ---
col_space, col_model = st.columns([6, 2])
with col_model:
    avail_models = get_models()
    selected_model = st.selectbox("Model", options=avail_models, label_visibility="collapsed")

# --- 6. MAIN CHAT INTERFACE ---
curr_chat = st.session_state.chats[st.session_state.current_chat_id]

# Display Chat History
for msg in curr_chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat Input Logic
if prompt := st.chat_input("Type a message..."):
    # Combine OCR text with prompt if available
    full_user_input = prompt
    if extracted_text:
        full_user_input = f"Context from Image:\n{extracted_text}\n\nUser Question: {prompt}"

    # Append and Display User Message
    curr_chat["messages"].append({"role": "user", "content": full_user_input})
    with st.chat_message("user"):
        st.markdown(prompt) # Only show the prompt to the user, keep context hidden or visible?
        # (Usually cleaner to show just the prompt but send context to AI)

    # Generate AI Response
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

    
        try:
            # Streaming from Ollama
            stream = ollama.chat(
                model=selected_model,
                messages=curr_chat["messages"],
                stream=True,

            )
           
            for chunk in stream:
                content = chunk['message']['content']
                full_response += content
                response_placeholder.markdown(full_response + "▌")

            response_placeholder.markdown(full_response)
            curr_chat["messages"].append({"role": "assistant", "content": full_response})

        except Exception as e:
            st.error(f"Error connecting to Ollama: {e}")