"""
Database module for Tabel IT-Academy MVP
Handles SQLite database initialization, schema, and basic operations
"""
import sqlite3
import hashlib
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
import calendar


def get_db_connection():
    """Get SQLite database connection"""
    conn = sqlite3.connect('tabel.db', check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database schema and create test data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # Create groups table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            mentor_user_id INTEGER NOT NULL,
            schedule_time TEXT NOT NULL,
            days_of_week TEXT NOT NULL,
            duration_months INTEGER NOT NULL,
            start_month TEXT NOT NULL,
            FOREIGN KEY (mentor_user_id) REFERENCES users(id)
        )
    ''')
    
    # Create subjects table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    ''')
    
    # Create group_students table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS group_students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            student_user_id INTEGER NOT NULL,
            FOREIGN KEY (group_id) REFERENCES groups(id),
            FOREIGN KEY (student_user_id) REFERENCES users(id),
            UNIQUE(group_id, student_user_id)
        )
    ''')
    
    # Create parents table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            parent_user_id INTEGER NOT NULL,
            whatsapp TEXT NOT NULL,
            student_user_id INTEGER NOT NULL,
            FOREIGN KEY (parent_user_id) REFERENCES users(id),
            FOREIGN KEY (student_user_id) REFERENCES users(id)
        )
    ''')
    
    # Create month_sheets table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS month_sheets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            student_user_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL,
            period_yyyymm TEXT NOT NULL,
            present INTEGER DEFAULT 0,
            absent INTEGER DEFAULT 0,
            late INTEGER DEFAULT 0,
            avg_score REAL DEFAULT 0,
            exam_score REAL DEFAULT 0,
            total_score REAL DEFAULT 0,
            comment TEXT,
            is_closed INTEGER DEFAULT 0,
            FOREIGN KEY (group_id) REFERENCES groups(id),
            FOREIGN KEY (student_user_id) REFERENCES users(id),
            FOREIGN KEY (subject_id) REFERENCES subjects(id),
            UNIQUE(group_id, student_user_id, subject_id, period_yyyymm)
        )
    ''')
    
    # Create daily_scores table for daily attendance and grades
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS daily_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month_sheet_id INTEGER NOT NULL,
            day INTEGER NOT NULL,
            score TEXT,
            status TEXT,
            FOREIGN KEY (month_sheet_id) REFERENCES month_sheets(id),
            UNIQUE(month_sheet_id, day)
        )
    ''')
    
    # Create settings table for Dify config
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    
    conn.commit()
    
    # Check if test data already exists
    cursor.execute('SELECT COUNT(*) FROM users')
    if cursor.fetchone()[0] == 0:
        create_test_data(cursor, conn)
    
    conn.close()


