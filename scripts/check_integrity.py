
from semg_gesture_recognition.config import (
    raw_dir,
    reports_dir,
)
from semg_gesture_recognition.integrity import (
    expected_records,
    find_problems,
    missing_urls,
)


def main() -> None:
    problems=find_problems(raw_dir())
    missing = missing_urls(problems)
    out_dir = reports_dir() / "integrity"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "problems.csv"
    problems.to_csv(out_path, index=False)
    out_missing= out_dir / "missing_urls.txt"
    with open(out_missing, "w") as f:
        f.writelines(url + "\n" for url in missing)
    if problems.empty:
        print(f"No problems found. All {len(expected_records())} records are present and accounted for.")
    else:
        print(f" {len(problems)} Problems found and {problems['stem'].nunique()} unique stems affected. See {out_path} and {out_missing} for details.")



if __name__ == "__main__":
    main()