import json
import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
APP_DIR = ROOT_DIR / "app"
DATASET_DIR = Path(r"C:\Users\Gopinath\Downloads\agentic-resume-screening-main\ResumeDATA\data\data")

if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from parsepdf import parse_pdf
from resume_screener import (
    evaluate_candidate_fit,
    find_resume_files,
    parse_job_description_text,
    parse_resume_text,
    rank_candidates,
)


API_URL = "http://127.0.0.1:8000/screening/"


def init_state() -> None:
    if "page" not in st.session_state:
        st.session_state.page = "Screening"
    if "history" not in st.session_state:
        st.session_state.history = []


def add_to_history(results: list[dict], source: str) -> None:
    for result in results:
        candidate = result.get("candidate", {})
        evaluation = result.get("evaluation", {})
        st.session_state.history.append(
            {
                "Source": source,
                "File": result.get("file_name"),
                "Category": result.get("category"),
                "Name": candidate.get("name"),
                "Status": evaluation.get("candidate_status"),
                "Fit Score %": evaluation.get("fit_score"),
                "Skill Match %": evaluation.get("skill_match_percentage"),
                "Experience": evaluation.get("experience"),
                "Matched Skills": ", ".join(evaluation.get("matched_skills", [])),
                "Reason": evaluation.get("reason"),
            }
        )


def load_jd_details() -> tuple[str, str]:
    with open(ROOT_DIR / "resources" / "job_description.pdf", "rb") as file:
        jd_text = parse_pdf(file)
    return jd_text, parse_job_description_text(jd_text)


def evaluate_resume_file(file_obj, file_name: str, category: str = "Uploaded") -> dict:
    resume_text = parse_pdf(file_obj)
    candidate_details = parse_resume_text(resume_text)
    _, jd_details = load_jd_details()
    evaluation = json.loads(evaluate_candidate_fit(candidate_details, jd_details))
    candidate = json.loads(candidate_details)
    return {
        "file_name": file_name,
        "category": category,
        "candidate": candidate,
        "evaluation": evaluation,
    }


def process_resume_locally(uploaded_file) -> dict:
    uploaded_file.seek(0)
    return evaluate_resume_file(uploaded_file, uploaded_file.name)


def process_dataset(limit: int, category_filter: str) -> list[dict]:
    resume_files = find_resume_files(DATASET_DIR)
    if category_filter != "All":
        resume_files = [path for path in resume_files if path.parent.name == category_filter]
    resume_files = resume_files[:limit]

    results = []
    for path in resume_files:
        with open(path, "rb") as file:
            result = evaluate_resume_file(file, path.name, path.parent.name)
            results.append(result)
    return rank_candidates(results)


def render_result(result: dict) -> None:
    evaluation = result["evaluation"]
    candidate = result["candidate"]
    st.write("Candidate Status:", evaluation.get("candidate_status"))
    st.write("Name:", candidate.get("name"))
    st.write("Category:", result.get("category"))
    st.write("File:", result.get("file_name"))
    st.write("Overall Fit Score:", evaluation.get("fit_score"), "%")
    st.write("Experience:", evaluation.get("experience"))
    st.write("Skill Match:", evaluation.get("skill_match_percentage"), "%")
    st.write("Matched Skills:", ", ".join(evaluation.get("matched_skills", [])))
    st.write("Reason:", evaluation.get("reason"))


def render_results_table(results: list[dict]) -> None:
    table_rows = []
    for item in results:
        candidate = item["candidate"]
        evaluation = item["evaluation"]
        table_rows.append(
            {
                "File": item["file_name"],
                "Category": item["category"],
                "Name": candidate.get("name"),
                "Status": evaluation.get("candidate_status"),
                "Fit Score %": evaluation.get("fit_score"),
                "Skill Match %": evaluation.get("skill_match_percentage"),
                "Experience": evaluation.get("experience"),
                "Matched Skills": ", ".join(evaluation.get("matched_skills", [])),
            }
        )
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True)


def render_top_nav() -> None:
    left, spacer, screening_col, about_col, history_col = st.columns([4, 2, 1, 1, 1])
    with left:
        st.title("Resume Screening App")
    with screening_col:
        if st.button("Home", use_container_width=True):
            st.session_state.page = "Screening"
    with about_col:
        if st.button("About", use_container_width=True):
            st.session_state.page = "About"
    with history_col:
        if st.button("History", use_container_width=True):
            st.session_state.page = "History"


