import logging

from .ducklake import maintain

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    maintain()
    logger.info("DuckLake maintenance complete")


if __name__ == "__main__":
    main()
