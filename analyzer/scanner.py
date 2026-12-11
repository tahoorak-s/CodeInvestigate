
import ast
from pathlib import Path

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "build",
    "dist"
}


class RepositoryScanner:

    def __init__(self):
        self.results = {
            "files": [],
            "functions": [],
            "classes": [],
            "imports": [],
            "calls": [],
            "errors": []
        }
        # Keep a readable AST representation for terminal inspection.
        self.ast_trees = {}

    def analyze_file(self, file_path, root):

        relative_path = str(file_path.relative_to(root))

        try:
            source = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            tree = ast.parse(source, filename=relative_path)
            self.ast_trees[relative_path] = ast.dump(tree, indent=2)

            functions = []
            classes = []
            imports = []
            calls = []

            scope = []

            class Visitor(ast.NodeVisitor):

                def visit_FunctionDef(self, node):

                    qualified_name = ".".join(
                        scope + [node.name]
                    )

                    functions.append({
                        "name": node.name,
                        "qualified_name": qualified_name,
                        "file": relative_path,
                        "line": node.lineno,
                        "end_line": node.end_lineno
                    })

                    scope.append(node.name)
                    self.generic_visit(node)
                    scope.pop()

                visit_AsyncFunctionDef = visit_FunctionDef

                def visit_ClassDef(self, node):

                    qualified_name = ".".join(
                        scope + [node.name]
                    )

                    classes.append({
                        "name": node.name,
                        "qualified_name": qualified_name,
                        "file": relative_path,
                        "line": node.lineno
                    })

                    scope.append(node.name)
                    self.generic_visit(node)
                    scope.pop()

                def visit_Import(self, node):

                    for item in node.names:
                        imports.append({
                            "module": item.name,
                            "file": relative_path,
                            "line": node.lineno
                        })

                def visit_ImportFrom(self, node):

                    imports.append({
                        "module": node.module,
                        "file": relative_path,
                        "line": node.lineno
                    })

                def visit_Call(self, node):

                    if isinstance(node.func, ast.Name):
                        name = node.func.id

                    elif isinstance(node.func, ast.Attribute):
                        name = node.func.attr

                    else:
                        name = "unknown"

                    calls.append({
                        "caller": ".".join(scope) or "<module>",
                        "callee": name,
                        "file": relative_path,
                        "line": node.lineno
                    })

                    self.generic_visit(node)

            Visitor().visit(tree)

            self.results["files"].append(relative_path)
            self.results["functions"].extend(functions)
            self.results["classes"].extend(classes)
            self.results["imports"].extend(imports)
            self.results["calls"].extend(calls)

        except (SyntaxError, ValueError) as error:

            self.results["errors"].append({
                "file": relative_path,
                "error": str(error)
            })

    def display_ast(self):
        """Print each parsed file's AST structure in the terminal."""
        print("\n========== ABSTRACT SYNTAX TREES (AST) ==========")

        if not self.ast_trees:
            print("No AST structures were generated.")
            return

        for file_name, tree_text in self.ast_trees.items():
            print(f"\n--- AST: {file_name} ---")
            print(tree_text)

        print("\n========== END AST DISPLAY ==========")

    def scan(self, repository_path):

        root = Path(repository_path).resolve()

        for file_path in root.rglob("*.py"):

            if any(
                part in IGNORED_DIRS
                for part in file_path.parts
            ):
                continue

            self.analyze_file(file_path, root)

        return self.results
