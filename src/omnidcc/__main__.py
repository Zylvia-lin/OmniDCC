"""Keep CLI output separate from the stdio MCP protocol."""

import argparse
import logging

from omnidcc import __version__


def main() -> None:
    """Start the MCP service, or handle explicit CLI options without connecting."""
    parser = argparse.ArgumentParser(description="OmniDCC local MCP workstation")
    parser.add_argument("--version", action="version", version=__version__)
    parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    from omnidcc.server import get_server
    from omnidcc.shared_knowledge import prepare_local_data

    prepare_local_data()
    get_server().run(transport="stdio")


if __name__ == "__main__":
    main()
