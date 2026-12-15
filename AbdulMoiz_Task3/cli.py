"""Run with python cli.py. Only the Python standard library is required."""

from generator import (
    AMBIGUOUS,
    CHARACTER_TYPES,
    MAX_LENGTH,
    MIN_LENGTH,
    generate_password,
    parse_length,
    password_strength,
)


def ask_yes_no(question: str) -> bool:
    while True:
        answer = input(f"{question} [y/n] ").strip().lower()
        if answer in ("yes", "y"):
            return True
        if answer in ("no", "n"):
            return False
        print("Please enter y or n.")


def ask_length() -> int:
    while True:
        try:
            return parse_length(input(f"Password length ({MIN_LENGTH}-{MAX_LENGTH}): "))
        except ValueError as error:
            print(error)


def ask_types() -> list[str]:
    while True:
        selected = [name for name in CHARACTER_TYPES if ask_yes_no(f"Include {name.lower()}?")]
        if len(selected) >= 2:
            return selected
        print("Choose at least two character types. Please select again.")


def main() -> None:
    print("Password Generator")
    try:
        while True:
            length = ask_length()
            selected = ask_types()
            exclude = ask_yes_no(f"Exclude similar characters ({' '.join(AMBIGUOUS)})?")
            password = generate_password(length, selected, exclude)
            print(f"\nPassword: {password}")
            print(f"Strength: {password_strength(password)}\n")
            if not ask_yes_no("Generate another password?"):
                return
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")


if __name__ == "__main__":
    main()
