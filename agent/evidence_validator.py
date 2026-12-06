from pathlib import Path


class EvidenceValidator:

    def __init__(self, analysis, graph, repository_path):
        self.analysis = analysis
        self.graph = graph
        self.repository_path = Path(repository_path).resolve()

    def validate(self, report):
        original = report.get("evidence", [])
        valid = []
        issues = []

        for item in original:
            name = item.get("name")
            relative = item.get("file", "")
            path = (self.repository_path / relative).resolve()
            start = item.get("start_line")
            end = item.get("end_line")

            if not path.is_relative_to(self.repository_path):
                issues.append(f"{name}: invalid file path")
                continue

            if not path.is_file():
                issues.append(f"{name}: file does not exist")
                continue

            if (not isinstance(start, int) or
                not isinstance(end, int) or
                start < 1 or end < start):
                issues.append(f"{name}: invalid line range")
                continue

            try:
                lines = path.read_text(
                    encoding="utf-8", errors="replace"
                ).splitlines()
            except OSError:
                issues.append(f"{name}: cannot read file")
                continue

            if end > len(lines):
                issues.append(f"{name}: line range exceeds file")
                continue

            exists = any(
                f.get("file") == relative
                and f.get("name") == name
                and f.get("line") == start
                for f in self.analysis.get("functions", [])
            )

            if not exists:
                issues.append(f"{name}: function not found at cited location")
                continue

            actual = "\n".join(lines[start - 1:end]).strip()
            expected = item.get("code", "").strip()

            if actual != expected:
                issues.append(f"{name}: source code does not match citation")
                continue

            checked = item.copy()
            checked["validated"] = True
            valid.append(checked)

        valid_relationships = []

        for relationship in report.get("relationships", []):
            caller = relationship.get("caller")
            callee = relationship.get("callee")

            if caller and callee and callee in self.graph.get_callees(caller):
                valid_relationships.append(relationship)
            else:
                issues.append(
                    f"Unverified relationship: {caller} -> {callee}"
                )

        report["evidence"] = valid
        report["relationships"] = valid_relationships
        report["validation"] = {
            "passed": len(issues) == 0,
            "valid_evidence": len(valid),
            "invalid_evidence": len(original) - len(valid),
            "valid_relationships": len(valid_relationships),
            "issues": issues,
            "scope": (
                "Validates source files, function locations, source snippets "
                "and graph relationships. It does not prove every natural "
                "language claim made by an LLM."
            )
        }

        return report
