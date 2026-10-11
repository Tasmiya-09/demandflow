import clickhouse_connect
import psycopg2

from config import settings


def get_connection():
    return psycopg2.connect(
        host=settings["PG_HOST"],
        port=int(settings["PG_PORT"]),
        dbname=settings["PG_DB"],
        user=settings["PG_USER"],
        password=settings["PG_PASSWORD"],
    )


def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host=settings["CH_HOST"],
        port=int(settings["CH_PORT"]),
        username=settings["CH_USER"],
        password=settings["CH_PASSWORD"],
        database=settings["CH_DB"],
    )