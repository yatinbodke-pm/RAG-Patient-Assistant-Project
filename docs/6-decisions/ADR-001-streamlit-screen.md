# ADR-001: Streamlit for the screens
Status: Accepted by Yatin, 24 Dec 2026

**Context:** the app needs a chat screen and a private exam screen. Yatin must be able to explain the code. The value is in the AI and the exam, not the look.

**Options**
- **Streamlit:** ready-made chat parts, all Python, separate memory per browser tab. Looks fairly standard; a refresh clears the chat.
- **FastAPI with a custom page:** full control and better on phones. Clearly more code and steps.

**Decision:** Streamlit 1.69.0 for both screens, as two separate apps.

**Why:** least code to explain, and tab memory gives us R10 without a login.

**Consequences:** easier to build and test. Harder to style freely. All AI logic stays in `src/assistant`, which never imports Streamlit, so a new screen could reuse it.

**Reversibility:** hard for the screens (rewrite them), easy for the rest.
