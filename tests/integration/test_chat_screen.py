import pytest
from streamlit.testing.v1 import AppTest

from assistant import config

pytestmark = pytest.mark.step_1


def test_ac1_1_1_shows_notice_greeting_and_box():
    app = AppTest.from_file(str(config.ROOT / "app/chat_app.py"), default_timeout=30).run()
    assert not app.exception
    shown = " ".join(m.value for m in app.markdown)
    assert "Demo with made-up data. Please don&#x27;t enter personal details." in shown
    assert "Hello. Ask me how to prepare for a test, or about our clinic&#x27;s rules." in shown
    assert app.chat_input[0].placeholder == "Type your question here"