def create_test_data(cursor, conn):
    """Create initial test data"""
    # Create subjects
    cursor.execute("INSERT OR IGNORE INTO subjects (name) VALUES ('AI')")
    cursor.execute("INSERT OR IGNORE INTO subjects (name) VALUES ('English')")
    conn.commit()
    
    # Get subject IDs
    cursor.execute("SELECT id FROM subjects WHERE name = 'AI'")
    ai_subject_id = cursor.fetchone()[0]
    cursor.execute("SELECT id FROM subjects WHERE name = 'English'")
    english_subject_id = cursor.fetchone()[0]
    
    # Create users
    users_data = [
        ('admin', 'admin', 'Admin'),
        ('mentor1', 'mentor1', 'Mentor'),
        ('student1', 'student1', 'Student'),
        ('parent1', 'parent1', 'Parent'),
    ]
    
    user_ids = {}
    for username, password, role in users_data:
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password, role)
        )
        user_id = cursor.lastrowid
        user_ids[username] = user_id
    
    conn.commit()
    
    # Create group
    current_month = datetime.now().strftime('%Y-%m')
    cursor.execute('''
        INSERT INTO groups (code, mentor_user_id, schedule_time, days_of_week, duration_months, start_month)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', ('AI-1', user_ids['mentor1'], '14:00-16:00', 'Tue/Thu/Sun', 15, current_month))
    group_id = cursor.lastrowid
    
    # Add student to group
    cursor.execute('''
        INSERT INTO group_students (group_id, student_user_id)
        VALUES (?, ?)
    ''', (group_id, user_ids['student1']))
    
    # Add parent
    cursor.execute('''
        INSERT INTO parents (parent_user_id, whatsapp, student_user_id)
        VALUES (?, ?, ?)
    ''', (user_ids['parent1'], '+996700000000', user_ids['student1']))
    
    conn.commit()
    
    # Create month sheets for 15 months
    periods = generate_periods(current_month, 15)
    for period in periods:
        # Create sheets for AI
        cursor.execute('''
            INSERT INTO month_sheets 
            (group_id, student_user_id, subject_id, period_yyyymm, present, absent, late, avg_score, exam_score, total_score, comment, is_closed)
            VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, 0, '', 0)
        ''', (group_id, user_ids['student1'], ai_subject_id, period))
        
        # Create sheets for English
        cursor.execute('''
            INSERT INTO month_sheets 
            (group_id, student_user_id, subject_id, period_yyyymm, present, absent, late, avg_score, exam_score, total_score, comment, is_closed)
            VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, 0, '', 0)
        ''', (group_id, user_ids['student1'], english_subject_id, period))
    
    conn.commit()


def generate_periods(start_month: str, count: int) -> List[str]:
    """Generate list of YYYY-MM periods starting from start_month"""
    periods = []
    year, month = map(int, start_month.split('-'))
    
    for i in range(count):
        periods.append(f"{year:04d}-{month:02d}")
        month += 1
        if month > 12:
            month = 1
            year += 1
    
    return periods


def hash_password(password: str) -> str:
    """Simple password hashing (for MVP)"""
    return hashlib.sha256(password.encode()).hexdigest()


def verify_user(username: str, password: str) -> Optional[Dict]:
    """Verify user credentials and return user data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT id, username, role FROM users WHERE username = ? AND password = ?",
        (username, password)
    )
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {'id': row[0], 'username': row[1], 'role': row[2]}
    return None


def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Get user by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, username, role FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {'id': row[0], 'username': row[1], 'role': row[2]}
    return None


def get_all_subjects() -> List[Dict]:
    """Get all subjects"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, name FROM subjects ORDER BY name")
    rows = cursor.fetchall()
    conn.close()
    
    return [{'id': row[0], 'name': row[1]} for row in rows]


def get_all_users(role: Optional[str] = None) -> List[Dict]:
    """Get all users, optionally filtered by role"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if role:
        cursor.execute("SELECT id, username, role FROM users WHERE role = ?", (role,))
    else:
        cursor.execute("SELECT id, username, role FROM users")
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{'id': row[0], 'username': row[1], 'role': row[2]} for row in rows]


def create_group(code: str, mentor_user_id: int, schedule_time: str, 
                 days_of_week: str, duration_months: int) -> int:
    """Create a new group and generate month sheets"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    current_month = datetime.now().strftime('%Y-%m')
    
    cursor.execute('''
        INSERT INTO groups (code, mentor_user_id, schedule_time, days_of_week, duration_months, start_month)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (code, mentor_user_id, schedule_time, days_of_week, duration_months, current_month))
    
    group_id = cursor.lastrowid
    
    # Get all subjects
    cursor.execute("SELECT id FROM subjects")
    subject_ids = [row[0] for row in cursor.fetchall()]
    
    # Get students in group (initially empty, but we'll create sheets for future students)
    # For now, we'll create sheets when students are added
    
    conn.commit()
    conn.close()
    
    return group_id


def add_student_to_group(group_id: int, student_user_id: int):
    """Add student to group and create month sheets for all periods"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Add student to group
    cursor.execute('''
        INSERT OR IGNORE INTO group_students (group_id, student_user_id)
        VALUES (?, ?)
    ''', (group_id, student_user_id))
    
    # Get group info
    cursor.execute("SELECT duration_months, start_month FROM groups WHERE id = ?", (group_id,))
    group = cursor.fetchone()
    if not group:
        conn.close()
        return
    
    duration_months, start_month = group
    periods = generate_periods(start_month, duration_months)
    
    # Get all subjects
    cursor.execute("SELECT id FROM subjects")
    subject_ids = [row[0] for row in cursor.fetchall()]
    
    # Create month sheets for all periods and subjects
    for period in periods:
        for subject_id in subject_ids:
            cursor.execute('''
                INSERT OR IGNORE INTO month_sheets 
                (group_id, student_user_id, subject_id, period_yyyymm, present, absent, late, avg_score, exam_score, total_score, comment, is_closed)
                VALUES (?, ?, ?, ?, 0, 0, 0, 0, 0, 0, '', 0)
            ''', (group_id, student_user_id, subject_id, period))
    
    conn.commit()
    conn.close()


def get_mentor_groups(mentor_user_id: int) -> List[Dict]:
    """Get all groups for a mentor"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT id, code, schedule_time, days_of_week, duration_months, start_month
        FROM groups WHERE mentor_user_id = ?
    ''', (mentor_user_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{
        'id': row[0],
        'code': row[1],
        'schedule_time': row[2],
        'days_of_week': row[3],
        'duration_months': row[4],
        'start_month': row[5]
    } for row in rows]


def get_group_students(group_id: int) -> List[Dict]:
    """Get all students in a group"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT u.id, u.username
        FROM users u
        JOIN group_students gs ON u.id = gs.student_user_id
        WHERE gs.group_id = ?
    ''', (group_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{'id': row[0], 'username': row[1]} for row in rows]


