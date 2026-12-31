"""Template entry point for regression metrics and paired statistical tests.

Regression tests live in scripts/tests; this module supplies evaluation functions.
"""
from .evaluation import bootstrap_ci, metrics, paired_comparison, rmse

__all__ = ['bootstrap_ci', 'metrics', 'paired_comparison', 'rmse']
