
import sys
from pathlib import Path

import streamlit as st

# Add project root to Python path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analyzer.scanner import RepositoryScanner
from analyzer.graph_builder import RepositoryGraph
from retrieval.search import CodeRetriever
from agent.investigator import CodeInvestigator
from agent.explainer import EvidenceExplainer


st.set_page_config(
    page_title="CodeInvestigate",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 CodeInvestigate")
st.caption("Agentic Framework for Evidence-Grounded Repository Understanding")

st.divider()

# Repository selection
st.sidebar.header("Repository Configuration")

repository_input = st.sidebar.text_input(
    "Repository path",
    value=str(ROOT / "sample_project")
)

if st.sidebar.button("Analyze Repository"):

    repository_path = Path(repository_input).resolve()

    if not repository_path.exists():
        st.error("Repository path does not exist.")

    else:
        with st.spinner("Analyzing repository..."):

            scanner = RepositoryScanner()
            analysis = scanner.scan(str(repository_path))

            graph = RepositoryGraph(analysis)

            retriever = CodeRetriever()
            retriever.index_repository(
                analysis,
                str(repository_path)
            )

            if not retriever.chunks:
                st.error("No Python functions found.")
            else:
                st.session_state.analysis = analysis
                st.session_state.graph = graph
                st.session_state.retriever = retriever
                st.session_state.repository_path = repository_path
                st.session_state.indexed = True

        if st.session_state.get("indexed", False):
            st.success("Repository analyzed and indexed successfully!")

if st.session_state.get("indexed", False):

    analysis = st.session_state.analysis
    graph = st.session_state.graph
    retriever = st.session_state.retriever
    repository_path = st.session_state.repository_path

    st.subheader("Repository Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Python Files", len(analysis["files"]))
    col2.metric("Functions", len(analysis["functions"]))
    col3.metric("Classes", len(analysis["classes"]))
    col4.metric("Indexed Chunks", len(retriever.chunks))

    st.divider()

    st.subheader("Ask Your Repository")

    question = st.text_area(
        "Enter your question",
        placeholder="How does authentication work?",
        height=100
    )

    if st.button("Investigate", type="primary"):

        if not question.strip():
            st.warning("Please enter a question.")

        else:

            with st.spinner("Investigating repository..."):

                investigator = CodeInvestigator(
                    retriever,
                    graph,
                    analysis,
                    repository_path
                )

                report = investigator.investigate(
                    question,
                    top_k=5,
                    max_depth=2
                )

                explainer = EvidenceExplainer()

                explanation = explainer.generate(report)

                st.session_state.report = report
                st.session_state.explanation = explanation

    if "report" in st.session_state:

        report = st.session_state.report
        explanation = st.session_state.explanation

        st.divider()
        st.subheader("Investigation Results")

        if report["evidence"]:

            st.success("Investigation completed")

            st.markdown("### AI Investigation Explanation")
            st.markdown(explanation)

            st.markdown("### Investigated Functions")

            for item in report["investigation"]:
                st.write(
                    f"- {item['function']} "
                    f"(Depth: {item['depth']})"
                )

            st.markdown("### Source Code Evidence")

            for item in report["evidence"]:

                title = (
                    f"{item['name']} — {item['file']} "
                    f"(Lines {item['start_line']}-"
                    f"{item['end_line']})"
                )

                with st.expander(title):
                    st.code(item["code"], language="python")

        else:
            st.warning(report["message"])

else:
    st.info(
        "Enter a repository path in the sidebar and "
        "click Analyze Repository to get started."
    )
