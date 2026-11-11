"""Original transformation: unique customers before joining orders."""

import json
import sys

from shared import database

with database(sys.argv[1], sys.argv[2]) as connection:
    rows = connection.execute(
        "SELECT o.customer_id, SUM(o.amount) FROM orders o "
        "JOIN (SELECT DISTINCT customer_id FROM profiles) p ON o.customer_id=p.customer_id "
        "GROUP BY o.customer_id"
    ).fetchall()
print(json.dumps({"schema": [["customer_id", "text"], ["total", "integer"]],
                  "rows": [list(row) for row in rows]}))
