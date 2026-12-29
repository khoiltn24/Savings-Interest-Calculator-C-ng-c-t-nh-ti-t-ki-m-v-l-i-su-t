
import os
import streamlit as st
from google import genai
from google.genai import types

streamlit run app.py
# =====================================================
# 1. APP CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="FinSave - Trợ lý tài chính AI",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

GEMINI_MODEL = "gemini-3.5-flash-lite"


# =====================================================
# 2. GEMINI API CONFIGURATION
# =====================================================

def get_secret(name):
    """Lấy giá trị từ Streamlit Secrets hoặc biến môi trường."""

    try:
        value = st.secrets[name]

        if value:
            return value

    except Exception:
        pass

    return os.getenv(name, "")


def get_api_key():
    return get_secret("GOOGLE_API_KEY")


def get_ai_client():
    """Khởi tạo Gemini Client."""

    api_key = get_api_key()

    if not api_key:
        return None

    return genai.Client(api_key=api_key)


# =====================================================
# 3. SYSTEM INSTRUCTION
# =====================================================

SYSTEM_INSTRUCTION = """
Bạn là FinSave AI, trợ lý tài chính thông minh của ứng dụng FinSave.

NHIỆM VỤ:

1. Hỗ trợ người dùng tìm hiểu kiến thức tài chính cá nhân.
2. Giải thích về tiết kiệm, lãi suất ngân hàng và đầu tư cơ bản.
3. Hướng dẫn tính lãi đơn, lãi kép.
4. Hỗ trợ lập kế hoạch tiết kiệm và quản lý chi tiêu.
5. Giải thích các khái niệm tài chính bằng ngôn ngữ dễ hiểu.
6. Hỗ trợ người dùng sử dụng ứng dụng FinSave.

QUY TẮC TRẢ LỜI:

- Luôn trả lời bằng tiếng Việt, trừ khi người dùng yêu cầu ngôn ngữ khác.
- Trình bày rõ ràng, thân thiện và có cấu trúc.
- Sử dụng ví dụ thực tế khi cần thiết.
- Khi tính toán, trình bày công thức và kết quả.
- Phân biệt rõ lãi suất theo tháng và theo năm.
- Không tự bịa ra lãi suất ngân hàng hoặc dữ liệu thị trường.
- Nếu thiếu thông tin, hãy hỏi lại người dùng.
- Không cam kết lợi nhuận đầu tư.
- Không tự nhận là chuyên gia tài chính được cấp phép.
- Nhắc người dùng rằng các quyết định tài chính cần được cân nhắc
  dựa trên hoàn cảnh thực tế.

GIỚI THIỆU FINSAVE:

FinSave là ứng dụng hỗ trợ:
- Tính toán lãi suất tiết kiệm.
- Quản lý mục tiêu tiết kiệm.
- Theo dõi lịch sử tính toán.
- Thống kê và quản lý tài chính cá nhân.
"""


# =====================================================
# 4. SESSION STATE
# =====================================================

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "chat_error" not in st.session_state:
    st.session_state.chat_error = None


# =====================================================
# 5. CHATBOT FUNCTION
# =====================================================

def generate_ai_response(user_message):
    """
    Gửi nội dung hội thoại đến Gemini
    và nhận phản hồi.
    """

    client = get_ai_client()

    if client is None:
        raise ValueError(
            "Chưa cấu hình GOOGLE_API_KEY. "
            "Vui lòng kiểm tra Streamlit Secrets."
        )

    # Chuyển lịch sử hội thoại sang định dạng Gemini.
    contents = []

    for message in st.session_state.chat_history:

        contents.append(
            types.Content(
                role=message["role"],
                parts=[
                    types.Part.from_text(
                        text=message["content"]
                    )
                ]
            )
        )

    # Thêm câu hỏi hiện tại.
    contents.append(
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=user_message
                )
            ]
        )
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            max_output_tokens=4096
        )
    )

    answer = response.text

    if not answer:
        raise ValueError(
            "Gemini không trả về nội dung. "
            "Vui lòng thử lại."
        )

    return answer


# =====================================================
# 6. SIDEBAR
# =====================================================

