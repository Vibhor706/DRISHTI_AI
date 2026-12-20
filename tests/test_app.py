from streamlit.testing.v1 import AppTest


def test_ui():
    app = AppTest.from_file("../legacy_ui/app.py", default_timeout=35).run()
    assert not app.exception
    assert len(app.tabs) == 3
    app.radio[0].set_value("REAL-VIDEO").run()
    assert not app.exception
