"""
MeetingMind Pro — Agentic Work Intelligence Platform
Microsoft Build AI Hackathon 2026
Theme: AI at Work: Productivity & Teamwork Reimagined
"""

from flask import Flask, request, jsonify, render_template, send_file
from openai import OpenAI
from dotenv import load_dotenv
import os, json, sqlite3, datetime, io, re, logging
from collections import Counter

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
DB_PATH = "meetings.db"

@app.errorhandler(404)
def not_found(e): return jsonify({"error": "Route not found"}), 404
@app.errorhandler(500)
def server_error(e): return jsonify({"error": str(e)}), 500

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = "llama-3.3-70b-versatile"
if not GROQ_API_KEY: logger.warning("⚠️  GROQ_API_KEY missing!")
else: logger.info(f"✅ Groq ready → {GROQ_MODEL}")

client = OpenAI(api_key=GROQ_API_KEY or "x", base_url="https://api.groq.com/openai/v1")

# ── Database ───────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, transcript TEXT NOT NULL,
        result TEXT NOT NULL, created_at TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS task_status (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        meeting_id INTEGER NOT NULL, task_index INTEGER NOT NULL,
        completed INTEGER DEFAULT 0,
        UNIQUE(meeting_id, task_index))""")
    conn.commit(); conn.close()
    logger.info("DB ready.")

init_db()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ── Effectiveness Score (Python-calculated, always accurate) ───────────────────
def calc_score(result):
    s = 0
    decisions = result.get("decisions", [])
    items     = result.get("action_items", [])
    steps     = result.get("next_steps", [])
    speakers  = result.get("speakers", [])
    wc        = result.get("word_count", 0)
    sentiment = result.get("sentiment", {}).get("overall", "Neutral")

    if len(decisions) >= 2: s += 25
    elif len(decisions) == 1: s += 12

    owned    = [a for a in items if a.get("owner","").upper() not in ("","TBD","TEAM","N/A")]
    deadlined= [a for a in items if a.get("deadline","").upper() not in ("","TBD","N/A")]
    if owned and deadlined: s += 25
    elif owned: s += 14
    elif items: s += 7

    if len(steps) >= 2: s += 20
    elif len(steps) == 1: s += 10

    if len(speakers) >= 3 and wc > 150: s += 15
    elif len(speakers) >= 2 and wc > 80: s += 10
    elif wc > 50: s += 5

    if sentiment == "Positive": s += 15
    elif sentiment == "Neutral": s += 7

    s = min(s, 100)
    grade = "Excellent" if s >= 85 else "Good" if s >= 65 else "Average" if s >= 40 else "Poor"
    return s, grade

# ── AI Meeting Coach (rule-based, instant, no API call needed) ─────────────────
def generate_coaching(result):
    tips = []
    items    = result.get("action_items", [])
    speakers = result.get("speakers", [])
    score    = result.get("effectiveness_score", 0)
    sentiment= result.get("sentiment", {}).get("overall", "Neutral")

    if not result.get("decisions"):
        tips.append({"icon":"🔷","msg":"No decisions recorded. End each agenda item with a clear decision to improve outcomes.","type":"warn"})
    if not result.get("next_steps"):
        tips.append({"icon":"🚀","msg":"No next steps defined. Always close meetings with a clear follow-up date and owner.","type":"warn"})

    no_owner    = [a for a in items if a.get("owner","").upper() in ("","TBD","TEAM","N/A")]
    no_deadline = [a for a in items if a.get("deadline","").upper() in ("","TBD","N/A")]
    if no_owner:
        tips.append({"icon":"👤","msg":f"{len(no_owner)} action item(s) have no assigned owner. Unowned tasks rarely get done.","type":"warn"})
    if no_deadline:
        tips.append({"icon":"📅","msg":f"{len(no_deadline)} task(s) have no deadline. Add dates to create accountability.","type":"warn"})
    if len(speakers) <= 1:
        tips.append({"icon":"👥","msg":"Only one speaker detected. Encourage team participation for richer outcomes.","type":"warn"})
    if sentiment == "Negative":
        tips.append({"icon":"😟","msg":"Negative tone detected. Address team concerns before the next session.","type":"crit"})
    if score >= 85:
        tips.append({"icon":"🏆","msg":"Excellent meeting! Clear decisions, assigned tasks, and strong participation. Well done!","type":"good"})
    elif score >= 65:
        tips.append({"icon":"👍","msg":"Good meeting structure. Minor improvements to deadlines and decisions could push this to excellent.","type":"good"})

    return tips[:4] if tips else [{"icon":"✅","msg":"Meeting structure looks solid overall.","type":"good"}]

# ── Cross-Meeting Pattern Detector ─────────────────────────────────────────────
def detect_patterns():
    conn = get_db()
    rows = conn.execute("SELECT result FROM meetings ORDER BY id DESC LIMIT 20").fetchall()
    conn.close()
    topic_counter = Counter()
    blocker_counter = Counter()
    for row in rows:
        r = json.loads(row["result"])
        for t in r.get("key_topics", []): topic_counter[t.lower().strip()] += 1
        for s in r.get("summary", []):
            for kw in ["delay","blocked","issue","problem","waiting","stuck","concern","risk","overdue","missing"]:
                if kw in s.lower(): blocker_counter[kw] += 1
    recurring_topics   = [(t,c) for t,c in topic_counter.items() if c >= 2]
    recurring_topics.sort(key=lambda x:-x[1])
    top_blockers = [(b,c) for b,c in blocker_counter.most_common(3) if c >= 2]
    return recurring_topics[:5], top_blockers

# ── Prompt ─────────────────────────────────────────────────────────────────────
PROMPT = """You are MeetingMind Pro, an expert AI meeting analyst.
Analyse the transcript and return ONLY valid JSON:
{
  "title": "Short meeting title (max 6 words)",
  "summary": ["insight 1","insight 2","insight 3","insight 4"],
  "action_items": [{"task":"desc","owner":"name","deadline":"date or TBD","priority":"High|Medium|Low"}],
  "decisions": ["decision 1","decision 2"],
  "next_steps": ["step 1","step 2","step 3"],
  "sentiment": {"overall":"Positive|Neutral|Negative","note":"one-line tone observation"},
  "speakers": ["Name1","Name2"],
  "key_topics": ["topic1","topic2","topic3"]
}
Return ONLY valid JSON. No markdown, no backticks, no extra text."""

# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route("/")
def index(): return render_template("index.html")

@app.route("/ping")
def ping(): return jsonify({"status":"ok","groq":bool(GROQ_API_KEY),"model":GROQ_MODEL})

@app.route("/summarize", methods=["POST"])
def summarize():
    if not GROQ_API_KEY: return jsonify({"error":"GROQ_API_KEY not set in .env"}), 500
    data       = request.get_json(silent=True) or {}
    transcript = data.get("transcript","").strip()
    if not transcript: return jsonify({"error":"No transcript provided."}), 400
    if len(transcript) < 50: return jsonify({"error":"Transcript too short."}), 400

    raw = ""
    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role":"system","content":PROMPT},
                      {"role":"user","content":f"Transcript:\n\n{transcript}"}],
            max_tokens=1500, temperature=0.2)
        raw = re.sub(r"```(?:json)?","",resp.choices[0].message.content.strip()).strip().rstrip("`").strip()
        result = json.loads(raw)
        result["word_count"] = len(transcript.split())
        score, grade = calc_score(result)
        result["effectiveness_score"] = score
        result["effectiveness_grade"] = grade
        result["coaching"]            = generate_coaching(result)
        topics, blockers              = detect_patterns()
        result["recurring_topics"]    = topics
        result["recurring_blockers"]  = blockers

        conn = get_db()
        cur  = conn.execute(
            "INSERT INTO meetings (title,transcript,result,created_at) VALUES (?,?,?,?)",
            (result.get("title","Untitled"), transcript,
             json.dumps(result), datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
        result["id"] = cur.lastrowid
        conn.commit(); conn.close()
        logger.info(f"Saved #{result['id']} score={score} grade={grade}")
        return jsonify(result)
    except json.JSONDecodeError as e:
        return jsonify({"error":"Parse error. Try again."}), 500
    except Exception as e:
        logger.error(str(e)); return jsonify({"error":str(e)}), 500

@app.route("/history")
def get_history():
    conn = get_db()
    rows = conn.execute("SELECT id,title,created_at,result FROM meetings ORDER BY id DESC LIMIT 30").fetchall()
    conn.close()
    out = []
    for r in rows:
        res = json.loads(r["result"])
        out.append({"id":r["id"],"title":r["title"],"created_at":r["created_at"],
                    "score":res.get("effectiveness_score",0),"grade":res.get("effectiveness_grade","?")})
    return jsonify(out)

@app.route("/history/<int:mid>")
def get_meeting(mid):
    conn = get_db()
    row  = conn.execute("SELECT * FROM meetings WHERE id=?",(mid,)).fetchone()
    conn.close()
    if not row: return jsonify({"error":"Not found"}), 404
    result = json.loads(row["result"])
    result["id"] = row["id"]; result["created_at"] = row["created_at"]
    if "coaching" not in result: result["coaching"] = generate_coaching(result)
    topics, blockers = detect_patterns()
    result["recurring_topics"]   = topics
    result["recurring_blockers"] = blockers
    return jsonify(result)

# ── Analytics ──────────────────────────────────────────────────────────────────
@app.route("/analytics")
def analytics():
    conn = get_db()
    rows = conn.execute("SELECT id,result,created_at FROM meetings ORDER BY id ASC").fetchall()
    conn.close()
    scores, grades, weekly = [], [], {}
    for row in rows:
        r     = json.loads(row["result"])
        sc    = r.get("effectiveness_score",0)
        gr    = r.get("effectiveness_grade","?")
        date  = row["created_at"][:10]
        week  = row["created_at"][:7]
        scores.append({"id":row["id"],"score":sc,"grade":gr,"date":date})
        grades.append(gr)
        weekly[week] = weekly.get(week,0) + 1

    avg  = round(sum(x["score"] for x in scores)/len(scores),1) if scores else 0
    dist = Counter(grades)
    topics, blockers = detect_patterns()

    # task completion
    conn2 = get_db()
    all_meetings = conn2.execute("SELECT result FROM meetings").fetchall()
    conn2.close()
    total_tasks = completed_tasks = 0
    for m in all_meetings:
        r = json.loads(m["result"])
        total_tasks += len(r.get("action_items",[]))
    conn3 = get_db()
    done = conn3.execute("SELECT COUNT(*) as c FROM task_status WHERE completed=1").fetchone()
    conn3.close()
    completed_tasks = done["c"] if done else 0

    return jsonify({
        "total": len(scores),
        "avg_score": avg,
        "trend": scores[-10:],
        "grade_dist": dict(dist),
        "weekly": weekly,
        "top_topics": topics[:5],
        "blockers": blockers,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate": round(completed_tasks/total_tasks*100,1) if total_tasks else 0
    })

# ── All Tasks (across all meetings) ───────────────────────────────────────────
@app.route("/tasks")
def get_all_tasks():
    conn = get_db()
    rows = conn.execute("SELECT id,title,result,created_at FROM meetings ORDER BY id DESC").fetchall()
    statuses = {(r["meeting_id"],r["task_index"]):r["completed"]
                for r in conn.execute("SELECT meeting_id,task_index,completed FROM task_status").fetchall()}
    conn.close()
    tasks = []
    for row in rows:
        r = json.loads(row["result"])
        for i, t in enumerate(r.get("action_items",[])):
            tasks.append({
                "meeting_id": row["id"], "meeting_title": row["title"],
                "meeting_date": row["created_at"], "task_index": i,
                "task": t.get("task",""), "owner": t.get("owner",""),
                "deadline": t.get("deadline",""), "priority": t.get("priority","Medium"),
                "completed": statuses.get((row["id"],i),0)
            })
    return jsonify(tasks)

@app.route("/tasks/toggle", methods=["POST"])
def toggle_task():
    d   = request.get_json(silent=True) or {}
    mid = d.get("meeting_id"); idx = d.get("task_index"); done = d.get("completed",0)
    conn = get_db()
    conn.execute("""INSERT INTO task_status (meeting_id,task_index,completed) VALUES (?,?,?)
        ON CONFLICT(meeting_id,task_index) DO UPDATE SET completed=excluded.completed""",
        (mid,idx,done))
    conn.commit(); conn.close()
    return jsonify({"success":True})

# ── Export ─────────────────────────────────────────────────────────────────────
@app.route("/export/<int:mid>")
def export_meeting(mid):
    conn = get_db()
    row  = conn.execute("SELECT * FROM meetings WHERE id=?",(mid,)).fetchone()
    conn.close()
    if not row: return jsonify({"error":"Not found"}), 404
    r   = json.loads(row["result"])
    sep = "="*60
    lines = [
        "MEETINGMIND PRO — AI MEETING SUMMARY",
        f"Title : {row['title']}",f"Date  : {row['created_at']}",
        f"Score : {r.get('effectiveness_score','?')}/100 ({r.get('effectiveness_grade','?')})",
        sep,"",
        "SUMMARY",*[f"  • {s}" for s in r.get("summary",[])], "",
        "ACTION ITEMS",
        *[f"  [{a.get('priority','?')}] {a['task']} → {a['owner']} | {a['deadline']}"
          for a in r.get("action_items",[])], "",
        "KEY DECISIONS",*[f"  • {d}" for d in r.get("decisions",[])], "",
        "NEXT STEPS",*[f"  {i+1}. {s}" for i,s in enumerate(r.get("next_steps",[]))], "",
        "AI COACHING TIPS",
        *[f"  {c['icon']} {c['msg']}" for c in r.get("coaching",[])], "",
        sep,
        f"Sentiment   : {r.get('sentiment',{}).get('overall','N/A')}",
        f"Speakers    : {', '.join(r.get('speakers',[]))}",
        f"Topics      : {', '.join(r.get('key_topics',[]))}",
        f"Word Count  : {r.get('word_count','N/A')}",
    ]
    buf = io.BytesIO("\n".join(lines).encode("utf-8"))
    buf.seek(0)
    return send_file(buf,mimetype="text/plain",as_attachment=True,
                     download_name=f"meetingmind_{mid}.txt")

@app.route("/delete/<int:mid>", methods=["DELETE"])
def delete_meeting(mid):
    conn = get_db()
    conn.execute("DELETE FROM meetings WHERE id=?",(mid,))
    conn.execute("DELETE FROM task_status WHERE meeting_id=?",(mid,))
    conn.commit(); conn.close()
    return jsonify({"success":True})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True, use_reloader=False)