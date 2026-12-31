"""Run every stage in order and stop if any stage fails."""
from src.run import run
from src.train import main as train
from src.package_results import main as package_results
from scripts.check_submission import main as check

if __name__ == '__main__':
    run()
    train()
    package_results()
    check()
