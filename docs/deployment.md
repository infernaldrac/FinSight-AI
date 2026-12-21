# Deploy on Streamlit Community Cloud

The application entry point is `app.py` and dependencies are in `requirements.txt`.

1. Place the project in the GitHub repository and select its `main` branch in [Streamlit Community Cloud](https://share.streamlit.io/).
2. Choose `app.py` as the entry point and Python 3.13 in the deployment settings.
3. In Advanced settings, add `FINSIGHT_BOOTSTRAP = "1"` to import the public Microsoft documents at startup. Set `SEC_USER_AGENT` to the application name and your contact email if SEC fetching is needed. An optional `GEMINI_API_KEY` enables generated summaries.
4. Deploy, wait for the initial dependency and document downloads, then open Document library and build the semantic index. Check Overview and Research chat.

Community Cloud storage can be reset on restart or redeployment. Use a persistent host and storage if durable user imports are required. Model downloads and embedding can exceed available memory on small hosts. The keyword and word-count modes remain available without building a model index.

See the [Streamlit deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [settings guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).
