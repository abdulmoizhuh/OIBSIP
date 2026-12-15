"""Shared metric BMI calculation and validation for both interfaces."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


def positive_number(text: str, field: str) -> Decimal:
    try:
        if "_" in text:
            raise InvalidOperation
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError(f"{field} must be a number, for example 1.75 or 70.") from None
    if not value.is_finite() or value <= 0:
        raise ValueError(f"{field} must be a finite number greater than zero.")
    if field == "Weight" and not Decimal("0.01") <= value <= 2000:
        raise ValueError("Enter weight in kilograms between 0.01 and 2000.")
    if field == "Height" and not Decimal("0.1") <= value <= 3:
        raise ValueError("Enter height in metres between 0.1 and 3, for example 1.75.")
    return value


def classify(bmi: Decimal) -> str:
    if bmi < Decimal("18.5"):
        return "Underweight"
    if bmi < 25:
        return "Normal"
    if bmi < 30:
        return "Overweight"
    return "Obese"


@dataclass(frozen=True)
class Measurement:
    weight: Decimal
    height: Decimal

    @property
    def bmi(self) -> Decimal:
        return self.weight / (self.height ** 2)

    @property
    def category(self) -> str:
        return classify(self.bmi)


def calculate(weight: str, height: str) -> Measurement:
    kg = positive_number(weight, "Weight")
    metres = positive_number(height, "Height")
    return Measurement(kg, metres)
