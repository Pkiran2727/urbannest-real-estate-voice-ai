import argparse
from pathlib import Path
from ingestion.pipeline import run

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", required=True)
    p.add_argument("--db-path", default="database/urbannest.db")
    p.add_argument("--report-dir", default="reports")
    a = p.parse_args()
    print(run(Path(a.data_dir), Path(a.db_path), Path(a.report_dir)))
