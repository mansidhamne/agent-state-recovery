"""Scripted crew for the healthcare domain (contract C3): plays the designed answer for clean runs."""
from domains._oracle_crew import OracleCrew


def client() -> OracleCrew:
    return OracleCrew("healthcare")
