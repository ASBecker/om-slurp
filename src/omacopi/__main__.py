"""Entry point for omacopi.

This allows running the package with: python -m omacopi
"""
import sys


def main():
    """Main entry point."""
    from .app import OmacopiApplication

    app = OmacopiApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
