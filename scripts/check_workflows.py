"""Exercise dashboard views using the current local catalogue."""
from streamlit.testing.v1 import AppTest
from pathlib import Path


def inspect(app, label):
    print(label, "exceptions", len(app.exception), "errors", len(app.error), "warnings", len(app.warning), flush=True)
    for error in app.exception:
        print(error.message, flush=True)


def main():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=120).run()
    app.sidebar.selectbox[0].set_value("MSFT").run()
    inspect(app, "Overview")
    for page in ("Document library", "Research chat", "Risk intelligence", "Sentiment", "Period comparison", "Research brief"):
        app.sidebar.radio[0].set_value(page).run()
        inspect(app, page)
        if page == "Research chat":
            app.text_input[0].set_value("What drove revenue growth?").run()
            app.button[0].click().run()
            inspect(app, "Research result")
        if page == "Sentiment":
            app.button[0].click().run()
            inspect(app, "Sentiment result")


if __name__ == "__main__":
    main()
