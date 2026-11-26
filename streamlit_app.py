
import os
import streamlit as st

from backend.app.core.config import Settings
from backend.app.application.container import get_analysis_service
from backend.app.models.requests import AnalyzeRequest
from backend.app.models.enums import Language

st.set_page_config(
    page_title="AI Programming Error Helper",
    page_icon="🐛",
    layout="wide"
)


@st.cache_resource
def load_service():
    for key in ("LLM_PROVIDER", "LLM_MODEL", "LLM_API_KEY"):
        if key in st.secrets:
            os.environ[key] = str(st.secrets[key])

    settings = Settings()
    return get_analysis_service(settings)


st.title("🐛 AI-Based Programming Error Helper")
st.caption(
    "Dashboard-Based Intelligent Programming Error Analysis and Assistance System"
)

st.info(
    "Educational static analysis tool. "
    "Python analysis is currently supported. "
    "Submitted code is analyzed, not executed."
)

with st.sidebar:
    st.title("Navigation")
    page = st.radio(
        "Choose a page",
        ["Analyze Code", "About Project"]
    )

if page == "Analyze Code":

    st.header("Analyze Your Python Code")

    with st.form("analysis_form"):

        source_code = st.text_area(
            "Enter your Python code",
            height=250,
            placeholder="def calculate():\n    print('Hello World')"
        )

        error_input = st.text_area(
            "Error message (optional)",
            placeholder="Paste your error message here..."
        )

        expected_behavior = st.text_input(
            "Expected behavior (optional)",
            placeholder="What should your program do?"
        )

        submitted = st.form_submit_button(
            "Analyze Code",
            type="primary"
        )

    if submitted:

        if not source_code.strip():
            st.warning("Please enter some Python code.")

        else:
            try:
                with st.spinner("Analyzing your code..."):

                    service = load_service()

                    request = AnalyzeRequest(
                        language=Language.PYTHON,
                        source_code=source_code,
                        error_input=error_input,
                        expected_behavior=expected_behavior or None
                    )

                    result = service.analyze(request)

                st.success("Analysis completed!")

                st.subheader("Analysis Result")

                st.write("**Summary:**", result.summary)
                st.write("**Error Type:**", result.error_type.value)
                st.write("**Severity:**", result.severity.value)

                if result.location:
                    st.write("**Location:**", result.location)

                if result.explanation:
                    st.subheader("Explanation")
                    st.write(result.explanation)

                if result.probable_cause:
                    st.subheader("Probable Cause")
                    st.write(result.probable_cause)

                if result.corrected_code:
                    st.subheader("Corrected Code")
                    st.code(result.corrected_code, language="python")

                if result.static_findings:
                    st.subheader("Detected Issues")
                    for finding in result.static_findings:
                        st.write(finding)

                if result.debugging_steps:
                    st.subheader("Debugging Steps")
                    for step in result.debugging_steps:
                        st.write("•", step)

                if result.prevention_tip:
                    st.subheader("Prevention Tip")
                    st.write(result.prevention_tip)

                if result.practice_exercise:
                    st.subheader("Practice Exercise")
                    st.write(result.practice_exercise)

                if result.quiz_question:
                    st.subheader("Quick Quiz")
                    st.write(result.quiz_question)

                with st.expander("Technical Analysis Details"):
                    st.json(result.model_dump(mode="json"))

            except Exception as error:
                st.error("Analysis failed.")
                st.exception(error)


elif page == "About Project":

    st.header("About This Project")

    st.write("""
    AI-Based Programming Error Helper is an educational project
    designed to help students understand programming errors.

    Main features:

    - Python code analysis
    - Error identification
    - Explanation of probable causes
    - Correction suggestions when available
    - Debugging guidance
    - Practice exercises
    - Quiz questions

    Technology Stack:

    - Python
    - Streamlit
    - FastAPI
    - Pydantic
    - Static Analysis
    - SQLite

    Note: The current AI explanation provider uses mock responses.
    This is not a live external AI model.
    """)
