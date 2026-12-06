from collections import deque
from agent.evidence_validator import EvidenceValidator


class CodeInvestigator:

    def __init__(self, retriever, graph, analysis, repository_path):
        self.retriever = retriever
        self.graph = graph
        self.analysis = analysis
        self.repository_path = repository_path

    def _plan(self, question):
        text = question.lower()

        if any(x in text for x in (
            "architecture", "overall structure", "overview", "components"
        )):
            return "architecture"

        if any(x in text for x in (
            "module depend", "dependencies", "imports", "depend on"
        )):
            return "dependency_analysis"

        if any(x in text for x in (
            "affected", "impact", "break if", "modify",
            "change this", "change-impact"
        )):
            return "change_impact"

        if any(x in text for x in (
            "who calls", "callers", "called by",
            "incoming calls", "which functions call"
        )):
            return "caller_analysis"

        if any(x in text for x in (
            "security", "vulnerability", "injection",
            "unsafe", "secret"
        )):
            return "security_review"

        if any(x in text for x in (
            "execution flow", "flow starting",
            "entry point", "starts from"
        )):
            return "execution_flow"

        return "function_explanation"

    def _qualified_name(self, chunk):
        for function in self.analysis.get("functions", []):
            if (
                function.get("file") == chunk.get("file")
                and function.get("line") == chunk.get("start_line")
            ):
                return function.get(
                    "qualified_name", chunk["name"]
                )

        return chunk["name"]

    def _chunk_for_label(self, label):
        for function in self.analysis.get("functions", []):
            if function.get("qualified_name") == label:
                for chunk in self.retriever.chunks:
                    if (
                        chunk.get("file") == function.get("file")
                        and chunk.get("start_line") == function.get("line")
                    ):
                        return chunk

        short_name = label.rsplit(".", 1)[-1]

        matches = [
            chunk for chunk in self.retriever.chunks
            if chunk.get("name") == short_name
        ]

        return matches[0] if len(matches) == 1 else None

    def investigate(self, question, top_k=5, max_depth=2):

        print("\n===== INVESTIGATION STARTED =====")
        print("Question:", question)

        strategy = self._plan(question)
        retrieved = self.retriever.search(question, top_k=top_k)

        if not retrieved:
            return {
                "question": question,
                "strategy": strategy,
                "evidence": [],
                "investigation": [],
                "relationships": [],
                "message": "No relevant code found."
            }

        evidence = {}
        investigation = []
        relationships = []
        module_dependencies = []

        def add_evidence(chunk):
            evidence[(chunk["file"], chunk["start_line"])] = chunk

        graph_stats = self.graph.get_stats()

        if strategy == "architecture":

            for chunk in retrieved[:top_k]:
                add_evidence(chunk)
                investigation.append({
                    "function": chunk["name"],
                    "file": chunk["file"],
                    "depth": 0
                })

        elif strategy == "dependency_analysis":

            seen_files = set()

            for chunk in retrieved[:2]:
                add_evidence(chunk)

                if chunk["file"] in seen_files:
                    continue

                seen_files.add(chunk["file"])

                dependencies = self.graph.get_module_dependencies(
                    chunk["file"]
                )

                module_dependencies.extend(dependencies)

                for dependency in dependencies:
                    for related in self.retriever.chunks:
                        if related.get("file") == dependency:
                            add_evidence(related)
                            break

            investigation.append({
                "type": "module_dependencies",
                "files": module_dependencies,
                "depth": 0
            })

        elif strategy == "security_review":

            for chunk in retrieved[:top_k]:
                add_evidence(chunk)
                investigation.append({
                    "function": chunk["name"],
                    "file": chunk["file"],
                    "depth": 0
                })

            investigation.append({
                "note": (
                    "Relevant code retrieved. A dedicated static "
                    "security scanner is not implemented."
                )
            })

        else:

            direction = (
                "callers"
                if strategy in ("caller_analysis", "change_impact")
                else "callees"
            )

            queue = deque((chunk, 0) for chunk in retrieved[:1])
            visited = set()

            while queue:
                chunk, depth = queue.popleft()

                key = (chunk["file"], chunk["start_line"])

                if key in visited:
                    continue

                visited.add(key)
                add_evidence(chunk)

                qualified = self._qualified_name(chunk)

                investigation.append({
                    "function": chunk["name"],
                    "qualified_name": qualified,
                    "file": chunk["file"],
                    "depth": depth,
                    "direction": direction
                })

                if depth >= max_depth:
                    continue

                related_labels = (
                    self.graph.get_callers(qualified)
                    if direction == "callers"
                    else self.graph.get_callees(qualified)
                )

                for label in related_labels:

                    related_chunk = self._chunk_for_label(label)

                    if related_chunk is None:
                        continue

                    related_qualified = self._qualified_name(
                        related_chunk
                    )

                    if direction == "callers":
                        relationships.append({
                            "caller": related_qualified,
                            "callee": qualified
                        })
                    else:
                        relationships.append({
                            "caller": qualified,
                            "callee": related_qualified
                        })

                    queue.append((related_chunk, depth + 1))

        report = {
            "question": question,
            "root_function": retrieved[0].get("name"),
            "strategy": strategy,
            "graph_stats": graph_stats,
            "module_dependencies": module_dependencies,
            "evidence": list(evidence.values()),
            "investigation": investigation,
            "relationships": relationships,
            "message": "Investigation completed."
        }

        validator = EvidenceValidator(
            self.analysis,
            self.graph,
            self.repository_path
        )

        return validator.validate(report)
