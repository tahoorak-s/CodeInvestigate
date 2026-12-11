
import sys
from pathlib import Path

import streamlit as st
import pprint

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analyzer.scanner import RepositoryScanner
from analyzer.graph_builder import RepositoryGraph
from retrieval.search import CodeRetriever
from agent.investigator import CodeInvestigator
from agent.explainer import EvidenceExplainer
from repository.loader import RepositoryLoader


st.set_page_config(
    page_title="CodeInvestigate",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 CodeInvestigate")
st.caption(
    "Agentic Framework for Evidence-Grounded Repository Understanding"
)
st.divider()

# Initialize session state
if "indexed" not in st.session_state:
    st.session_state.indexed = False

if "repository_loader" not in st.session_state:
    st.session_state.repository_loader = None


# Repository configuration
st.sidebar.header("Repository Configuration")

repository_type = st.sidebar.radio(
    "Choose repository source",
    ["Local Repository", "GitHub Repository"]
)

repository_input = ""

if repository_type == "Local Repository":

    repository_input = st.sidebar.text_input(
        "Repository path",
        value=str(ROOT / "sample_project")
    )

else:

    repository_input = st.sidebar.text_input(
        "GitHub repository URL",
        placeholder="https://github.com/owner/repository"
    )


if st.sidebar.button("Analyze Repository"):

    repository_path = None
    new_loader = None

    try:

        with st.spinner("Loading repository..."):

            if repository_type == "GitHub Repository":

                if not repository_input.strip():
                    st.error("Please enter a GitHub repository URL.")
                    st.stop()

                new_loader = RepositoryLoader()

                repository_path = (
                    new_loader.load_github_repository(
                        repository_input.strip()
                    )
                )

            else:

                if not repository_input.strip():
                    st.error("Please enter a repository path.")
                    st.stop()

                repository_path = Path(
                    repository_input
                ).expanduser().resolve()

                if not repository_path.is_dir():
                    st.error("Repository path does not exist.")
                    st.stop()

        with st.spinner("Analyzing repository..."):

            scanner = RepositoryScanner()

            analysis = scanner.scan(
                str(repository_path)
            )

            # These displays appear in the terminal running Streamlit.
            scanner.display_ast()

            graph = RepositoryGraph(analysis)
            graph.display_terminal()

            retriever = CodeRetriever()

            retriever.index_repository(
                analysis,
                str(repository_path)
            )

            if not retriever.chunks:
                st.error("No Python functions found.")

                if new_loader:
                    new_loader.cleanup()

            else:

                old_loader = st.session_state.repository_loader

                st.session_state.analysis = analysis
                st.session_state.graph = graph
                st.session_state.retriever = retriever
                st.session_state.repository_path = repository_path
                st.session_state.repository_loader = new_loader
                st.session_state.repository_source = repository_type
                st.session_state.indexed = True

                if old_loader:
                    old_loader.cleanup()

                st.session_state.pop("report", None)
                st.session_state.pop("explanation", None)

                st.success(
                    "Repository analyzed and indexed successfully!"
                )

    except Exception as error:

        if new_loader:
            new_loader.cleanup()

        st.error(f"Repository analysis failed: {error}")


# Display repository analysis
if st.session_state.indexed:

    analysis = st.session_state.analysis
    graph = st.session_state.graph
    retriever = st.session_state.retriever
    repository_path = st.session_state.repository_path

    st.subheader("Repository Overview")

    st.caption(
        f"Source: {st.session_state.repository_source}"
    )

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

                # PRINT RAW INVESTIGATION OUTPUT BEFORE LLM
                print("\n")
                print("=" * 80)
                print("CODEINVESTIGATE - RAW INVESTIGATION OUTPUT")
                print("=" * 80)

                print("\n[1] USER QUESTION")
                print(report.get("question"))

                print("\n[2] SELECTED INVESTIGATION STRATEGY")
                print(report.get("strategy"))

                print("\n[3] GRAPH STATISTICS")
                pprint.pprint(report.get("graph_stats"), width=120)

                print("\n[4] MODULE DEPENDENCIES")
                pprint.pprint(report.get("module_dependencies"), width=120)

                print("\n[5] INVESTIGATION RESULTS")
                pprint.pprint(report.get("investigation"), width=120)

                print("\n[6] FUNCTION RELATIONSHIPS")
                pprint.pprint(report.get("relationships"), width=120)

                print("\n[7] RETRIEVED AND VALIDATED SOURCE EVIDENCE")
                pprint.pprint(report.get("evidence"), width=120)

                print("\n[8] EVIDENCE VALIDATION REPORT")
                pprint.pprint(report.get("validation"), width=120)

                print("\n" + "=" * 80)
                print("RAW INVESTIGATION OUTPUT COMPLETED")
                print("NOW PASSING REPORT TO LLM...")
                print("=" * 80 + "\n")

                # LLM NATURAL LANGUAGE GENERATION STARTS HERE
                explainer = EvidenceExplainer()

                explanation = explainer.generate(report)


                st.session_state.report = report
                st.session_state.explanation = explanation
                st.session_state.performance_metrics = (
                    explainer.last_metrics
                )

    if "report" in st.session_state:

        report = st.session_state.report
        explanation = st.session_state.explanation

        st.divider()
        st.subheader("Investigation Results")

        if report["evidence"]:

            st.success("Investigation completed")

            st.markdown("### AI Investigation Explanation")
            st.markdown(explanation)

            validation = report.get("validation", {})

            st.markdown("### Evidence Validation")

            if validation.get("passed"):
                st.success("All retrieved evidence passed validation.")
            else:
                st.warning("Some evidence could not be validated.")

            st.json(validation)

            if st.session_state.get("performance_metrics"):
                st.markdown("### Performance Metrics")
                st.json(st.session_state.performance_metrics)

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
        "Select a local repository or enter a GitHub URL "
        "and click Analyze Repository to get started."
    )

