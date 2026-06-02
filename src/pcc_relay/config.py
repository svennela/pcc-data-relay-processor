"""Configuration for Data Relay SQL connection."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    sql_server: str
    sql_database: str
    sql_user: str
    sql_password: str
    connection_timeout: int = 30

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv()
        return cls(
            sql_server=os.environ["PCC_SQL_SERVER"],
            sql_database=os.environ["PCC_SQL_DATABASE"],
            sql_user=os.environ["PCC_SQL_USER"],
            sql_password=os.environ["PCC_SQL_PASSWORD"],
            connection_timeout=int(os.getenv("PCC_SQL_TIMEOUT", "30")),
        )

    @property
    def odbc_connection_string(self) -> str:
        return (
            "DRIVER={ODBC Driver 18 for SQL Server};"
            f"SERVER={self.sql_server};"
            f"DATABASE={self.sql_database};"
            f"UID={self.sql_user};"
            f"PWD={self.sql_password};"
            "Encrypt=yes;TrustServerCertificate=no;"
            f"Connection Timeout={self.connection_timeout};"
        )
