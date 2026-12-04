
import ast
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class CodeRetriever:

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b\w+\b",
            ngram_range=(1, 2),
            sublinear_tf=True
        )

        self.chunks = []
        self.matrix = None
    def index_repository(self, analysis, repository_path):
        self.chunks = []

        repository_path = Path(repository_path).resolve()

        print("\n===== INDEXING REPOSITORY =====")
        print("Repository:", repository_path)
        print("Repository exists:", repository_path.exists())

        if not repository_path.exists():
            print("ERROR: Repository path does not exist.")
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
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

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
                            "text": f"{node.name} {relative_path} {code}"
                        })

            except Exception as e:
                print(f"Error reading {file_path}: {e}")

        print("\n===== INDEXING SUMMARY =====")
        print("Total code chunks:", len(self.chunks))

        for chunk in self.chunks:
            print(f"Indexed: {chunk['name']} -> {chunk['file']}")

        if not self.chunks:
            print("WARNING: No functions were indexed.")
            self.vectorizer = None
            self.tfidf_matrix = None
            return

        documents = [chunk["text"] for chunk in self.chunks]

        self.vectorizer = TfidfVectorizer(
            token_pattern=r"(?u)\b\w+\b",
            ngram_range=(1, 2),
            sublinear_tf=True
        )

        self.tfidf_matrix = self.vectorizer.fit_transform(documents)

        print("\nTF-IDF indexing completed successfully!")
    
    def search(self, query, top_k=5):

        if self.vectorizer is None or self.tfidf_matrix is None:
            return []

        # Expand common technical concepts
        query_expansions = {
            "authentication": "authenticate login credentials validate user password session",
            "authenticate": "authentication login credentials validate user",
            "credentials": "credential validate_credentials authenticate password login",
            "database": "database connect connection get_user",
            "connection": "database connect connection",
            "login": "login authenticate authentication credentials session",
            "user": "user login authenticate credentials get_user"
        }

        expanded_terms = [query]

        query_words = query.lower().replace("?", "").split()

        for word in query_words:
            if word in query_expansions:
                expanded_terms.append(query_expansions[word])

        expanded_query = " ".join(expanded_terms)

        query_vector = self.vectorizer.transform([expanded_query])

        similarities = cosine_similarity(
            query_vector,
            self.tfidf_matrix
        ).flatten()

        ranked_indices = similarities.argsort()[::-1]

        results = []

        for index in ranked_indices:

            score = similarities[index]

            if score <= 0:
                continue

            chunk = self.chunks[index].copy()
            chunk["score"] = float(score)

            results.append(chunk)

            if len(results) >= top_k:
                break

        return results
