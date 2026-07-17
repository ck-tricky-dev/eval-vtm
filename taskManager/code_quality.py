import os
import tempfile

from a3s_code import analyze, configure


def check_task_content(content, language="python"):
    configure(output_format="json", severity_threshold="medium")

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=f".{language}", delete=False
    ) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        results = analyze(tmp_path)
        issues = results.get("issues", [])
        return {
            "has_issues": len(issues) > 0,
            "issue_count": len(issues),
            "issues": [
                {
                    "line": issue.get("line"),
                    "severity": issue.get("severity"),
                    "message": issue.get("message"),
                }
                for issue in issues
            ],
        }
    finally:
        os.unlink(tmp_path)


def get_supported_languages():
    return ["python", "javascript", "java", "ruby", "go"]
