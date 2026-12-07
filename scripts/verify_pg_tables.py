import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sqlalchemy import create_engine, text

engine = create_engine(os.environ["SALES_SCOPE_DATABASE_URL"])
schema = os.environ.get("SALES_SCOPE_PG_SCHEMA", "clawhunt_2328_mig")
with engine.connect() as conn:
    print("server_version:", conn.execute(text("select version()")).scalar())
    print("schema:", schema)
    rows = conn.execute(
        text(
            "select table_name from information_schema.tables "
            "where table_schema = :s order by table_name"
        ),
        {"s": schema},
    ).scalars().all()
    print("tables:", len(rows))
    for name in rows:
        cols = conn.execute(
            text(
                "select column_name from information_schema.columns "
                "where table_schema = :s and table_name = :t order by ordinal_position"
            ),
            {"s": schema, "t": name},
        ).scalars().all()
        print("  -", name, "->", ",".join(cols))
    ver = conn.execute(text('select version_num from "' + schema + '".alembic_version')).scalar()
    print("alembic_version:", ver)
