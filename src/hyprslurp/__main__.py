"""Entry point for hyprslurp.

This allows running the package with: python -m hyprslurp
"""
import sys


def main():
    """Main entry point."""
    from .app import HyprslurpApplication

    app = HyprslurpApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
