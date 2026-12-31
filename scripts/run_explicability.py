"""Recompute rank stability from measured importances and refresh deliverables."""
from src.explainability import main
from src.package_results import main as package_results

if __name__ == '__main__':
    main()
    package_results()