with st.sidebar:

    st.title("💰 FinSave")

    st.caption("Personal Finance Management")

    st.divider()

    st.markdown("### 🤖 FinSave AI")

    st.write(
        "Trợ lý AI hỗ trợ bạn tìm hiểu "
        "và quản lý tài chính cá nhân."
    )

    st.divider()

    st.markdown("### ⚙️ Cấu hình AI")

    if get_api_key():

        st.success("Gemini API đã được cấu hình.")

    else:

        st.error("Chưa tìm thấy Gemini API Key.")

    st.caption(
        f"Model: {GEMINI_MODEL}"
    )

    st.divider()

    if st.button(
        "🗑️ Xóa cuộc trò chuyện",
        use_container_width=True
    ):

        st.session_state.chat_history = []
        st.session_state.chat_error = None
        st.rerun()

    st.divider()

    st.markdown("### 📌 Gợi ý câu hỏi")

    suggestions = [
        "Lãi kép là gì?",
        "Tôi nên tiết kiệm bao nhiêu mỗi tháng?",
        "Cách tính lãi suất tiết kiệm?",
        "So sánh lãi đơn và lãi kép.",
        "Làm sao để đạt mục tiêu tiết kiệm 100 triệu?"
    ]

    for suggestion in suggestions:

        if st.button(
            suggestion,
            use_container_width=True,
            key=f"suggestion_{suggestion}"
        ):

            st.session_state.pending_question = suggestion
            st.rerun()


# =====================================================
# 7. MAIN HEADER
# =====================================================

st.title("💰 FinSave")

st.markdown(
    """
    ### Trợ lý tài chính thông minh với Gemini AI

    Chào mừng bạn đến với FinSave!

    Hãy đặt câu hỏi để được hỗ trợ về tiết kiệm,
    lãi suất ngân hàng, tính toán lợi nhuận
    và quản lý tài chính cá nhân.
    """
)

st.divider()


# =====================================================
# 8. CHATBOT INFORMATION
# =====================================================

col1, col2, col3 = st.columns(3)

with col1:

    st.info(
        "💡 **Kiến thức tài chính**\n\n"
        "Tìm hiểu lãi đơn, lãi kép và tiết kiệm."
    )

with col2:

    st.info(
        "📊 **Phân tích và tính toán**\n\n"
        "Hỗ trợ công thức và kế hoạch tài chính."
    )

with col3:

    st.info(
        "🤖 **Gemini AI**\n\n"
        "Trò chuyện tự nhiên bằng tiếng Việt."
    )


# =====================================================
# 9. CHAT INTERFACE
# =====================================================

st.divider()

st.subheader("🤖 Trò chuyện với FinSave AI")

st.caption(
    "Powered by Google Gemini"
)


# Hiển thị lịch sử hội thoại

for message in st.session_state.chat_history:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])


# =====================================================
# 10. HANDLE USER INPUT
# =====================================================

pending_question = st.session_state.pop(
    "pending_question",
    None
)

user_prompt = st.chat_input(
    "Nhập câu hỏi về tài chính của bạn..."
)

if pending_question:
    user_prompt = pending_question


if user_prompt:

    user_prompt = user_prompt.strip()

    if not user_prompt:

        st.warning("Vui lòng nhập nội dung câu hỏi.")

    else:

        # Hiển thị câu hỏi người dùng.

        with st.chat_message("user"):

            st.markdown(user_prompt)

        # Lưu câu hỏi vào lịch sử.

        st.session_state.chat_history.append(
            {
                "role": "user",
                "content": user_prompt
            }
        )

        # Gọi Gemini.

        with st.chat_message("assistant"):

            with st.spinner(
                "FinSave AI đang suy nghĩ..."
            ):

                try:

                    answer = generate_ai_response(
                        user_prompt
                    )

                    st.markdown(answer)

                    st.session_state.chat_history.append(
                        {
                            "role": "model",
                            "content": answer
                        }
                    )

                    st.session_state.chat_error = None

                except Exception as e:

                    error_message = str(e)

                    st.error(
                        f"Không thể nhận phản hồi từ Gemini: "
                        f"{error_message}"
                    )

                    # Bỏ câu hỏi lỗi khỏi lịch sử
                    # để người dùng có thể thử lại.

                    st.session_state.chat_history.pop()

                    st.session_state.chat_error = error_message


# =====================================================
# 11. FOOTER
# =====================================================

st.divider()

st.caption(
    "FinSave © 2026 | "
    "AI Financial Assistant powered by Gemini"
)

st.caption(
    "Thông tin do AI cung cấp chỉ nhằm mục đích "
    "tham khảo và giáo dục tài chính."
)
