
class CodeInvestigator:

    def __init__(self, retriever, graph, analysis, repository_path):
        self.retriever = retriever
        self.graph = graph
        self.analysis = analysis
        self.repository_path = repository_path

    def investigate(self, question, top_k=5, max_depth=2):

        print("\n=====================================")
        print("       INVESTIGATION STARTED")
        print("=====================================")

        print("\nQuestion:", question)

        # STEP 1: Retrieve relevant functions
        retrieved = self.retriever.search(question, top_k=top_k)

        if not retrieved:
            return {
                "question": question,
                "evidence": [],
                "investigation": [],
                "message": "No relevant code found."
            }

        # Use the strongest retrieval result as the starting point.
        root_function = retrieved[0]["name"]

        print("\nStarting function:", root_function)
        print("Retrieval score:", round(retrieved[0]["score"], 4))

        # STEP 2: Initialize graph exploration
        queue = [(root_function, 0)]

        visited = set()
        evidence = {}
        investigation = []

        # STEP 3: Explore function dependencies using BFS
        while queue:

            function_name, depth = queue.pop(0)

            if function_name in visited:
                continue

            visited.add(function_name)

            print(
                f"\nInvestigating: {function_name} "
                f"(depth {depth})"
            )

            # Collect source-code evidence
            matching_chunks = [
                chunk for chunk in self.retriever.chunks
                if chunk["name"] == function_name
            ]

            for chunk in matching_chunks:

                key = (chunk["file"], chunk["start_line"])

                evidence[key] = chunk

            investigation.append({
                "function": function_name,
                "depth": depth
            })

            # Stop expanding after maximum depth
            if depth >= max_depth:
                continue

            # Explore outgoing function calls
            callees = self.graph.get_callees(function_name)

            print("Functions called:", callees)

            for callee in callees:

                if callee not in visited:
                    queue.append((callee, depth + 1))

        # STEP 4: Prepare evidence
        evidence_list = list(evidence.values())

        print("\n=====================================")
        print("       EVIDENCE COLLECTED")
        print("=====================================")

        for item in evidence_list:

            print("\nFunction:", item["name"])
            print("File:", item["file"])

            print(
                "Lines:",
                item["start_line"],
                "-",
                item["end_line"]
            )

            print(item["code"])

        return {
            "question": question,
            "root_function": root_function,
            "evidence": evidence_list,
            "investigation": investigation,
            "message": "Investigation completed."
        }
