"""Demo of the interactive UI components (issue #27).

Run from the repository root:
    python examples/interactive_demo.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from ReFreSH.MobileSuit.UI.IOInteractive import IOInteractive  # noqa: E402


def main():
    ui = IOInteractive()

    fruit = ui.SingleSelection(["Apple", "Banana", "Cherry"], "Pick a fruit:")
    print(f"Single selection -> {fruit}")

    toppings = ui.MultiSelection(["Cheese", "Ham", "Olives", "Pineapple"], "Pick toppings:")
    print(f"Multi selection  -> {toppings}")

    ok = ui.Confirm("Order now?", default_value=True)
    print(f"Confirm          -> {ok}")

    print(f"ParseRange('1-3 5 7-9') -> {IOInteractive.ParseRange('1-3 5 7-9')}")


if __name__ == "__main__":
    main()
