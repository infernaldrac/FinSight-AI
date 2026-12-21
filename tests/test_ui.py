import os
import subprocess
import sys


def test_dashboard(tmp_path):
    script = """from streamlit.testing.v1 import AppTest
app = AppTest.from_file('app.py', default_timeout=30).run()
assert not app.exception, app.exception
for page in ['Document library', 'Research chat', 'Risk intelligence', 'Sentiment', 'Period comparison', 'Research brief']:
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception, (page, app.exception)
"""
    env = {**os.environ, "FINSIGHT_DATA_DIR": str(tmp_path)}
    subprocess.run([sys.executable, "-c", script], env=env, check=True, timeout=180)
