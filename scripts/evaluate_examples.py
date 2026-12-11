"""Run the released GGUF on the 30 example questions. See model/README.md."""
import argparse
import csv
import json
import re
import sqlite3
import time
from pathlib import Path

from llama_cpp import Llama, __version__

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "budget": "date TEXT, category TEXT, amount INTEGER, type TEXT",
    "sales": "region TEXT, quarter TEXT, revenue INTEGER, units INTEGER",
    "students": "name TEXT, subject TEXT, grade INTEGER, year INTEGER",
}


def clean_sql(text):
    """Mirror the app's first-statement extraction before executing the query."""
    match = re.search(r"```(?:[a-zA-Z]+)?\s*([\s\S]*?)```", text)
    return (match.group(1) if match else text.replace("```", "")).split(";", 1)[0].strip()


def query_rows(connection, sql):
    if not re.match(r"^(select|with)\b", sql, re.I) or re.search(
        r"\b(insert|update|delete|drop|alter|create|attach|pragma|replace)\b", sql, re.I
    ):
        return {"error": "query outside the app read-only filter"}
    deadline = time.monotonic() + 2
    connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 2000)
    try:
        cursor = connection.execute(sql)
        return {"columns": [col[0] for col in cursor.description], "rows": cursor.fetchall()}
    except sqlite3.Error as err:
        return {"error": str(err)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--output", type=Path, default=Path("local-gguf-results.json"))
    args = parser.parse_args()
    model = Llama(model_path=str(args.model), chat_format="chatml", n_ctx=768,
                  n_threads=4, n_threads_batch=5, n_batch=128, seed=7, verbose=False)
    system_prompt = (ROOT / "model/Modelfile").read_text().split('"""')[1]
    samples = json.loads((ROOT / "examples/questions.json").read_text())
    report = {"runtime": f"llama-cpp-python {__version__}", "datasets": {}}
    for dataset, cases in samples.items():
        schema = "CREATE TABLE sheet (" + SCHEMAS[dataset] + ")"
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute(schema)
            with (ROOT / "data" / f"{dataset}.csv").open(newline="") as source:
                records = csv.reader(source)
                next(records)
                conn.executemany("INSERT INTO sheet VALUES (?, ?, ?, ?)", records)
            conn.execute("PRAGMA query_only = ON")
            rows = report["datasets"][dataset] = []
            for case in cases:
                question = case["question"]
                reply = model.create_chat_completion(messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Schema:\n{schema}\n\nQuestion: {question}"},
                ], temperature=0, max_tokens=160)
                sql = clean_sql(reply["choices"][0]["message"]["content"])
                rows.append({"question": question, "sql": sql, **query_rows(conn, sql)})
        finally:
            conn.close()
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
