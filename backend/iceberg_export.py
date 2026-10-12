import os
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
from pyiceberg.catalog.sql import SqlCatalog
from pyiceberg.exceptions import NamespaceAlreadyExistsError
from pyiceberg.types import StringType

from db import get_clickhouse_client

BASE_DIR = Path(__file__).parent.resolve()
WAREHOUSE_DIR = "warehouse"
TABLE = "demandflow.sales"

BASE_SCHEMA = pa.schema([
    ("id", pa.int64()),
    ("sale_date", pa.date32()),
    ("region", pa.string()),
    ("product", pa.string()),
    ("units_sold", pa.int32()),
])

SEGMENTS = {
    "Model S": "premium",
    "Model X": "premium",
    "Model 3": "mass-market",
    "Model Y": "mass-market",
    "Cybertruck": "truck",
}


def get_catalog() -> SqlCatalog:
    os.chdir(BASE_DIR)
    Path(WAREHOUSE_DIR).mkdir(exist_ok=True)
    catalog = SqlCatalog(
        "demandflow",
        uri=f"sqlite:///{(BASE_DIR / WAREHOUSE_DIR / 'catalog.db').as_posix()}",
        warehouse=WAREHOUSE_DIR,
    )
    try:
        catalog.create_namespace("demandflow")
    except NamespaceAlreadyExistsError:
        pass
    return catalog


def load_from_clickhouse() -> pa.Table:
    client = get_clickhouse_client()
    try:
        rows = client.query(
            "SELECT id, sale_date, CAST(region AS String), CAST(product AS String), units_sold "
            "FROM sales_analytics ORDER BY id"
        ).result_rows
    finally:
        client.close()

    ids, dates, regions, products, units = (list(col) for col in zip(*rows))
    return pa.table(
        {"id": ids, "sale_date": dates, "region": regions, "product": products, "units_sold": units},
        schema=BASE_SCHEMA,
    )


def main():
    catalog = get_catalog()
    if catalog.table_exists(TABLE):
        catalog.drop_table(TABLE)

    data = load_from_clickhouse()

    table = catalog.create_table(TABLE, schema=BASE_SCHEMA)
    table.append(data)
    print(f"Snapshot 1: loaded {data.num_rows} rows")

    with table.update_schema() as update:
        update.add_column("segment", StringType())

    segments = pa.array([SEGMENTS[p] for p in data.column("product").to_pylist()], pa.string())
    table.overwrite(data.append_column("segment", segments))
    print("Schema evolved: added 'segment' column; Snapshot 2: rewrote data with segments")

    table = catalog.load_table(TABLE)
    print("\nTime travel across snapshots:")
    for snap in table.snapshots():
        scanned = table.scan(snapshot_id=snap.snapshot_id).to_arrow()
        has_segment = "segment" in scanned.column_names
        filled = scanned.num_rows - scanned.column("segment").null_count if has_segment else 0
        units = pc.sum(scanned.column("units_sold")).as_py() if scanned.num_rows else 0
        operation = snap.summary.operation.value if snap.summary else "unknown"
        print(
            f"  snapshot {snap.snapshot_id} | {operation:<9} | rows={scanned.num_rows} "
            f"| units={units} | segment filled={filled}"
        )


if __name__ == "__main__":
    main()