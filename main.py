
from pathlib import Path
from agent.explainer import EvidenceExplainer
from analyzer.scanner import RepositoryScanner
from analyzer.graph_builder import RepositoryGraph
from retrieval.search import CodeRetriever
from agent.investigator import CodeInvestigator


def main():

    repository_path = Path("sample_project").resolve()

    print("\n=====================================")
    print("       CODEINVESTIGATE")
    print("=====================================")

    if not repository_path.exists():
        print("ERROR: Repository not found.")
        return

    # 1. Scan repository
    print("\n[1] SCANNING REPOSITORY...")

    scanner = RepositoryScanner()
    analysis = scanner.scan(str(repository_path))

    # Display the parsed AST structures in the terminal.
    scanner.display_ast()

    print("Files:", len(analysis["files"]))
    print("Functions:", len(analysis["functions"]))

    # 2. Build dependency graph
    print("\n[2] BUILDING DEPENDENCY GRAPH...")

    graph = RepositoryGraph(analysis)

    # Display NetworkX graph nodes and relationships in the terminal.
    graph.display_terminal()

    # 3. Build retrieval index
    print("\n[3] INDEXING CODE...")

    retriever = CodeRetriever()

    retriever.index_repository(
        analysis,
        str(repository_path)
    )

    if not retriever.chunks:
        print("ERROR: No code chunks indexed.")
        return

    # 4. Initialize investigation agent
    print("\n[4] INITIALIZING INVESTIGATION AGENT...")

    investigator = CodeInvestigator(
        retriever=retriever,
        graph=graph,
        analysis=analysis,
        repository_path=repository_path
    )

    # 5. Ask question
    question = "How does authentication work?"

    report = investigator.investigate(
        question,
        top_k=5,
        max_depth=2
    )
    # Generate natural-language explanation
    print("\n[5] GENERATING LLM EXPLANATION...")

    explainer = EvidenceExplainer(
        model="llama3.2:3b"
    )

    explanation = explainer.generate(report)

    print("\n=====================================")
    print("       AI INVESTIGATION EXPLANATION")
    print("=====================================")

    print(explanation)

    # 6. Display final report
    print("\n=====================================")
    print("       FINAL INVESTIGATION REPORT")
    print("=====================================")

    print("\nQuestion:", report["question"])
    print("Status:", report["message"])

    for item in report["evidence"]:

        print("\nFunction:", item["name"])
        print("File:", item["file"])

        print(
            "Lines:",
            item["start_line"],
            "-",
            item["end_line"]
        )

        print("Code:")
        print(item["code"])

    print("\n=====================================")
    print("       INVESTIGATION COMPLETED")
    print("=====================================")


if __name__ == "__main__":
    main()
