# SITES: Student Internship Tracking and Evaluation System

Case Study 155, Software Engineering & Project Management (B.Tech CSE, Semester III).

| Path | What it is |
|---|---|
| `SITES Project Report.pdf` | The six deliverables: SRS, UML, project plan, capacity, tests, risk & closure |
| `SITES Study Guide.pdf` | Plain-language guide to the project and the subject, with viva questions |
| `app/` | Streamlit frontend |
| `prototype/` | Rule engine (`ims_core.py`) and its 30 automated tests (`test_ims.py`) |
| `diagrams/` | All diagrams as PNG |
| `build/` | Scripts that regenerate the diagrams and the report; `guide.html` is the study guide's source |

## Run the app

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

You can also run `streamlit run streamlit_app.py` from inside `app/`; the theme file is in both places. The app opens at http://localhost:8501. If you change the theme, edit both `.streamlit/config.toml` and `app/.streamlit/config.toml`.

## Run the tests

```bash
cd prototype && python -m unittest test_ims -v
```

## Deploy to Streamlit Community Cloud

Push this folder to a GitHub repository, then create an app at share.streamlit.io with the main file path `app/streamlit_app.py`.

## About the data

The app runs on a seeded sample of 480 fictional students, 30 fictional companies and 32 mentors, generated relative to today's date. Changes last for one browser session; **Reset sample data** in the sidebar restores the sample.
