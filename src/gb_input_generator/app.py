"""
Main application entry point.
"""

from gb_input_generator.presentation import cli


def main() -> None:
    """Run the Typer command line interface."""
    cli.app()


if __name__ == "__main__":
    main()
