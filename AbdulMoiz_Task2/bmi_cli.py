"""Beginner version. Run with python bmi_cli.py."""

from decimal import Decimal

from bmi import Measurement, positive_number


def prompt(field: str, unit: str) -> Decimal:
    while True:
        text = input(f"Enter {field.lower()} ({unit}): ")
        try:
            return positive_number(text, field)
        except ValueError as error:
            print(error)


def main() -> None:
    try:
        weight = prompt("Weight", "kg")
        height = prompt("Height", "m")
        result = Measurement(weight, height)
        print(f"BMI: {result.bmi:.2f}")
        print(f"Category: {result.category}")
    except (EOFError, KeyboardInterrupt):
        print("\nCalculation cancelled.")


if __name__ == "__main__":
    main()
