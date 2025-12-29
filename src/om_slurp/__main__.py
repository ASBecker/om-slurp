"""Entry point for om-slurp.

This allows running the package with: python -m om_slurp
"""
import sys


def main():
    """Main entry point."""
    from .app import OmSlurpApplication

    app = OmSlurpApplication()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
