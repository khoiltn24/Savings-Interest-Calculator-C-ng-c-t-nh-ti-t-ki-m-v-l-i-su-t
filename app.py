
import os
import streamlit as st
from google import genai
from google.genai import types

# =========================
# CẤU HÌNH
# =========================

st.set_page_config(
    page_title="FinSave - AI Chatbot",
    page_icon="💰",
    layout="wide"
)

GEMINI_MODEL = "gemini-3.5-flash-lite"


# =========================
# KẾT NỐI GEMINI
# =========================

def get_secret(name):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, "")


def get_api_key():
    return get_secret("GOOGLE_API_KEY")


def get_ai_client():
    api_key = get_api_key()

    if not api_key:
        return None

    return genai.Client(api_key=api_key)


SYSTEM_INSTRUCTION = """
Bạn là FinSave AI, trợ lý tài chính cá nhân.

Nhiệm vụ:
- Giải thích kiến thức tiết kiệm và lãi suất.
- Hướng dẫn tính lãi đơn, lãi kép.
- Hỗ trợ lập kế hoạch tiết kiệm.
- Giải thích cách sử dụng ứng dụng FinSave.

Hãy trả lời bằng tiếng Việt, rõ ràng, dễ hiểu.
Không tự bịa lãi suất ngân hàng hoặc thông tin tài chính.
Nếu thiếu dữ liệu, hãy hỏi lại người dùng.
"""


# =========================
# KHỞI TẠO LỊCH SỬ CHAT
# =========================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


# =========================
# GIAO DIỆN
# =========================

st.title("💰 FinSave - Trợ lý tài chính AI")

st.write(
    "Xin chào! Mình là FinSave AI. "
    "Bạn có thể hỏi mình về tiết kiệm, lãi suất và quản lý tài chính."
)

with st.sidebar:
    st.header("FinSave AI")

    if get_api_key():
        st.success("Gemini API đã được kết nối")
    else:
        st.error("Chưa tìm thấy GOOGLE_API_KEY")

    st.caption(f"Model: {GEMINI_MODEL}")

    if st.button("🗑️ Xóa lịch sử trò chuyện"):
        st.session_state.chat_history = []
        st.rerun()


# =========================
# HIỂN THỊ LỊCH SỬ CHAT
# =========================

for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# =========================
# GỬI CÂU HỎI
# =========================

user_message = st.chat_input("Nhập câu hỏi của bạn...")

if user_message:

    client = get_ai_client()

    if client is None:
        st.error(
            "Chưa có API Key. "
            "Hãy kiểm tra file .streamlit/secrets.toml"
        )

    else:
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_message
        })

        with st.chat_message("user"):
            st.markdown(user_message)

        try:
            with st.chat_message("assistant"):
                with st.spinner("FinSave AI đang suy nghĩ..."):

                    contents = []

                    for message in st.session_state.chat_history:
                        role = (
                            "model"
                            if message["role"] == "assistant"
                            else "user"
                        )

                        contents.append(
                            types.Content(
                                role=role,
                                parts=[
                                    types.Part.from_text(
                                        text=message["content"]
                                    )
                                ]
                            )
                        )

                    response = client.models.generate_content(
                        model=GEMINI_MODEL,
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=SYSTEM_INSTRUCTION,
                            max_output_tokens=2048
                        )
                    )

                    answer = response.text

                    if not answer:
                        answer = "Mình chưa tạo được câu trả lời. Bạn thử hỏi lại nhé."

                    st.markdown(answer)

            st.session_state.chat_history.append({
                "role": "assistant",
                "content": answer
            })

        except Exception as e:
            st.error(f"Lỗi khi gọi Gemini API: {e}")

            # Xóa câu hỏi vừa gửi nếu API gặp lỗi
            st.session_state.chat_history.pop()

