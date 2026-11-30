#!/usr/bin/env python3
"""Quick test to see if gh CLI works"""
import subprocess
import sys

try:
    result = subprocess.run(
        ['gh', 'auth', 'status'],
        capture_output=True,
        text=True,
        timeout=10
    )
    print("STDOUT:", result.stdout)
    print("STDERR:", result.stderr)
    print("RETURNCODE:", result.returncode)
except FileNotFoundError:
    print("ERROR: gh command not found")
except Exception as e:
    print(f"ERROR: {e}")
