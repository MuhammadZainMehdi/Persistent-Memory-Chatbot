import streamlit as st
from streamlit_cookies_manager import EncryptedCookieManager
from groq import Groq
from mem0 import MemoryClient
import uuid
import os

# ---------------- CONFIG ----------------
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
mem0_client = MemoryClient(api_key=os.environ.get("MEM0_API"))

# ---------------- USER ID WITH COOKIE ----------------
cookies = EncryptedCookieManager(
    prefix=os.environ.get("PREFIX"),
    password=os.environ.get("PASSWORD")
)

if not cookies.ready():
    st.stop()

def get_user_id():
    """
    Get existing user ID from cookie or create a new one.
    This ensures the same user is recognized across sessions.
    """
    if "user_id" not in cookies:
        cookies["user_id"] = f"user_{uuid.uuid4().hex[:12]}"
        cookies.save()

    user_id = cookies["user_id"]
    return user_id

# ---------------- MEMORY ----------------
def add_to_memory(user_id, message):
    mem0_client.add(
        messages=message,
        user_id=user_id
    )

def get_memories(user_id, query):
    result = mem0_client.search(
        query=query,
        filters={"user_id": user_id}
    )
    return result

# ---------------- RESPONSE ----------------
def generate_response(user_id, user_message):
    memories = get_memories(user_id, user_message)
    
    system_prompt = 'You are a helpful assistant.'
    system_prompt += f"\n\nWhat you remember about this user:\n{memories}"

    messages = [
        {"role": "system", "content": system_prompt}
    ]
    
    for msg in st.session_state.messages:
        messages.append(msg)


    messages.append(
        {"role": "user", "content": user_message}
    )
    completion = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        max_tokens=1000
    )
    
    response = completion.choices[0].message.content

    messages.append(
        {'role': 'assistant', 'content': response}
    )
    # Add to memory
    add_to_memory(user_id, user_message)

    return response

# ---------------- STREAMLIT UI ----------------
st.set_page_config(page_title="Memory Chatbot", page_icon="🤖")

if 'messages' not in st.session_state:
    st.session_state.messages = []

user_id = get_user_id()

st.title("💬 Persistent Memory Chatbot")

# Display chat messages
for msg in st.session_state.messages:
    if msg["role"] == "user":
        st.chat_message("user").write(msg["content"])
    else:
        st.chat_message("assistant").write(msg["content"])

st.markdown("---")

# Chat input at the bottom
if user_input := st.chat_input("Type your message here..."):
    # Add user message to session state
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    # Generate assistant response
    response = generate_response(user_id, user_input)
    
    # Add assistant message to session state
    st.session_state.messages.append({"role": "assistant", "content": response})
    
    st.rerun()

# Sidebar
with st.sidebar:
    st.header("Options")
    
    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.rerun()
