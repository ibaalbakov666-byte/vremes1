import sqlite3
import datetime
from typing import Optional, List, Any

DB_NAME = "tracker.db"

def get_connection():
    """Подключение к базе данных."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализация БД из файла schema.sql"""
    try:
        with open('schema.sql', 'r', encoding='utf-8') as f:
            sql_script = f.read()
        
        conn = get_connection()
        conn.executescript(sql_script)
        conn.commit()
        conn.close()
        print("✅ База данных успешно инициализирована!")
    except Exception as e:
        print(f"❌ Ошибка инициализации БД: {e}")
        exit()

def add_user(user_id: int, username: str):
    """Добавляет пользователя, если его нет."""
    conn = get_connection()
    try:
        conn.execute("INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)", (user_id, username))
        conn.commit()
    finally:
        conn.close()

def save_daily_log(user_id: int, mood: int, work_hours: float, sleep_hours: float, comment: Optional[str] = None):
    """Сохраняет данные за день."""
    conn = get_connection()
    today = datetime.date.today().isoformat()
    
    try:
        cursor = conn.execute("SELECT id FROM daily_logs WHERE user_id = ? AND log_date = ?", (user_id, today))
        exists = cursor.fetchone()

        if exists:
            conn.execute("""
                UPDATE daily_logs 
                SET mood = ?, work_hours = ?, sleep_hours = ?, comment = ? 
                WHERE user_id = ? AND log_date = ?
            """, (mood, work_hours, sleep_hours, comment, user_id, today))
        else:
            conn.execute("""
                INSERT INTO daily_logs (user_id, log_date, mood, work_hours, sleep_hours, comment)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, today, mood, work_hours, sleep_hours, comment))
        
        conn.commit()
    finally:
        conn.close()

def get_stats_week(user_id: int) -> List[Any]:
    """Получает данные за последние 7 дней."""
    conn = get_connection()
    try:
        query = "SELECT * FROM daily_logs WHERE user_id = ? ORDER BY log_date DESC LIMIT 7"
        rows = conn.execute(query, (user_id,)).fetchall()
        return rows
    finally:
        conn.close()

def get_all_logs(user_id: int) -> List[Any]:
    """Получает все записи пользователя."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM daily_logs WHERE user_id = ? ORDER BY log_date", (user_id,)).fetchall()
        return rows
    finally:
        conn.close()

def clear_user_data(user_id: int):
    """Удаляет все записи пользователя."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM daily_logs WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()