def render_about_page() -> None:
    st.subheader("About")
    st.write(
        "This application screens resumes against the job description stored in the project resources folder. "
        "It can process one uploaded resume or scan multiple resumes from the dataset folder and rank them."
    )
    st.write("Dataset folder:", str(DATASET_DIR))

    st.subheader("What This Project Does")
    st.write(
        "The project reads resume PDFs, extracts text, identifies candidate details such as skills and experience, "
        "compares those details with the job description, and then produces a match result with status, fit score, "
        "skill match percentage, and explanation."
    )

    st.subheader("How The Project Works")
    st.write("1. The app loads the job description PDF from the `resources` folder.")
    st.write("2. A resume PDF is selected either from manual upload or from the dataset folder.")
    st.write("3. The PDF text is extracted using the PDF parser.")
    st.write("4. The resume text is analyzed to find name, experience, education, skills, and certifications.")
    st.write("5. The job description text is analyzed to find required skills and expected experience range.")
    st.write("6. The candidate profile is compared with the job description.")
    st.write("7. The app calculates skill match percentage, experience score, overall fit score, and final status.")
    st.write("8. The processed result is shown on screen and stored in the History page for the current session.")

    st.subheader("Processing Modes")
    st.write("Single Resume mode:")
    st.write("Upload one PDF resume and click the process button to evaluate just that file.")
    st.write("Dataset Ranking mode:")
    st.write(
        "Choose a category such as ACCOUNTANT or SALES, or use All, then process a selected number of resumes "
        "from the dataset. The app ranks them and shows the best candidate first."
    )

    st.subheader("Backend And Local Mode")
    st.write(
        "The app first tries to send the resume to the FastAPI backend. If the backend is not running, "
        "the website automatically switches to local mode and performs the same screening inside the Streamlit app."
    )
    st.write(
        "This means the website still works even when the backend API is unavailable, although the processing "
        "is done directly in the UI process."
    )

    st.subheader("How Results Are Decided")
    st.write(
        "The result is based on required skill overlap and experience comparison. The app produces three possible "
        "statuses: Selected, Consider, and Rejected."
    )
    st.write("Selected means the resume matches well on both skills and experience.")
    st.write("Consider means the resume is partially matching and may still be useful to review.")
    st.write("Rejected means the profile is too far from the current job requirement.")

    st.subheader("History Page")
    st.write(
        "The History page stores processed resume results from the current running session. "
        "It helps you review previously screened candidates without running the same process again immediately."
    )
    st.write(
        "This history is session-based, so if Streamlit restarts, the saved history on the page is cleared."
    )

    st.subheader("Step By Step Usage")
    st.write("1. Open the Home page.")
    st.write("2. Choose either Single Resume or Dataset Ranking.")
    st.write("3. Upload a resume or choose a dataset category and count.")
    st.write("4. Click the process button.")
    st.write("5. Review the result details like status, fit score, and matched skills.")
    st.write("6. Open the History page to review processed candidates.")


def render_history_page() -> None:
    st.subheader("Processed Resume History")
    if not st.session_state.history:
        st.info("No processed resume data yet. Run single or dataset screening first.")
        return

    history_df = pd.DataFrame(st.session_state.history)
    st.dataframe(history_df, use_container_width=True)


def render_screening_page() -> None:
    mode = st.radio("Choose screening mode", ["Single Resume", "Dataset Ranking"], horizontal=True)

    if mode == "Single Resume":
        uploaded_file = st.file_uploader("Upload a resume (PDF)", type="pdf")

        if uploaded_file is not None:
            st.write("File uploaded successfully!", uploaded_file.name)

            if st.button("Process Resume"):
                response_data = None

                try:
                    uploaded_file.seek(0)
                    response = requests.post(
                        API_URL,
                        files={"resume": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")},
                        timeout=20,
                    )
                    response.raise_for_status()
                    response_data = {
                        "file_name": uploaded_file.name,
                        "category": "Uploaded",
                        "candidate": {},
                        "evaluation": response.json(),
                    }
                    st.success("Resume processed successfully through the API.")
                except requests.RequestException:
                    st.info("Backend API is not running, so the resume is being processed in local mode.")
                    response_data = process_resume_locally(uploaded_file)
                    st.success("Resume processed successfully in local mode.")
                except Exception as exc:
                    st.error(f"Error processing resume: {exc}")

                if response_data:
                    add_to_history([response_data], "Single Resume")
                    render_result(response_data)
    else:
        categories = ["All"] + sorted({path.parent.name for path in find_resume_files(DATASET_DIR)})
        selected_category = st.selectbox("Dataset category", categories)
        limit = st.slider("Number of resumes to process", min_value=5, max_value=100, value=25, step=5)

        st.caption(f"Dataset folder: {DATASET_DIR}")

        if st.button("Process Dataset"):
            with st.spinner("Screening dataset resumes..."):
                results = process_dataset(limit, selected_category)

            if not results:
                st.warning("No resumes found for the selected dataset filter.")
            else:
                best = results[0]
                add_to_history(results, "Dataset Ranking")
                st.success("Dataset screening completed.")

                st.subheader("Best Candidate")
                render_result(best)

                st.subheader("All Ranked Results")
                render_results_table(results)


init_state()
render_top_nav()

if st.session_state.page == "About":
    render_about_page()
elif st.session_state.page == "History":
    render_history_page()
else:
    render_screening_page()
