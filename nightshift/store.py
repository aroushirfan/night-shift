"""PostgreSQL storage: nights, cases, every step, human decisions, and the crew's memory."""
import os
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .config import ROOT

SCHEMA = """
CREATE TABLE IF NOT EXISTS nights (
  id serial PRIMARY KEY, started timestamptz NOT NULL DEFAULT now(), finished timestamptz,
  data_updated text NOT NULL, summary jsonb);
CREATE TABLE IF NOT EXISTS cases (
  id serial PRIMARY KEY, night_id int NOT NULL REFERENCES nights ON DELETE CASCADE,
  sat_id int NOT NULL, other_id int NOT NULL, answer text NOT NULL, body jsonb NOT NULL,
  human text, human_at timestamptz);
CREATE INDEX IF NOT EXISTS cases_pair ON cases (sat_id, other_id);
CREATE TABLE IF NOT EXISTS steps (
  id serial PRIMARY KEY, case_id int NOT NULL REFERENCES cases ON DELETE CASCADE,
  who text NOT NULL, what text NOT NULL, ok boolean NOT NULL, tokens int NOT NULL, ms int NOT NULL);
"""
_server = None


def address():
    """Uses DATABASE_URL if set, otherwise a private PostgreSQL inside data/pg."""
    global _server
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    if _server is None:
        import pixeltable_pgserver
        _server = pixeltable_pgserver.get_server(ROOT / "data" / "pg")
    return _server.get_uri()


class Store:
    def __init__(self, url=None):
        self.url = url or address()
        with self.db() as c:
            c.execute(SCHEMA)

    @contextmanager
    def db(self):
        with psycopg.connect(self.url, row_factory=dict_row) as c:
            yield c

    def new_night(self, updated):
        with self.db() as c:
            return c.execute("INSERT INTO nights (data_updated) VALUES (%s) RETURNING id", (updated,)).fetchone()["id"]

    def save_case(self, night_id, case, steps):
        with self.db() as c:
            cid = c.execute(
                "INSERT INTO cases (night_id, sat_id, other_id, answer, body) VALUES (%s,%s,%s,%s,%s) RETURNING id",
                (night_id, case["sat_id"], case["other_id"], case["answer"], Jsonb(case))).fetchone()["id"]
            for s in steps:
                c.execute("INSERT INTO steps (case_id, who, what, ok, tokens, ms) VALUES (%s,%s,%s,%s,%s,%s)",
                          (cid, s["who"], s["what"], s["ok"], s["tokens"], s["ms"]))
        return cid

    def finish(self, night_id, summary):
        with self.db() as c:
            c.execute("UPDATE nights SET finished = now(), summary = %s WHERE id = %s", (Jsonb(summary), night_id))

    def memory(self, sat_id, other_id, limit=3):
        """What the crew and the human said about this same pair on earlier nights."""
        with self.db() as c:
            return c.execute(
                """SELECT c.answer, c.human, c.body->>'km' AS km, n.data_updated FROM cases c
                   JOIN nights n ON n.id = c.night_id WHERE c.sat_id = %s AND c.other_id = %s
                   AND n.finished IS NOT NULL ORDER BY c.id DESC LIMIT %s""",
                (sat_id, other_id, limit)).fetchall()

    def same_pass(self, sat_id, other_id, tca, limit=6):
        """What earlier nights said about this very pass, newest first. The time may move a little."""
        with self.db() as c:
            return c.execute(
                """SELECT c.body->>'km' AS km, c.body->>'worst' AS worst, n.finished FROM cases c
                   JOIN nights n ON n.id = c.night_id WHERE c.sat_id = %s AND c.other_id = %s AND n.finished IS NOT NULL
                   AND abs(extract(epoch FROM (c.body->>'tca')::timestamptz - %s)) < 1800
                   ORDER BY c.id DESC LIMIT %s""", (sat_id, other_id, tca, limit)).fetchall()

    def decide(self, case_id, choice):
        with self.db() as c:
            return c.execute("UPDATE cases SET human = %s, human_at = now() WHERE id = %s",
                             (choice, case_id)).rowcount == 1

    def latest(self):
        with self.db() as c:
            n = c.execute("SELECT * FROM nights WHERE finished IS NOT NULL ORDER BY id DESC LIMIT 1").fetchone()
            if not n:
                return None
            cases = c.execute("SELECT id, body, human FROM cases WHERE night_id = %s ORDER BY id", (n["id"],)).fetchall()
            steps = c.execute("""SELECT s.* FROM steps s JOIN cases c ON c.id = s.case_id
                                 WHERE c.night_id = %s ORDER BY s.id""", (n["id"],)).fetchall()
        out = []
        for row in cases:
            mine = [{k: s[k] for k in ("who", "what", "ok", "tokens", "ms")} for s in steps if s["case_id"] == row["id"]]
            out.append({**row["body"], "id": row["id"], "human": row["human"], "steps": mine})
        return {"id": n["id"], "data_updated": n["data_updated"], "finished": n["finished"].isoformat(),
                "summary": n["summary"], "cases": out}