def get_group_periods(group_id: int) -> List[str]:
    """Get all periods for a group"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT duration_months, start_month FROM groups WHERE id = ?", (group_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        duration_months, start_month = row
        return generate_periods(start_month, duration_months)
    return []


def get_month_sheets(group_id: int, period: str) -> List[Dict]:
    """Get all month sheets for a group and period"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT ms.id, ms.student_user_id, u.username as student_name, ms.subject_id, s.name as subject_name,
               ms.present, ms.absent, ms.late, ms.avg_score, ms.exam_score, ms.total_score, ms.comment, ms.is_closed
        FROM month_sheets ms
        JOIN users u ON ms.student_user_id = u.id
        JOIN subjects s ON ms.subject_id = s.id
        WHERE ms.group_id = ? AND ms.period_yyyymm = ?
        ORDER BY u.username, s.name
    ''', (group_id, period))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{
        'id': row[0],
        'student_user_id': row[1],
        'student_name': row[2],
        'subject_id': row[3],
        'subject_name': row[4],
        'present': row[5],
        'absent': row[6],
        'late': row[7],
        'avg_score': row[8],
        'exam_score': row[9],
        'total_score': row[10],
        'comment': row[11] or '',
        'is_closed': bool(row[12])
    } for row in rows]


def update_month_sheet(sheet_id: int, present: int, absent: int, late: int,
                       avg_score: float, exam_score: float, comment: str):
    """Update month sheet data"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Calculate total_score: 0.6*avg + 0.4*exam
    total_score = 0.6 * avg_score + 0.4 * exam_score
    
    cursor.execute('''
        UPDATE month_sheets
        SET present = ?, absent = ?, late = ?, avg_score = ?, exam_score = ?, total_score = ?, comment = ?
        WHERE id = ?
    ''', (present, absent, late, avg_score, exam_score, total_score, comment, sheet_id))
    
    conn.commit()
    conn.close()


def close_month(group_id: int, period: str):
    """Close a month for a group (make it read-only for mentor)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE month_sheets
        SET is_closed = 1
        WHERE group_id = ? AND period_yyyymm = ?
    ''', (group_id, period))
    
    conn.commit()
    conn.close()


def get_student_groups(student_user_id: int) -> List[Dict]:
    """Get all groups for a student"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT g.id, g.code, g.schedule_time, g.days_of_week
        FROM groups g
        JOIN group_students gs ON g.id = gs.group_id
        WHERE gs.student_user_id = ?
    ''', (student_user_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{
        'id': row[0],
        'code': row[1],
        'schedule_time': row[2],
        'days_of_week': row[3]
    } for row in rows]


def get_student_subject_data(student_user_id: int, subject_name: str, period: str) -> Optional[Dict]:
    """Get student's data for a specific subject and period"""
    return get_student_tabel_data(student_user_id, subject_name, period)


def get_student_periods(student_user_id: int) -> List[str]:
    """Get all periods for a student"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT DISTINCT ms.period_yyyymm
        FROM month_sheets ms
        JOIN group_students gs ON ms.group_id = gs.group_id AND ms.student_user_id = gs.student_user_id
        WHERE ms.student_user_id = ?
        ORDER BY ms.period_yyyymm
    ''', (student_user_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [row[0] for row in rows]


def get_parent_students(parent_user_id: int) -> List[Dict]:
    """Get all students for a parent"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT u.id, u.username
        FROM users u
        JOIN parents p ON u.id = p.student_user_id
        WHERE p.parent_user_id = ?
    ''', (parent_user_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{'id': row[0], 'username': row[1]} for row in rows]


def get_parent_whatsapp(parent_user_id: int, student_user_id: int) -> Optional[str]:
    """Get WhatsApp number for parent-student relationship"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT whatsapp FROM parents
        WHERE parent_user_id = ? AND student_user_id = ?
    ''', (parent_user_id, student_user_id))
    
    row = cursor.fetchone()
    conn.close()
    
    return row[0] if row else None


