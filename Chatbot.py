
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="FinSave AI",
    page_icon="🤖",
    layout="wide"
)

GEMINI_MODEL = "gemini-3.5-flash-lite"

st.title("🤖 FinSave AI Chatbot")
st.caption("Trợ lý tài chính cá nhân của bạn")

# Lấy API Key
try:
    api_key = st.secrets["GOOGLE_API_KEY"]
except Exception:
    api_key = ""

if not api_key:
    st.error("Chưa cấu hình GOOGLE_API_KEY trong Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=api_key)

SYSTEM_INSTRUCTION = """
Bạn là FinSave AI, trợ lý tài chính cá nhân.
Hãy trả lời bằng tiếng Việt.
Hỗ trợ người dùng về:
- Tính lãi đơn, lãi kép.
- Tiết kiệm ngân hàng.
- Lập kế hoạch tiết kiệm.
- Quản lý tài chính cá nhân.

Trình bày rõ ràng, dễ hiểu.
Không tự bịa lãi suất ngân hàng.
"""

if "finsave_chat" not in st.session_state:
    st.session_state.finsave_chat = []

# Nút xóa lịch sử
if st.button("🗑️ Xóa cuộc trò chuyện"):
    st.session_state.finsave_chat = []
    st.rerun()

# Hiển thị tin nhắn
for msg in st.session_state.finsave_chat:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Nhập câu hỏi
question = st.chat_input("Bạn muốn hỏi FinSave AI điều gì?")

if question:
    st.session_state.finsave_chat.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    contents = []

    for msg in st.session_state.finsave_chat:
        role = "model" if msg["role"] == "assistant" else "user"

        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])]
            )
        )

    try:
        with st.chat_message("assistant"):
            with st.spinner("FinSave AI đang suy nghĩ..."):
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        max_output_tokens=2048
                    )
                )

                answer = response.text or "Mình chưa tạo được câu trả lời."

                st.markdown(answer)

        st.session_state.finsave_chat.append({
            "role": "assistant",
            "content": answer
        })

    except Exception as e:
        st.error(f"Lỗi Gemini API: {e}")
        st.session_state.finsave_chat.pop()
