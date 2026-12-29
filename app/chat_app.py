"""The patient screen."""

import html

import streamlit as st

from assistant import config, messages

st.set_page_config(page_title="Health Farm Diagnostics", page_icon="🩺")

# Fixed text of our own only: nothing from a user, a model or a document goes into HTML.
STYLE = """<style>
header[data-testid="stHeader"] {display: none}
.block-container {max-width: 752px; padding: 0 16px}
/* White header bar across the whole page, with a line under it. */
.top {padding: 10px 0; margin: -16px 0 20px;  /* -16px: the gap above from the style block */
      border-image: linear-gradient(#FFFFFF calc(100% - 1px), #DDE3E8 0) fill 0 // 0 50vw}
.top h1 {font-size: 18px; font-weight: 600; padding: 0; margin: 0}
.top h1 a {display: none}  /* Streamlit's link icon: an extra Tab stop */
.top p {font-size: 14px; color: #52606D; margin: 0}
.it {background: #FFFFFF; border: 1px solid #DDE3E8; border-radius: 18px;
     border-bottom-left-radius: 4px; padding: 14px 16px; font-size: 17px;
     width: fit-content; max-width: 92%}
[data-testid="stBottom"] > div {background: #FFFFFF; border-top: 1px solid #DDE3E8}
[data-testid="stBottomBlockContainer"] {max-width: 752px; padding: 12px 16px}
[data-testid="stChatInput"] > div {border-radius: 26px; border: 1px solid #87939E;
                                   background: #FFFFFF}
[data-testid="stChatInputSubmitButton"],
[data-testid="stChatInputSubmitButton"]:disabled {background: #0B7285; color: #FFFFFF;
                                                  border-radius: 50%; opacity: 1}
</style>"""


def bubble(text: str) -> str:
    return f'<div class="it">{html.escape(text)}</div>'


st.markdown(STYLE, unsafe_allow_html=True)
st.markdown(
    f'<div class="top"><h1>Health Farm Diagnostics</h1>'
    f"<p>{html.escape(messages.M_NOTICE)}</p></div>",
    unsafe_allow_html=True,
)
st.markdown(bubble(messages.M_GREETING), unsafe_allow_html=True)
# Answering arrives in step 4: until then a sent message does nothing.
st.chat_input("Type your question here", max_chars=config.MAX_CHARS)
