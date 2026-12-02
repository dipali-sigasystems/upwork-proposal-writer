"""
Pytest configuration — adds backend/ to sys.path so `app.*` imports work.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
