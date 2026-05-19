"""SQLite 数据库：题库、历史试卷、模板、提示词、用量日志"""

import sqlite3
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from src.utils import simhash, hamming_distance

DB_PATH = Path(__file__).parent.parent / "data" / "papers.db"


def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    return c


def init_db():
    with _conn() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS questions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id        TEXT NOT NULL,
            section         TEXT NOT NULL,
            qtype           TEXT NOT NULL,
            content         TEXT NOT NULL,
            answer          TEXT NOT NULL,
            analysis        TEXT DEFAULT '',
            marks           INTEGER DEFAULT 0,
            source_file     TEXT DEFAULT '',
            simhash_val     TEXT DEFAULT '',
            difficulty      INTEGER DEFAULT 3,
            created_at      TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS papers (
            id              TEXT PRIMARY KEY,
            title           TEXT NOT NULL,
            total_score     INTEGER DEFAULT 0,
            exam_time       TEXT DEFAULT '120 分钟',
            source_file     TEXT DEFAULT '',
            params          TEXT DEFAULT '{}',
            created_at      TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS templates (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL UNIQUE,
            sections_json   TEXT DEFAULT '[]',
            paper_title     TEXT DEFAULT '',
            exam_time       TEXT DEFAULT '120 分钟',
            difficulty      TEXT DEFAULT 'medium',
            extra_requirement TEXT DEFAULT '',
            created_at      TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS prompt_templates (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL UNIQUE,
            section         TEXT NOT NULL,
            content         TEXT NOT NULL,
            created_at      TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS model_configs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL UNIQUE,
            api_key         TEXT DEFAULT '',
            base_url        TEXT DEFAULT '',
            model_name      TEXT DEFAULT '',
            is_default      INTEGER DEFAULT 0,
            created_at      TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS usage_log (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id        TEXT NOT NULL,
            action          TEXT NOT NULL,
            model           TEXT DEFAULT '',
            input_tokens    INTEGER DEFAULT 0,
            output_tokens   INTEGER DEFAULT 0,
            cost_yuan       REAL DEFAULT 0.0,
            duration_ms     INTEGER DEFAULT 0,
            created_at      TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_q_paper ON questions(paper_id);
        CREATE INDEX IF NOT EXISTS idx_q_type   ON questions(qtype);
        CREATE INDEX IF NOT EXISTS idx_q_hash   ON questions(simhash_val);
        CREATE INDEX IF NOT EXISTS idx_usage_date ON usage_log(created_at);
        """)
    return str(DB_PATH)


# === Questions ===

def save_questions(paper_id: str, section: str, qtype: str, marks: int,
                   questions_text: str, source_file: str = "") -> tuple[int, int]:
    """解析 AI 生成的题目文本，逐题存入数据库（含去重）。返回 (saved, skipped)"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    parsed = _parse_questions(questions_text, marks)
    saved = 0
    skipped = 0
    with _conn() as db:
        existing_hashes = {
            r["simhash_val"] for r in
            db.execute("SELECT DISTINCT simhash_val FROM questions WHERE simhash_val != ''").fetchall()
        }
        for q in parsed:
            content_only = q["content"][:200]
            sh = str(simhash(content_only))
            is_dup = any(hamming_distance(int(sh), int(eh)) <= 6 for eh in existing_hashes if eh)
            if is_dup:
                skipped += 1
                continue
            existing_hashes.add(sh)
            db.execute(
                "INSERT INTO questions (paper_id,section,qtype,content,answer,analysis,marks,source_file,simhash_val,created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (paper_id, section, qtype, q["content"], q["answer"],
                 q.get("analysis", ""), marks, source_file, sh, now))
            saved += 1
    return saved, skipped


def get_questions_by_paper(paper_id: str) -> list[dict]:
    with _conn() as db:
        rows = db.execute(
            "SELECT * FROM questions WHERE paper_id=? ORDER BY id", (paper_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def search_questions(qtype: str = "", keyword: str = "", limit: int = 50) -> list[dict]:
    sql = "SELECT * FROM questions WHERE 1=1"
    params = []
    if qtype:
        sql += " AND qtype=?"
        params.append(qtype)
    if keyword:
        sql += " AND (content LIKE ? OR answer LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with _conn() as db:
        rows = db.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


def compose_paper(question_ids: list[int]) -> list[dict]:
    with _conn() as db:
        rows = db.execute(
            f"SELECT * FROM questions WHERE id IN ({','.join('?' * len(question_ids))}) "
            "ORDER BY section, id",
            question_ids,
        ).fetchall()
    return [dict(r) for r in rows]


def regenerate_question(question_id: int, new_content: str, new_answer: str) -> bool:
    """替换题库中的某道题"""
    with _conn() as db:
        db.execute(
            "UPDATE questions SET content=?, answer=?, simhash_val=? WHERE id=?",
            (new_content, new_answer, simhash(new_content[:200]), question_id))
    return True


# === Papers ===

def save_paper_record(paper_id: str, title: str, total_score: int,
                      exam_time: str, source_file: str, params: dict):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn() as db:
        db.execute(
            "INSERT OR REPLACE INTO papers (id,title,total_score,exam_time,source_file,params,created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (paper_id, title, total_score, exam_time, source_file, json.dumps(params, ensure_ascii=False), now))


def list_papers(limit: int = 50) -> list[dict]:
    with _conn() as db:
        rows = db.execute(
            "SELECT * FROM papers ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_paper(paper_id: str) -> dict | None:
    with _conn() as db:
        row = db.execute("SELECT * FROM papers WHERE id=?", (paper_id,)).fetchone()
    return dict(row) if row else None


def delete_paper(paper_id: str):
    with _conn() as db:
        db.execute("DELETE FROM questions WHERE paper_id=?", (paper_id,))
        db.execute("DELETE FROM usage_log WHERE paper_id=?", (paper_id,))
        db.execute("DELETE FROM papers WHERE id=?", (paper_id,))


def get_stats() -> dict:
    with _conn() as db:
        total_papers = db.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
        total_questions = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        by_type = db.execute(
            "SELECT qtype, COUNT(*) FROM questions GROUP BY qtype"
        ).fetchall()
    return {
        "total_papers": total_papers,
        "total_questions": total_questions,
        "by_type": {r["qtype"]: r["COUNT(*)"] for r in by_type},
    }


# === Templates ===

def save_template(name: str, sections: list[dict], paper_title: str = "",
                  exam_time: str = "120 分钟", difficulty: str = "medium",
                  extra_requirement: str = ""):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn() as db:
        db.execute(
            "INSERT OR REPLACE INTO templates (name,sections_json,paper_title,exam_time,difficulty,extra_requirement,created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (name, json.dumps(sections, ensure_ascii=False), paper_title, exam_time,
             difficulty, extra_requirement, now))


def get_template(name: str) -> dict | None:
    with _conn() as db:
        row = db.execute("SELECT * FROM templates WHERE name=?", (name,)).fetchone()
    if not row:
        return None
    d = dict(row)
    d["sections"] = json.loads(d.get("sections_json", "[]"))
    return d


def list_templates() -> list[dict]:
    with _conn() as db:
        rows = db.execute("SELECT * FROM templates ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]


def delete_template(name: str):
    with _conn() as db:
        db.execute("DELETE FROM templates WHERE name=?", (name,))


# === Prompt Templates ===

def save_prompt_template(name: str, section: str, content: str):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn() as db:
        db.execute(
            "INSERT OR REPLACE INTO prompt_templates (name,section,content,created_at) "
            "VALUES (?,?,?,?)",
            (name, section, content, now))


def get_prompt_template(name: str, section: str) -> dict | None:
    with _conn() as db:
        row = db.execute(
            "SELECT * FROM prompt_templates WHERE name=? AND section=?",
            (name, section),
        ).fetchone()
    return dict(row) if row else None


def list_prompt_templates() -> list[dict]:
    with _conn() as db:
        rows = db.execute(
            "SELECT * FROM prompt_templates ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# === Model Configs ===

def save_model_config(name: str, api_key: str, base_url: str,
                      model_name: str, is_default: bool = False):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn() as db:
        if is_default:
            db.execute("UPDATE model_configs SET is_default=0")
        db.execute(
            "INSERT OR REPLACE INTO model_configs (name,api_key,base_url,model_name,is_default,created_at) "
            "VALUES (?,?,?,?,?,?)",
            (name, api_key, base_url, model_name, 1 if is_default else 0, now))


def get_default_model() -> dict | None:
    with _conn() as db:
        row = db.execute(
            "SELECT * FROM model_configs WHERE is_default=1"
        ).fetchone()
    return dict(row) if row else None


def list_model_configs() -> list[dict]:
    with _conn() as db:
        rows = db.execute(
            "SELECT * FROM model_configs ORDER BY is_default DESC, id ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def delete_model_config(name: str):
    with _conn() as db:
        db.execute("DELETE FROM model_configs WHERE name=?", (name,))


# === Usage Log ===

def log_usage(paper_id: str, action: str, model: str = "",
              input_tokens: int = 0, output_tokens: int = 0,
              cost_yuan: float = 0.0, duration_ms: int = 0):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _conn() as db:
        db.execute(
            "INSERT INTO usage_log (paper_id,action,model,input_tokens,output_tokens,cost_yuan,duration_ms,created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (paper_id, action, model, input_tokens, output_tokens, cost_yuan, duration_ms, now))


def get_usage_summary(days: int = 30) -> dict:
    since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    with _conn() as db:
        total_cost = db.execute(
            "SELECT COALESCE(SUM(cost_yuan),0) FROM usage_log WHERE created_at >= ?", (since,)
        ).fetchone()[0]
        total_input = db.execute(
            "SELECT COALESCE(SUM(input_tokens),0) FROM usage_log WHERE created_at >= ?", (since,)
        ).fetchone()[0]
        total_output = db.execute(
            "SELECT COALESCE(SUM(output_tokens),0) FROM usage_log WHERE created_at >= ?", (since,)
        ).fetchone()[0]
        count = db.execute(
            "SELECT COUNT(*) FROM usage_log WHERE created_at >= ?", (since,)
        ).fetchone()[0]
        by_model = db.execute(
            "SELECT model, COALESCE(SUM(cost_yuan),0) as cost FROM usage_log "
            "WHERE created_at >= ? GROUP BY model", (since,)
        ).fetchall()
    return {
        "total_cost": round(total_cost, 4),
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_calls": count,
        "by_model": {r["model"] or "unknown": round(r["cost"], 4) for r in by_model},
        "period_days": days,
    }


# === 解析 AI 生成的题目 ===

def _parse_questions(text: str, default_marks: int) -> list[dict]:
    blocks = re.split(r"\n(?=\d+\.\s)", text.strip())
    questions = []
    ans_keys = ["答案:", "答案：", "参考答案:", "参考答案："]
    ana_keys = ["解析:", "解析：", "评分要点:", "评分要点："]
    for block in blocks:
        block = block.strip()
        if not block:
            continue
        content = ""
        answer = ""
        analysis = ""
        in_answer = False
        in_analysis = False
        content_lines = []
        for line in block.split("\n"):
            s = line.strip()
            if not s:
                continue
            if re.match(r"^\d+\.", s):
                continue
            is_ans = any(s.startswith(k) for k in ans_keys)
            is_ana = any(s.startswith(k) for k in ana_keys)
            if is_ans:
                in_answer = True
                in_analysis = False
                answer = s.split(":", 1)[-1].strip() if ":" in s else s.split("：", 1)[-1].strip()
                continue
            if is_ana:
                in_answer = False
                in_analysis = True
                analysis = s.split(":", 1)[-1].strip() if ":" in s else s.split("：", 1)[-1].strip()
                continue
            if in_answer:
                answer += "\n" + s
            elif in_analysis:
                analysis += "\n" + s
            else:
                content_lines.append(s)
        content = "\n".join(content_lines).strip()
        if not content:
            content = block.split("\n", 1)[0].strip()
        if content:
            questions.append({
                "content": content,
                "answer": answer.strip() if answer else "",
                "analysis": analysis.strip() if analysis else "",
            })
    return questions
