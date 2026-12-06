
import ast
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class CodeRetriever:

    def __init__(self, model_name="all-MiniLM-L6-v2"):

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

        self.chunks = []
        self.index = None
        self.embeddings = None

    def index_repository(self, analysis, repository_path):

        self.chunks = []
        self.index = None
        self.embeddings = None

        repository_path = Path(repository_path).resolve()

        print("\n===== FAISS REPOSITORY INDEXING =====")
        print("Repository:", repository_path)

        if not repository_path.exists():
            print("ERROR: Repository does not exist.")
            return

        ignored_dirs = {
            ".git", ".venv", "venv", "__pycache__",
            "node_modules", "build", "dist"
        }

        python_files = [
            path for path in repository_path.rglob("*.py")
            if not any(part in ignored_dirs for part in path.parts)
        ]

        print("Python files discovered:", len(python_files))

        for file_path in python_files:

            try:
                source_code = file_path.read_text(encoding="utf-8")
                tree = ast.parse(source_code)

                for node in ast.walk(tree):

                    if isinstance(
                        node,
                        (ast.FunctionDef, ast.AsyncFunctionDef)
                    ):

                        code = ast.get_source_segment(source_code, node)

                        if not code:
                            continue

                        relative_path = str(
                            file_path.relative_to(repository_path)
                        )

                        self.chunks.append({
                            "name": node.name,
                            "file": relative_path,
                            "start_line": node.lineno,
                            "end_line": node.end_lineno,
                            "code": code,
                            "text": (
                                f"Function {node.name} "
                                f"File {relative_path} "
                                f"{code}"
                            )
                        })

            except Exception as error:
                print(f"Error reading {file_path}: {error}")

        print("Total code chunks:", len(self.chunks))

        if not self.chunks:
            print("No functions found.")
            return

        documents = [chunk["text"] for chunk in self.chunks]

        self.embeddings = self.model.encode(
            documents,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        self.embeddings = np.asarray(
            self.embeddings,
            dtype=np.float32
        )

        dimension = self.embeddings.shape[1]

        self.index = faiss.IndexFlatIP(dimension)

        self.index.add(self.embeddings)

        print("\nFAISS indexing completed successfully!")
        print("Embedding dimensions:", dimension)
        print("Indexed vectors:", self.index.ntotal)

    def search(self, query, top_k=5):

        if self.index is None or not self.chunks:
            return []

        query_embedding = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        query_embedding = np.asarray(
            query_embedding,
            dtype=np.float32
        )

        k = min(top_k, len(self.chunks))

        scores, indices = self.index.search(
            query_embedding,
            k
        )

        results = []

        for score, index in zip(scores[0], indices[0]):

            if index < 0:
                continue

            chunk = self.chunks[index].copy()
            chunk["score"] = float(score)

            results.append(chunk)

        return results

