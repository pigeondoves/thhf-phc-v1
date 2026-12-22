#!/usr/bin/env python3
import os
import re
import sqlite3

API_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.abspath(os.path.join(API_DIR, "../weights/tcm_graph.db"))

class TCMGraphRetriever:
    """Clean SQLite + FTS5 knowledge graph interface without hardcoded templates (无硬编码知识图谱检索接口)."""
    def __init__(self, db_path: str = DEFAULT_DB):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)

    def query_graph(self, query: str, limit: int = 8) -> dict:
        cur = self.conn.cursor()
        tokens = [w for w in re.findall(r"[\u0400-\u04FFa-zA-Z\u4e00-\u9fff]{2,}", query)][:6]
        if not tokens:
            return {"nodes": [], "evidence": []}
        fts_q = " OR ".join(f'"{t}"' for t in tokens)
        nodes, evidence = [], []
        try:
            rows = cur.execute(
                "SELECT item_type, item_id, content FROM fts_index WHERE fts_index MATCH ? LIMIT ?",
                (fts_q, limit),
            ).fetchall()
            for r in rows:
                entry = {"type": r[0], "id": r[1], "text": r[2], "snippet": r[2], "title": r[1]}
                if r[0] == "node":
                    nodes.append(entry)
                else:
                    evidence.append(r[2])
        except sqlite3.OperationalError:
            pass
        return {"nodes": nodes, "evidence": evidence}

    def retrieve(self, query: str, limit: int = 8) -> list:
        res = self.query_graph(query, limit)
        return res["nodes"] + res["evidence"]

    def close(self):
        self.conn.close()

TCMKnowledgeBase = TCMGraphRetriever
