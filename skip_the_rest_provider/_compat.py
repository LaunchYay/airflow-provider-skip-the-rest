"""The same names on Airflow 2 and 3."""

try:
    from airflow.sdk import BaseHook, BaseOperator
    from airflow.sdk.bases.sensor import BaseSensorOperator
except ImportError:  # Airflow 2
    from airflow.hooks.base import BaseHook
    from airflow.models.baseoperator import BaseOperator
    from airflow.sensors.base import BaseSensorOperator

try:
    from airflow.sdk.exceptions import AirflowException
except ImportError:
    from airflow.exceptions import AirflowException

__all__ = ["AirflowException", "BaseHook", "BaseOperator", "BaseSensorOperator"]