def get_all_groups() -> List[Dict]:
    """Get all groups (for admin)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT g.id, g.code, u.username as mentor_name, g.schedule_time, g.days_of_week, g.duration_months, g.start_month
        FROM groups g
        JOIN users u ON g.mentor_user_id = u.id
    ''')
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{
        'id': row[0],
        'code': row[1],
        'mentor_name': row[2],
        'schedule_time': row[3],
        'days_of_week': row[4],
        'duration_months': row[5],
        'start_month': row[6]
    } for row in rows]


def add_parent(parent_user_id: int, student_user_id: int, whatsapp: str):
    """Add parent relationship"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO parents (parent_user_id, whatsapp, student_user_id)
        VALUES (?, ?, ?)
    ''', (parent_user_id, student_user_id, whatsapp))
    
    conn.commit()
    conn.close()


def get_all_parents() -> List[Dict]:
    """Get all parent relationships (for admin)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT p.id, pu.username as parent_name, su.username as student_name, p.whatsapp
        FROM parents p
        JOIN users pu ON p.parent_user_id = pu.id
        JOIN users su ON p.student_user_id = su.id
    ''')
    
    rows = cursor.fetchall()
    conn.close()
    
    return [{
        'id': row[0],
        'parent_name': row[1],
        'student_name': row[2],
        'whatsapp': row[3]
    } for row in rows]


def get_setting(key: str) -> Optional[str]:
    """Get setting value"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    
    return row[0] if row else None


def set_setting(key: str, value: str):
    """Set setting value"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)
    ''', (key, value))
    
    conn.commit()
    conn.close()


def create_user(username: str, password: str, role: str) -> int:
    """Create a new user"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO users (username, password, role)
        VALUES (?, ?, ?)
    ''', (username, password, role))
    
    user_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return user_id


def get_exam_window(period: str) -> Tuple[str, str]:
    """Get exam window dates (last 2 days of month)"""
    year, month = map(int, period.split('-'))
    last_day = calendar.monthrange(year, month)[1]
    exam_start = f"{year:04d}-{month:02d}-{last_day-1:02d}"
    exam_end = f"{year:04d}-{month:02d}-{last_day:02d}"
    return exam_start, exam_end


def get_month_days(period: str) -> List[int]:
    """Get all days of the month"""
    year, month = map(int, period.split('-'))
    last_day = calendar.monthrange(year, month)[1]
    return list(range(1, last_day + 1))


