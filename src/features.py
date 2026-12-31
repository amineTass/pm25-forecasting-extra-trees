"""Template entry point for the calendar-safe historical feature constructor.

The complete atmospheric t-1 join and calendar encoding are in data.prepare.
FEATURES declares the exact inputs passed to every fitted model.
"""
from .data import BASE_FEATURES, target_history
from .preprocessing import FEATURES, GASES

__all__ = ['BASE_FEATURES', 'FEATURES', 'GASES', 'target_history']
