"""Apache Airflow provider for Skip The Rest: what online software costs for your number of people."""

__version__ = "0.1.0"


def get_provider_info():
    """What Airflow reads through the ``apache_airflow_provider`` entry point."""
    return {
        "package-name": "airflow-provider-skip-the-rest",
        "name": "Skip The Rest",
        "description": (
            "Read what online software costs for a number of people, each price with "
            "the maker's page, and wait for a price to move."
        ),
        "versions": [__version__],
    }
