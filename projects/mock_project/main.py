"""
main.py

The entry point of the mock project.
"""

from __future__ import annotations

import sys
from calculator import Calculator


def run() -> None:
    calc = Calculator()
    
    val1 = 10.0
    val2 = 5.0
    
    print(f"Adding {val1} + {val2} = {calc.add(val1, val2)}")
    print(f"Subtracting {val1} - {val2} = {calc.subtract(val1, val2)}")


if __name__ == "__main__":
    run()
