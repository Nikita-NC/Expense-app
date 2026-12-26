import json, sqlite3
from collections import Counter
from flask import Blueprint

dashboard = Blueprint("dashboard", __name__)

@dashboard.route("/health")
def health():
    try:
        con = sqlite3.connect("data/expenses.db")
        con.execute("SELECT 1 FROM expenses LIMIT 1")
        con.close()
        return {"status": "healthy"}
    except sqlite3.Error:
        return {"status": "unhealthy"}, 503

@dashboard.route("/dashboard")
def show():
    with open("data/app.log") as f:
        logs = [json.loads(line) for line in f]
    logs = [x for x in logs if x["path"] not in ("/health", "/dashboard")]
    total = len(logs)
    errors = sum(x["status"] >= 400 for x in logs)
    rate = round(errors / total * 100, 1) if total else 0
    avg = round(sum(x["ms"] for x in logs) / total, 2) if total else 0
    methods = dict(Counter(x["method"] for x in logs))
    return f"""<h1>Expense service dashboard</h1>
<p>Requests: {total}</p>
<p>Error rate: {rate}%</p>
<p>Server errors (5xx): {sum(x["status"] >= 500 for x in logs)}</p>
<p>Average response: {avg} ms</p>
<p>By method: {methods}</p>"""
