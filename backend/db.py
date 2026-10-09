import os

import clickhouse_connect
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return psycopg2.connect(
        host=os.getenv("PG_HOST"),
        port=os.getenv("PG_PORT"),
        dbname=os.getenv("PG_DB"),
        user=os.getenv("PG_USER"),
        password=os.getenv("PG_PASSWORD"),
    )


def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host=os.getenv("CH_HOST"),
        port=int(os.getenv("CH_PORT")),
        username=os.getenv("CH_USER"),
        password=os.getenv("CH_PASSWORD"),
        database=os.getenv("CH_DB"),
    )