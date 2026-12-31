"""Verify saved future scores, then regenerate tables, report and slides."""
from src.package_results import main
from scripts.check_submission import check_future_scores

if __name__ == '__main__':
    check_future_scores()
    main()
