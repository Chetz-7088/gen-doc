from pathlib import Path
import shutil

SOURCE_ROOT = Path("doc_files")

def save_documented_file(report_id: str, original_path: str, content: str) -> str:
    """
    Saves the documented file inside:

    doc_files/<report_id>/

    Only the filename is preserved.
    """
    
    report_dir = SOURCE_ROOT / report_id

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    filename = original_path.replace("/", "_").replace("\\", "_")
    
    output_path = report_dir / filename
    
    output_path.write_text(content, encoding="utf-8")

    return str(output_path)


def delete_documented_files(report_id: str) -> None:
    report_dir = SOURCE_ROOT / report_id

    shutil.rmtree(report_dir, ignore_errors=True)