def get_daily_scores(month_sheet_id: int) -> Dict[int, Dict]:
    """Get daily scores for a month sheet"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT day, score, status
        FROM daily_scores
        WHERE month_sheet_id = ?
    ''', (month_sheet_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return {row[0]: {'score': row[1], 'status': row[2]} for row in rows}


def calculate_attendance_stats(month_sheet_id: int) -> Dict:
    """Calculate attendance and score statistics from daily scores"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT day, score, status
        FROM daily_scores
        WHERE month_sheet_id = ?
        ORDER BY day
    ''', (month_sheet_id,))
    
    rows = cursor.fetchall()
    conn.close()
    
    present = 0
    absent = 0
    late = 0
    scores = []
    
    for row in rows:
        day, score, status = row
        
        if score:
            # If there's a score, it means student was present
            present += 1
            try:
                score_val = float(score)
                scores.append(score_val)
            except:
                pass
        elif status:
            status_upper = status.upper()
            if status_upper in ['H', 'ABSENT', 'Н']:
                absent += 1
            elif status_upper in ['L', 'LATE', 'О']:
                late += 1
                present += 1  # Late still counts as present
            elif status_upper in ['P', 'PRESENT', 'П']:
                present += 1
    
    avg_score = sum(scores) / len(scores) if scores else 0.0
    
    return {
        'present': present,
        'absent': absent,
        'late': late,
        'avg_score': avg_score
    }


def update_daily_score(month_sheet_id: int, day: int, score: str = None, status: str = None):
    """Update or insert daily score and auto-recalculate stats"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Update daily score
    cursor.execute('''
        INSERT OR REPLACE INTO daily_scores (month_sheet_id, day, score, status)
        VALUES (?, ?, ?, ?)
    ''', (month_sheet_id, day, score, status))
    
    # Auto-recalculate attendance stats
    stats = calculate_attendance_stats(month_sheet_id)
    
    # Get current exam_score and period to calculate exam from last 2 days
    cursor.execute('''
        SELECT period_yyyymm, exam_score
        FROM month_sheets
        WHERE id = ?
    ''', (month_sheet_id,))
    
    row = cursor.fetchone()
    if row:
        period = row[0]
        current_exam_score = row[1] or 0
        
        # Calculate exam score from last 2 days
        year, month = map(int, period.split('-'))
        last_day = calendar.monthrange(year, month)[1]
        exam_days = [last_day - 1, last_day]
        
        exam_scores = []
        for exam_day in exam_days:
            cursor.execute('''
                SELECT score FROM daily_scores
                WHERE month_sheet_id = ? AND day = ? AND score IS NOT NULL
            ''', (month_sheet_id, exam_day))
            exam_row = cursor.fetchone()
            if exam_row:
                try:
                    exam_scores.append(float(exam_row[0]))
                except:
                    pass
        
        exam_score = sum(exam_scores) / len(exam_scores) if exam_scores else current_exam_score
        
        # Calculate total_score: 0.6*avg + 0.4*exam
        total_score = 0.6 * stats['avg_score'] + 0.4 * exam_score
        
        # Update month_sheet with calculated values
        cursor.execute('''
            UPDATE month_sheets
            SET present = ?, absent = ?, late = ?, avg_score = ?, exam_score = ?, total_score = ?
            WHERE id = ?
        ''', (stats['present'], stats['absent'], stats['late'], 
              stats['avg_score'], exam_score, total_score, month_sheet_id))
    
    conn.commit()
    conn.close()


def delete_daily_score(month_sheet_id: int, day: int):
    """Delete daily score for a specific day"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM daily_scores WHERE month_sheet_id = ? AND day = ?', 
                   (month_sheet_id, day))
    
    conn.commit()
    conn.close()
    
    # Recalculate stats after deletion
    recalculate_month_sheet_stats(month_sheet_id)


def recalculate_month_sheet_stats(month_sheet_id: int):
    """Recalculate all stats for a month sheet based on daily scores"""
    stats = calculate_attendance_stats(month_sheet_id)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get period for exam calculation
    cursor.execute('SELECT period_yyyymm, exam_score FROM month_sheets WHERE id = ?', (month_sheet_id,))
    row = cursor.fetchone()
    
    if row:
        period = row[0]
        current_exam_score = row[1] or 0
        
        # Calculate exam score from last 2 days
        year, month = map(int, period.split('-'))
        last_day = calendar.monthrange(year, month)[1]
        exam_days = [last_day - 1, last_day]
        
        exam_scores = []
        for exam_day in exam_days:
            cursor.execute('''
                SELECT score FROM daily_scores
                WHERE month_sheet_id = ? AND day = ? AND score IS NOT NULL
            ''', (month_sheet_id, exam_day))
            exam_row = cursor.fetchone()
            if exam_row:
                try:
                    exam_scores.append(float(exam_row[0]))
                except:
                    pass
        
        exam_score = sum(exam_scores) / len(exam_scores) if exam_scores else current_exam_score
        total_score = 0.6 * stats['avg_score'] + 0.4 * exam_score
        
        cursor.execute('''
            UPDATE month_sheets
            SET present = ?, absent = ?, late = ?, avg_score = ?, exam_score = ?, total_score = ?
            WHERE id = ?
        ''', (stats['present'], stats['absent'], stats['late'], 
              stats['avg_score'], exam_score, total_score, month_sheet_id))
        
        conn.commit()
    
    conn.close()


def get_tabel_data_for_subject(group_id: int, subject_id: int, period: str) -> List[Dict]:
    """Get tabel data in table format for a subject"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get all month sheets for this group, subject, period
    cursor.execute('''
        SELECT ms.id, ms.student_user_id, u.username as student_name,
               ms.present, ms.absent, ms.late, ms.avg_score, ms.exam_score, ms.total_score
        FROM month_sheets ms
        JOIN users u ON ms.student_user_id = u.id
        WHERE ms.group_id = ? AND ms.subject_id = ? AND ms.period_yyyymm = ?
        ORDER BY u.username
    ''', (group_id, subject_id, period))
    
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        month_sheet_id = row[0]
        
        # Recalculate stats from daily scores to ensure accuracy
        recalculate_month_sheet_stats(month_sheet_id)
        
        # Get updated stats
        conn2 = get_db_connection()
        cursor2 = conn2.cursor()
        cursor2.execute('''
            SELECT present, absent, late, avg_score, exam_score, total_score
            FROM month_sheets
            WHERE id = ?
        ''', (month_sheet_id,))
        updated_row = cursor2.fetchone()
        conn2.close()
        
        daily_scores = get_daily_scores(month_sheet_id)
        
        result.append({
            'month_sheet_id': month_sheet_id,
            'student_id': row[1],
            'student_name': row[2],
            'present': updated_row[0] if updated_row else row[3],
            'absent': updated_row[1] if updated_row else row[4],
            'late': updated_row[2] if updated_row else row[5],
            'avg_score': updated_row[3] if updated_row else row[6],
            'exam_score': updated_row[4] if updated_row else row[7],
            'total_score': updated_row[5] if updated_row else row[8],
            'daily_scores': daily_scores
        })
    
    return result


def get_student_tabel_data(student_user_id: int, subject_name: str, period: str) -> Optional[Dict]:
    """Get student tabel data for a subject and period"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT ms.id, ms.present, ms.absent, ms.late, ms.avg_score, ms.exam_score, ms.total_score, ms.comment,
               g.code as group_code, s.name as subject_name
        FROM month_sheets ms
        JOIN groups g ON ms.group_id = g.id
        JOIN subjects s ON ms.subject_id = s.id
        WHERE ms.student_user_id = ? AND s.name = ? AND ms.period_yyyymm = ?
        LIMIT 1
    ''', (student_user_id, subject_name, period))
    
    row = cursor.fetchone()
    
    if row:
        month_sheet_id = row[0]
        daily_scores = get_daily_scores(month_sheet_id)
        
        result = {
            'month_sheet_id': month_sheet_id,
            'present': row[1],
            'absent': row[2],
            'late': row[3],
            'avg_score': row[4],
            'exam_score': row[5],
            'total_score': row[6],
            'comment': row[7] or '',
            'group_code': row[8],
            'subject_name': row[9],
            'daily_scores': daily_scores
        }
        conn.close()
        return result
    
    conn.close()
    return None


