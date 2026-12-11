
import networkx as nx
from pathlib import PurePosixPath
from collections import defaultdict


class RepositoryGraph:

    def __init__(self, analysis):
        self.analysis = analysis
        self.graph = nx.DiGraph()

        self.function_index = defaultdict(list)
        self.module_index = {}

        self._build_graph()

    def _function_id(self, file, name):
        return f"function:{file}:{name}"

    def _module_id(self, file):
        return f"module:{file}"

    def _build_graph(self):

        # 1. Create module nodes
        for file in self.analysis["files"]:

            module_id = self._module_id(file)

            self.graph.add_node(
                module_id,
                label=file,
                type="module",
                file=file
            )

            module_name = str(
                PurePosixPath(file).with_suffix("")
            ).replace("/", ".")

            if module_name.endswith(".__init__"):
                module_name = module_name[:-9]

            self.module_index[module_name] = file

        # 2. Create function nodes
        for function in self.analysis["functions"]:

            file = function["file"]
            name = function["qualified_name"]

            function_id = self._function_id(file, name)

            self.graph.add_node(
                function_id,
                label=name,
                type="function",
                file=file,
                line=function["line"],
                end_line=function.get("end_line")
            )

            self.function_index[function["name"]].append(
                function_id
            )

            # Connect module to function
            self.graph.add_edge(
                self._module_id(file),
                function_id,
                relation="contains"
            )

        # 3. Resolve function calls
        for call in self.analysis["calls"]:

            caller = call["caller"]
            callee = call["callee"]
            file = call["file"]

            if caller == "<module>" or callee == "unknown":
                continue

            caller_id = self._function_id(file, caller)

            if caller_id not in self.graph:
                continue

            candidates = self.function_index[callee]

            # Prefer functions in the same file
            local_candidates = [
                candidate for candidate in candidates
                if self.graph.nodes[candidate]["file"] == file
            ]

            # Prefer methods in the same class
            if "." in caller:
                class_scope = caller.rsplit(".", 1)[0]

                class_candidates = [
                    candidate for candidate in local_candidates
                    if self.graph.nodes[candidate]["label"]
                    == f"{class_scope}.{callee}"
                ]

                if class_candidates:
                    local_candidates = class_candidates

            if len(local_candidates) == 1:
                target_id = local_candidates[0]

            elif len(local_candidates) > 1:
                # Ambiguous: do not invent a relationship
                continue

            elif len(candidates) == 1:
                target_id = candidates[0]

            else:
                # External or unresolved call
                continue

            if self.graph.has_edge(caller_id, target_id):
                lines = self.graph[caller_id][target_id].get(
                    "lines", []
                )
                lines.append(call["line"])
                self.graph[caller_id][target_id]["lines"] = lines

            else:
                self.graph.add_edge(
                    caller_id,
                    target_id,
                    relation="calls",
                    lines=[call["line"]]
                )

        # 4. Resolve module imports
        for item in self.analysis["imports"]:

            source_file = item["file"]
            imported_module = item["module"]

            source_id = self._module_id(source_file)

            target_file = self.module_index.get(imported_module)

            if target_file is None:
                continue

            target_id = self._module_id(target_file)

            self.graph.add_edge(
                source_id,
                target_id,
                relation="imports"
            )

    def display_terminal(self):
        """Print NetworkX nodes and directed relationships in the terminal."""
        print("\n========== NETWORKX REPOSITORY GRAPH ==========")

        if self.graph.number_of_nodes() == 0:
            print("The graph is empty.")
            return

        print("\nNODES:")
        for node, data in self.graph.nodes(data=True):
            print(
                f"  {data.get('type', 'node')}: "
                f"{data.get('label', node)}"
            )

        print("\nDIRECTED EDGES:")
        if self.graph.number_of_edges() == 0:
            print("  No relationships were resolved.")
        else:
            for source, target, data in self.graph.edges(data=True):
                source_label = self.graph.nodes[source].get("label", source)
                target_label = self.graph.nodes[target].get("label", target)
                relation = data.get("relation", "related")
                extra = ""
                if data.get("lines"):
                    extra = f" (source lines: {', '.join(map(str, data['lines']))})"
                print(f"  {source_label} --[{relation}]--> {target_label}{extra}")

        print("\nGraph statistics:", self.get_stats())
        print("========== END NETWORKX GRAPH ==========")

    # Find functions called by a function
    def get_callees(self, function_name):

        results = []

        for node, data in self.graph.nodes(data=True):

            if data["type"] == "function" and data["label"] == function_name:

                for _, target, edge in self.graph.out_edges(
                    node, data=True
                ):

                    if edge["relation"] == "calls":
                        results.append(
                            self.graph.nodes[target]["label"]
                        )

        return results

    # Find functions that call a particular function
    def get_callers(self, function_name):

        results = []

        for node, data in self.graph.nodes(data=True):

            if data["type"] == "function" and data["label"] == function_name:

                for source, _, edge in self.graph.in_edges(
                    node, data=True
                ):

                    if edge["relation"] == "calls":
                        results.append(
                            self.graph.nodes[source]["label"]
                        )

        return results

    # Find modules that import a particular module
    def get_module_dependencies(self, file):

        module_id = self._module_id(file)

        if module_id not in self.graph:
            return []

        return [
            self.graph.nodes[target]["file"]
            for _, target, edge in self.graph.out_edges(
                module_id, data=True
            )
            if edge["relation"] == "imports"
        ]

    def get_stats(self):

        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "functions": sum(
                1 for _, data in self.graph.nodes(data=True)
                if data["type"] == "function"
            ),
            "modules": sum(
                1 for _, data in self.graph.nodes(data=True)
                if data["type"] == "module"
            )
        }
