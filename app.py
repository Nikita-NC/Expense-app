import sqlite3, json, logging, time
from flask import Flask, request, send_file,g


app = Flask(__name__)

def run(sql, values=()):
    con = sqlite3.connect("data/expenses.db")
    con.row_factory = sqlite3.Row
    with con:
        cur = con.execute(sql, values)
        rows = [dict(r) for r in cur.fetchall()]
    con.close()
    return rows

run("CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY, item TEXT, amount REAL)")

def validate(data):
    if not isinstance(data, dict):
        return "send a JSON object"
    item = data.get("item")
    amount = data.get("amount")
    if not isinstance(item, str) or not item.strip():
        return "item must be non-empty text"
    if type(amount) not in (int, float) or not 0 < amount <= 1000000:
        return "amount must be a number above 0, up to 1000000"
    return None

def exists(expense_id):
    return bool(run("SELECT id FROM expenses WHERE id = ?", (expense_id,)))

@app.route("/expenses")
def list_expenses():
    return run("SELECT * FROM expenses")

@app.route("/expenses", methods=["POST"])
def add_expense():
    data = request.get_json(silent=True)
    error = validate(data)
    if error:
        return {"error": error}, 400
    item, amount = data["item"].strip(), data["amount"]
    new_id = run("INSERT INTO expenses (item, amount) VALUES (?, ?) RETURNING id",
                 (item, amount))[0]["id"]
    return {"id": new_id, "item": item, "amount": amount}, 201

@app.route("/expenses/<int:expense_id>", methods=["PUT"])
def update_expense(expense_id):
    data = request.get_json(silent=True)
    error = validate(data)
    if error:
        return {"error": error}, 400
    if not exists(expense_id):
        return {"error": "expense not found"}, 404    
    item, amount = data["item"].strip(), data["amount"]
    run("UPDATE expenses SET item = ?, amount = ? WHERE id = ?",
        (item, amount, expense_id))
    return {"id": expense_id, "item": item, "amount": amount}

@app.route("/expenses/<int:expense_id>", methods=["DELETE"])
def delete_expense(expense_id):
    if not exists(expense_id):
        return {"error": "expense not found"}, 404
    run("DELETE FROM expenses WHERE id = ?", (expense_id,))
    return {"deleted_id": expense_id}

logger = logging.getLogger("expenses")
logger.setLevel(logging.INFO)
logger.addHandler(logging.FileHandler("data/app.log"))

@app.before_request
def start_timer():
    g.start = time.time()

@app.after_request
def log_request(response):
    logger.info(json.dumps({
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "method": request.method,
        "path": request.path,
        "status": response.status_code,
        "ms": round((time.time() - g.start) * 1000, 2)
    }))
    return response

from dashboard import dashboard
app.register_blueprint(dashboard)

@app.route("/summary")
def summary():
    people = request.args.get("people", type=int)
    if people is None or people < 1:
        return {"error": "people must be a whole number, 1 or more"}, 400
    total = sum(row["amount"] for row in run("SELECT amount FROM expenses"))
    return {"total": total, "people": people, "share": round(total / people, 2)}

@app.route("/")
def home():
    return send_file("client.html")

if __name__ == "__main__":
    app.run(port=5000)
