import json
import os
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from dotenv import load_dotenv

from lunely.ai.gemini import GeminiAI
from lunely.database.postgre import PostgreSQL
from lunely.http.request import HTTPRequest
from lunely.http.response import ForbiddenResponse, FoundResponse, HTMLResponse, HTTPResponse, JSONResponse, UnauthorizedResponse
from lunely.http.server import HTTPServer


load_dotenv()

server = HTTPServer(
    server_name="Productivity"
)

db_url = os.getenv("DATABASE_URL")

if not db_url:
    raise RuntimeError("DATABASE_URL belum diatur")

postgre = PostgreSQL(db_url)

conn = postgre.conn

with conn.cursor() as cur:
    
    cur.execute(
    """
    CREATE TABLE IF NOT EXISTS productivity_users
    (
        id SERIAL PRIMARY KEY,
        username TEXT UNIQUE NOT NULL
    )
    """
    )
    cur.execute(
    """
    CREATE TABLE IF NOT EXISTS productivity
    (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL
            REFERENCES productivity_users
            ON DELETE CASCADE,
        request TEXT NOT NULL,
        response TEXT NOT NULL
    )
    """
    )
    cur.execute(
        """
        ALTER TABLE productivity
        ADD COLUMN IF NOT EXISTS amount NUMERIC(12, 2) NOT NULL DEFAULT 0
        """
    )
    cur.execute(
        """
        ALTER TABLE productivity
        ADD COLUMN IF NOT EXISTS expense_date DATE NOT NULL DEFAULT CURRENT_DATE
        """
    )
conn.commit()

current_path = Path(__file__).parent

gemini_api = os.getenv("GEMINI_API_KEY")
gemini_ai = None
if gemini_api:
    gemini_ai = GeminiAI(
        api=gemini_api,
        model="gemini-3.5-flash"
    )


def get_user_id(username: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO productivity_users (username)
            VALUES (%s)
            ON CONFLICT (username) DO UPDATE
                SET username = EXCLUDED.username
            RETURNING id
            """,
            (username,)
        )
        user_id = cur.fetchone()[0]
    conn.commit()
    return user_id


def recv_file(*, path: str | None = None, file_name: str|None = None) -> HTTPResponse:
    if not path:
        path = str(current_path)
        
    if file_name: 
        path = path + "/" + file_name
    with open(path, "r") as f:
        file = f.read()
    return HTMLResponse(body=file)

def auth(request: HTTPRequest) -> HTTPResponse:
    session = server.get_session_manager().extract_session(request)
    if not session or not session.get_username():
        return FoundResponse(
            "/page/login"
        )
    
    return recv_file(file_name="index.html")

def index(request: HTTPRequest) -> HTTPResponse:
    with open(current_path / "index.html", "r") as f:
        file = f.read()
        
    print("lewat")
    return HTMLResponse(body=file)

def auth_login(request: HTTPRequest) -> HTTPResponse:
    session = server.get_session_manager().extract_session(request)
    if not session:
        return UnauthorizedResponse()
    
    body = json.loads(request.get_body().decode())
    
    username = str(body.get("username", "")).strip()
    
    if not username:
        return ForbiddenResponse()
    
    get_user_id(username)
    session.set_username(username)
    return FoundResponse("/page/home")

def api_productivity_post(request: HTTPRequest) -> HTTPResponse:
    session = server.get_session_manager().extract_session(request)
    if not session or not session.get_username():
        return UnauthorizedResponse()

    try:
        body = json.loads(request.get_body().decode())
        description = str(body.get("description", "")).strip()
        amount = Decimal(str(body.get("amount", "0")))
        expense_date = str(body.get("date", "")).strip()
        prompt = str(body.get("prompt", "")).strip()
        date.fromisoformat(expense_date)
    except (UnicodeDecodeError, json.JSONDecodeError, InvalidOperation, ValueError):
        return JSONResponse(
            status="400",
            body=json.dumps({"error": "Data pengeluaran tidak valid"})
        )

    if not description or not expense_date or amount < 0:
        return JSONResponse(
            status="400",
            body=json.dumps({"error": "Deskripsi, tanggal, dan nominal wajib diisi"})
        )

    if not prompt:
        prompt = (
            "Saya baru mencatat pengeluaran berikut. Berikan komentar singkat dan "
            "saran sederhana untuk mengelola keuangan saya.\n"
            f"Deskripsi: {description}\n"
            f"Nominal: Rp{amount}\n"
            f"Tanggal: {expense_date}"
        )

    ai_response = "AI belum diaktifkan. Tambahkan GEMINI_API_KEY ke file .env."
    if gemini_ai:
        try:
            ai_response = gemini_ai.generate_prompt(prompt)
        except Exception:
            ai_response = "Pengeluaran tersimpan, tetapi AI gagal memberikan respons."

    user_id = get_user_id(session.get_username())
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO productivity (user_id, request, response, amount, expense_date)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (user_id, description, ai_response, amount, expense_date)
        )
        expense_id = cur.fetchone()[0]
    conn.commit()

    return JSONResponse(
        body=json.dumps(
            {
                "id": expense_id,
                "description": description,
                "amount": str(amount),
                "date": expense_date,
                "ai": ai_response
            }
        )
    )

server.get_router().get("/", auth)
server.get_router().get("/path", index)
server.get_router().post("/auth/login", auth_login)
server.get_router().post("/api/productivity", api_productivity_post)
server.get_router().get("/page/home", auth)
server.get_router().get("/page/login", lambda request: recv_file(file_name="login.html"))
server.start()
