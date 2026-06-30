import re, sqlite3, sqlparse
from app.config import settings
from app.llm import chat_completion

SCHEMA_TEXT = """
Table claims(claim_id TEXT PRIMARY KEY, patient_id TEXT, patient_name TEXT, department TEXT,
claim_type TEXT, diagnosis_code TEXT, insurer TEXT, claimed_amount REAL, approved_amount REAL,
status TEXT, submitted_date TEXT, resolved_date TEXT)
Table maintenance_tickets(ticket_id TEXT PRIMARY KEY, equipment_name TEXT, equipment_id TEXT,
category TEXT, campus TEXT, issue_type TEXT, fault_code TEXT, raised_by TEXT, raised_date TEXT,
resolved_date TEXT, status TEXT, resolution_note TEXT)
"""

def clean_sql(raw: str) -> str:
    raw = raw.strip()
    raw = re.sub(r"```(?:sql)?", "", raw, flags=re.I).replace("```", "")
    match = re.search(r"(?is)\b(select|with)\b.+", raw)
    if not match:
        raise ValueError("No SQL SELECT found")
    sql = match.group(0).strip().rstrip(";") + ";"
    parsed = sqlparse.parse(sql)
    if not parsed:
        raise ValueError("Invalid SQL")
    first = parsed[0]
    if first.get_type() not in ("SELECT", "UNKNOWN"):
        raise ValueError("Only read-only SELECT/WITH queries are allowed")
    lowered = sql.lower()
    forbidden = ["insert", "update", "delete", "drop", "alter", "create", "attach", "pragma", "replace"]
    if any(re.search(rf"\b{x}\b", lowered) for x in forbidden):
        raise ValueError("Only read-only SQL is allowed")
    return sql

def execute_sql(sql: str) -> tuple[list[str], list[tuple]]:
    con = sqlite3.connect(settings.sqlite_db_path)
    try:
        cur = con.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description or []]
        return cols, rows
    finally:
        con.close()

def sql_rag_chain(question: str) -> str:
    system = "You are a careful SQL generator. Return only one SQLite SELECT statement. No markdown."
    user = f"Schema:\n{SCHEMA_TEXT}\nQuestion: {question}\nReturn only safe read-only SQLite SQL."
    raw_sql = chat_completion(system, user, temperature=0)
    if raw_sql.startswith("LLM_API_KEY"):
        # deterministic fallback for local testing without an LLM key
        q = question.lower()
        if "pending" in q and "claim" in q:
            raw_sql = "SELECT COUNT(*) AS pending_claims FROM claims WHERE status = 'pending';"
        elif "escalated" in q and "maintenance" in q:
            raw_sql = "SELECT COUNT(*) AS escalated_tickets FROM maintenance_tickets WHERE status = 'escalated';"
        elif "total" in q and "department" in q:
            raw_sql = "SELECT department, SUM(claimed_amount) AS total_claimed FROM claims GROUP BY department ORDER BY total_claimed DESC;"
        elif "average" in q and "approved" in q:
            raw_sql = "SELECT AVG(approved_amount) AS avg_approved_amount FROM claims WHERE status = 'approved' AND approved_amount IS NOT NULL;"
        else:
            raw_sql = "SELECT COUNT(*) AS total_claims FROM claims;"
    sql = clean_sql(raw_sql)
    cols, rows = execute_sql(sql)
    answer_system = "Answer the user's question clearly using the SQL result. Include the SQL used."
    answer_user = f"Question: {question}\nSQL: {sql}\nColumns: {cols}\nRows: {rows[:50]}"
    answer = chat_completion(answer_system, answer_user, temperature=0.1)
    if answer.startswith("LLM_API_KEY"):
        return f"SQL used: `{sql}`\nResult columns: {cols}\nRows: {rows}"
    return answer

def looks_analytical(question: str) -> bool:
    q = question.lower()
    terms = ["how many", "count", "total", "average", "avg", "sum", "maximum", "minimum", "trend", "by department", "by status", "claims", "tickets", "amount"]
    return any(t in q for t in terms)
