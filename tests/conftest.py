import pytest


@pytest.fixture(autouse=True)
def offline(monkeypatch, tmp_path):
    """Normal tests: no key, no Google, a temporary data folder, a fixed date."""
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("APP_FAKE_AI", "1")
    monkeypatch.setenv("APP_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("APP_TODAY", "2027-01-15")
    monkeypatch.setenv("DEEPEVAL_DISABLE_DOTENV", "1")
    monkeypatch.setenv("DEEPEVAL_TELEMETRY_OPT_OUT", "1")


@pytest.fixture
def prepared_index(offline):
    """The real documents, indexed with the stand-in into the temporary data folder."""
    from assistant import config, prepare

    prepare.prepare(config.DOCUMENTS)
