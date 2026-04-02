import json
from pathlib import Path
from src.constants import HTML_PAGE_TOP, HTML_PAGE_BOTTOM, HTML_PAGE_MIDDLE


def read_file(path):
    """
    Reads a file and returns its content, or None if not found.

    Args:
        path: Path-like or string to the file

    Returns:
        str or None: File content or None on failure
    """
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception:
        return None


def load_evaluations_from_mapping(
    mapping_file="evaluation_mapping.json",
):
    """
    Loads evaluation data using the mapping file produced during prompt generation.

    For each entry the mapping file records:
      - assignment_file:   path to the homework requirements (homeworks/N.md)
      - submission_files:  list of paths to the student's submitted code
      - result_file:       path to the LLM evaluation result

    Args:
        mapping_file: Path to evaluation_mapping.json

    Returns:
        dict: Nested dict  evaluations[student_name][hw_num(int)] = {
                  "assignment": str,
                  "submission": str,
                  "content":    str,
              }
    """
    mapping_path = Path(mapping_file)
    if not mapping_path.exists():
        print(f"Mapping file '{mapping_file}' not found.")
        print("Run prompt generation first to create the mapping file.")
        return {}

    with open(mapping_path, "r", encoding="utf-8") as f:
        mapping = json.load(f)

    evaluations = {}

    for student_name, homeworks in mapping.items():
        for hw_key, paths in homeworks.items():
            hw_num = int(hw_key)

            assignment_text = read_file(paths.get("assignment_file", "")) or ""

            submission_parts = []
            for sub_path in paths.get("submission_files", []):
                code = read_file(sub_path)
                if code:
                    filename = Path(sub_path).name
                    submission_parts.append(f"# File: {filename}\n\n{code}")
            submission_code = ("\n" + "-" * 80 + "\n").join(submission_parts)

            result_content = read_file(paths.get("result_file", "")) or ""

            if not result_content:
                # Skip entries that have no evaluation yet
                continue

            if student_name not in evaluations:
                evaluations[student_name] = {}

            evaluations[student_name][hw_num] = {
                "assignment": assignment_text,
                "submission": submission_code,
                "content": result_content,
            }

    return evaluations


def generate_html(evaluations, output_file="evaluations.html"):
    """
    Generates an HTML file with student evaluations.

    Args:
        evaluations: Dict produced by load_evaluations_from_mapping()
        output_file: Output HTML filename
    """
    evaluations_json = json.dumps(evaluations, ensure_ascii=False, indent=2)
    html_content = HTML_PAGE_TOP + HTML_PAGE_MIDDLE + evaluations_json + HTML_PAGE_BOTTOM

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"HTML file generated: {output_file}")
    print(f"Total students: {len(evaluations)}")


def main():
    """
    Main function: loads evaluations from the mapping file and generates the HTML report.
    """
    evaluations = load_evaluations_from_mapping()

    if not evaluations:
        print("No evaluation data found.")
        return

    generate_html(evaluations)


if __name__ == "__main__":
    main()