def get_dify_payload(group_id: int, student_user_id: int, parent_user_id: int, period: str) -> Dict:
    """Generate Dify payload for WhatsApp report"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get group info
    cursor.execute('''
        SELECT g.code, g.schedule_time, g.days_of_week, u.username as mentor_name
        FROM groups g
        JOIN users u ON g.mentor_user_id = u.id
        WHERE g.id = ?
    ''', (group_id,))
    group_row = cursor.fetchone()
    if not group_row:
        conn.close()
        raise ValueError(f"Group {group_id} not found")
    
    # Get student info
    cursor.execute("SELECT username FROM users WHERE id = ?", (student_user_id,))
    student_row = cursor.fetchone()
    if not student_row:
        conn.close()
        raise ValueError(f"Student {student_user_id} not found")
    
    # Get parent info
    cursor.execute('''
        SELECT u.username, p.whatsapp
        FROM users u
        JOIN parents p ON u.id = p.parent_user_id
        WHERE p.parent_user_id = ? AND p.student_user_id = ?
    ''', (parent_user_id, student_user_id))
    parent_row = cursor.fetchone()
    
    # Get month sheets for both subjects
    cursor.execute('''
        SELECT s.name as subject_name, ms.present, ms.absent, ms.late, ms.avg_score, 
               ms.exam_score, ms.total_score, ms.comment
        FROM month_sheets ms
        JOIN subjects s ON ms.subject_id = s.id
        WHERE ms.group_id = ? AND ms.student_user_id = ? AND ms.period_yyyymm = ?
        ORDER BY s.name
    ''', (group_id, student_user_id, period))
    
    sheets = []
    for row in cursor.fetchall():
        sheets.append({
            'subject': row[0],
            'present': row[1],
            'absent': row[2],
            'late': row[3],
            'avg_score': row[4],
            'exam_score': row[5],
            'total_score': row[6],
            'comment': row[7] or ''
        })
    
    conn.close()
    
    payload = {
        'group': {
            'code': group_row[0],
            'schedule_time': group_row[1],
            'days_of_week': group_row[2],
            'mentor': group_row[3]
        },
        'student': {
            'username': student_row[0]
        },
        'parent': {
            'username': parent_row[0] if parent_row else None,
            'whatsapp': parent_row[1] if parent_row else None
        },
        'period': period,
        'subjects': sheets
    }
    
    return payload
