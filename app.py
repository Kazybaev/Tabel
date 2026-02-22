"""
Tabel IT-Academy MVP - Streamlit Application
Main application file with authentication and role-based interfaces
"""
import streamlit as st
import db
import requests
import json
from datetime import datetime
import calendar
import pandas as pd


# Page configuration
st.set_page_config(
    page_title="Табель IT-Академии",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize database
db.init_db()

# Session state initialization
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user' not in st.session_state:
    st.session_state.user = None


def login_page():
    """Login page"""
    st.title("🔐 Вход в систему")
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username = st.text_input("Имя пользователя")
            password = st.text_input("Пароль", type="password")
            submit = st.form_submit_button("Войти", use_container_width=True)
            
            if submit:
                user = db.verify_user(username, password)
                if user:
                    st.session_state.authenticated = True
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Неверное имя пользователя или пароль")
        
        st.markdown("---")
        st.markdown("### Тестовые аккаунты:")
        st.code("""
Admin:   admin / admin
Mentor:  mentor1 / mentor1
Student: student1 / student1
Parent:  parent1 / parent1
        """)


def admin_page():
    """Admin interface"""
    st.title("👨‍💼 Панель администратора")
    
    sidebar = st.sidebar
    sidebar.title("Навигация")
    
    page = sidebar.radio(
        "Выберите раздел:",
        ["Группы", "Студенты", "Родители", "Настройки Dify"]
    )
    
    if sidebar.button("🚪 Выйти", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.user = None
        st.rerun()
    
    if page == "Группы":
        admin_groups_page()
    elif page == "Студенты":
        admin_students_page()
    elif page == "Родители":
        admin_parents_page()
    elif page == "Настройки Dify":
        admin_dify_settings_page()


def admin_groups_page():
    """Admin groups management"""
    st.header("📚 Управление группами")
    
    # Create new group
    with st.expander("➕ Создать новую группу", expanded=False):
        with st.form("create_group_form"):
            col1, col2 = st.columns(2)
            with col1:
                group_code = st.text_input("Код группы*", placeholder="AI-1")
                mentor_users = db.get_all_users(role='Mentor')
                mentor_options = {f"{u['username']} (ID: {u['id']})": u['id'] for u in mentor_users}
                mentor_id = st.selectbox("Ментор*", options=list(mentor_options.keys()))
                schedule_time = st.text_input("Время занятий*", placeholder="14:00-16:00")
            with col2:
                days_of_week = st.text_input("Дни недели*", placeholder="Tue/Thu/Sun")
                duration_months = st.number_input("Длительность (месяцев)*", min_value=1, max_value=36, value=15)
            
            submit = st.form_submit_button("Создать группу", use_container_width=True)
            
            if submit:
                if not all([group_code, mentor_id, schedule_time, days_of_week]):
                    st.error("Заполните все обязательные поля")
                else:
                    try:
                        mentor_user_id = mentor_options[mentor_id]
                        group_id = db.create_group(
                            group_code, mentor_user_id, schedule_time, 
                            days_of_week, duration_months
                        )
                        st.success(f"Группа {group_code} создана! ID: {group_id}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Ошибка: {str(e)}")
    
    st.markdown("---")
    
    # List all groups
    st.subheader("Список групп")
    groups = db.get_all_groups()
    
    if groups:
        for group in groups:
            with st.container():
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.markdown(f"**{group['code']}** | Ментор: {group['mentor_name']}")
                    st.caption(f"Расписание: {group['schedule_time']} | Дни: {group['days_of_week']}")
                with col2:
                    st.caption(f"Длительность: {group['duration_months']} мес. | Начало: {group['start_month']}")
                with col3:
                    if st.button("Управление", key=f"manage_{group['id']}"):
                        st.session_state['selected_group_id'] = group['id']
                        st.session_state['selected_group_code'] = group['code']
                
                # Group management
                if st.session_state.get('selected_group_id') == group['id']:
                    st.markdown("---")
                    manage_group_students(group['id'], group['code'])
                    st.markdown("---")
    else:
        st.info("Группы не найдены. Создайте первую группу.")


def manage_group_students(group_id: int, group_code: str):
    """Manage students in a group"""
    st.markdown(f"### Управление студентами группы {group_code}")
    
    # Add student to group
    with st.expander("➕ Добавить студента в группу"):
        students = db.get_all_users(role='Student')
        existing_students = [s['id'] for s in db.get_group_students(group_id)]
        available_students = [s for s in students if s['id'] not in existing_students]
        
        if available_students:
            student_options = {f"{s['username']} (ID: {s['id']})": s['id'] for s in available_students}
            selected_student = st.selectbox("Выберите студента", options=list(student_options.keys()))
            
            if st.button("Добавить студента"):
                try:
                    student_id = student_options[selected_student]
                    db.add_student_to_group(group_id, student_id)
                    st.success(f"Студент добавлен в группу!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Ошибка: {str(e)}")
        else:
            st.info("Все студенты уже добавлены в группу или нет доступных студентов.")
    
    # List students in group
    st.subheader("Студенты в группе")
    group_students = db.get_group_students(group_id)
    
    if group_students:
        for student in group_students:
            st.markdown(f"- {student['username']} (ID: {student['id']})")
    else:
        st.info("В группе пока нет студентов.")


def admin_students_page():
    """Admin students management"""
    st.header("👨‍🎓 Управление студентами")
    
    students = db.get_all_users(role='Student')
    
    if students:
        st.dataframe(
            [{'ID': s['id'], 'Имя': s['username']} for s in students],
            use_container_width=True
        )
    else:
        st.info("Студенты не найдены.")


def admin_parents_page():
    """Admin parents management"""
    st.header("👨‍👩‍👧 Управление родителями")
    
    # Add parent
    with st.expander("➕ Добавить родителя к студенту"):
        with st.form("add_parent_form"):
            students = db.get_all_users(role='Student')
            student_options = {f"{s['username']} (ID: {s['id']})": s['id'] for s in students}
            
            parents = db.get_all_users(role='Parent')
            parent_options = {f"{p['username']} (ID: {p['id']})": p['id'] for p in parents}
            
            col1, col2 = st.columns(2)
            with col1:
                selected_student = st.selectbox("Студент*", options=list(student_options.keys()))
            with col2:
                selected_parent = st.selectbox("Родитель*", options=list(parent_options.keys()))
            
            whatsapp = st.text_input("WhatsApp номер*", placeholder="+996700000000")
            
            submit = st.form_submit_button("Добавить", use_container_width=True)
            
            if submit:
                if not all([selected_student, selected_parent, whatsapp]):
                    st.error("Заполните все поля")
                else:
                    try:
                        student_id = student_options[selected_student]
                        parent_id = parent_options[selected_parent]
                        db.add_parent(parent_id, student_id, whatsapp)
                        st.success("Родитель добавлен!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Ошибка: {str(e)}")
    
    st.markdown("---")
    
    # List all parents
    st.subheader("Список связей родитель-студент")
    parents_list = db.get_all_parents()
    
    if parents_list:
        st.dataframe(
            [{
                'Родитель': p['parent_name'],
                'Студент': p['student_name'],
                'WhatsApp': p['whatsapp']
            } for p in parents_list],
            use_container_width=True
        )
    else:
        st.info("Связи не найдены.")


def admin_dify_settings_page():
    """Admin Dify settings"""
    st.header("⚙️ Настройки Dify")
    
    dify_url = db.get_setting('dify_api_url') or ''
    dify_key = db.get_setting('dify_api_key') or ''
    
    with st.form("dify_settings_form"):
        dify_api_url = st.text_input("Dify API URL", value=dify_url, placeholder="https://api.dify.ai/v1/...")
        dify_api_key = st.text_input("Dify API Key", value=dify_key, type="password", placeholder="app-...")
        
        submit = st.form_submit_button("Сохранить настройки", use_container_width=True)
        
        if submit:
            db.set_setting('dify_api_url', dify_api_url)
            db.set_setting('dify_api_key', dify_api_key)
            st.success("Настройки сохранены!")


def mentor_page():
    """Mentor interface"""
    st.title("👨‍🏫 Панель ментора")
    
    sidebar = st.sidebar
    sidebar.title("Навигация")
    
    if sidebar.button("🚪 Выйти", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.user = None
        st.rerun()
    
    # Get mentor groups
    groups = db.get_mentor_groups(st.session_state.user['id'])
    
    if not groups:
        st.info("У вас пока нет групп.")
        return
    
    # Select group
    group_options = {f"{g['code']}": g['id'] for g in groups}
    selected_group_code = sidebar.selectbox("Выберите группу", options=list(group_options.keys()))
    selected_group_id = group_options[selected_group_code]
    
    st.markdown(f"### Группа: {selected_group_code}")
    
    # Get periods for group
    periods = db.get_group_periods(selected_group_id)
    
    if not periods:
        st.info("Периоды не найдены.")
        return
    
    # Select period
    selected_period = sidebar.selectbox("Выберите месяц", options=periods)
    
    # Get subjects
    subjects_list = db.get_all_subjects()
    
    selected_subject = sidebar.selectbox("Выберите предмет", options=[s['name'] for s in subjects_list])
    selected_subject_id = next(s['id'] for s in subjects_list if s['name'] == selected_subject)
    
    # Check if month is closed
    sheets = db.get_month_sheets(selected_group_id, selected_period)
    is_closed = sheets[0]['is_closed'] if sheets else False
    
    if is_closed:
        st.warning(f"⚠️ Месяц {selected_period} закрыт. Редактирование недоступно.")
    
    # Exam window info
    exam_start, exam_end = db.get_exam_window(selected_period)
    year, month = map(int, selected_period.split('-'))
    last_day = calendar.monthrange(year, month)[1]
    exam_days = [last_day - 1, last_day]
    
    st.info(f"📅 Окно экзамена: {exam_start} - {exam_end} (последние 2 дня месяца)")
    
    st.markdown("---")
    
    # Get tabel data
    tabel_data = db.get_tabel_data_for_subject(selected_group_id, selected_subject_id, selected_period)
    
    if not tabel_data:
        st.info("Данные не найдены.")
        return
    
    # Get month days
    month_days = db.get_month_days(selected_period)
    
    # Create table header
    st.subheader(f"Табель за {selected_period} - {selected_subject}")
    
    # Create table data
    table_data = []
    for row_data in tabel_data:
        row = {
            'ФИО ученика': row_data['student_name'],
            'Сумма баллов': f"{row_data['total_score']:.2f}",
            'Средний балл': f"{row_data['avg_score']:.2f}",
            'Кол-во Посещений': row_data['present']
        }
        # Add daily columns
        daily_scores = row_data['daily_scores']
        for day in month_days:
            day_value = ''
            if day in daily_scores:
                if daily_scores[day].get('score'):
                    day_value = daily_scores[day]['score']
                elif daily_scores[day].get('status'):
                    day_value = daily_scores[day]['status']
            row[f"{day:02d}.{month:02d}.{year}"] = day_value
        
        table_data.append(row)
    
    df = pd.DataFrame(table_data)
    
    # Add CSS to highlight exam days columns
    exam_day_cols = [f"{day:02d}.{month:02d}.{year}" for day in exam_days]
    exam_col_indices = []
    for i, col in enumerate(df.columns):
        if col in exam_day_cols:
            exam_col_indices.append(i + 1)  # +1 because CSS nth-child is 1-indexed
    
    if exam_col_indices:
        css = f"""
        <style>
        .stDataFrame table th:nth-child({exam_col_indices[0]}),
        .stDataFrame table th:nth-child({exam_col_indices[1]}),
        .stDataFrame table td:nth-child({exam_col_indices[0]}),
        .stDataFrame table td:nth-child({exam_col_indices[1]}) {{
            background-color: #fff3cd !important;
        }}
        </style>
        """
        st.markdown(css, unsafe_allow_html=True)
    
    # Display table
    if not is_closed:
        # Editable table - only daily columns are editable, stats are auto-calculated
        edited_df = st.data_editor(
            df,
            use_container_width=True,
            num_rows="fixed",
            hide_index=True,
            key=f"mentor_table_{selected_group_id}_{selected_subject_id}_{selected_period}",
            column_config={
                "ФИО ученика": st.column_config.TextColumn("ФИО ученика", disabled=True),
                "Сумма баллов": st.column_config.NumberColumn("Сумма баллов", format="%.2f", disabled=True),
                "Средний балл": st.column_config.NumberColumn("Средний балл", format="%.2f", disabled=True),
                "Кол-во Посещений": st.column_config.NumberColumn("Кол-во Посещений", format="%d", disabled=True)
            }
        )
        
        st.caption("💡 Средний балл и количество посещений рассчитываются автоматически на основе ежедневных оценок")
        
        # Save button
        if st.button("💾 Сохранить изменения", use_container_width=True, type="primary"):
            # Process changes - update daily scores first, then recalculate stats
            for idx, row in edited_df.iterrows():
                student_data = tabel_data[idx]
                month_sheet_id = student_data['month_sheet_id']
                
                try:
                    # Update daily scores - this will auto-recalculate stats
                    for day in month_days:
                        day_col = f"{day:02d}.{month:02d}.{year}"
                        if day_col in row and pd.notna(row[day_col]):
                            value = str(row[day_col]).strip()
                            if value:
                                # Determine if it's a score (number) or status (letter)
                                try:
                                    float(value)
                                    db.update_daily_score(month_sheet_id, day, score=value)
                                except:
                                    db.update_daily_score(month_sheet_id, day, status=value)
                            else:
                                # Clear the day if empty
                                db.delete_daily_score(month_sheet_id, day)
                    
                    # Final recalculation to ensure everything is up to date
                    db.recalculate_month_sheet_stats(month_sheet_id)
                
                except Exception as e:
                    st.error(f"Ошибка при сохранении данных для {row['ФИО ученика']}: {str(e)}")
            
            st.success("Данные сохранены! Статистика пересчитана автоматически.")
            st.rerun()
    else:
        # Read-only table with styling for exam days
        # Read-only table with info about exam days
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # Info about exam days
        st.markdown(f"""
        <div style="background-color: #fff3cd; padding: 10px; border-radius: 5px; margin-top: 10px;">
            <strong>📅 Окно экзамена:</strong> {exam_days[0]:02d}.{month:02d}.{year} - {exam_days[1]:02d}.{month:02d}.{year} (последние 2 дня месяца)
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Close month button
    if not is_closed and st.button("🔒 Закрыть месяц", use_container_width=True, type="primary"):
        try:
            db.close_month(selected_group_id, selected_period)
            st.success(f"Месяц {selected_period} закрыт!")
            st.rerun()
        except Exception as e:
            st.error(f"Ошибка: {str(e)}")


def student_page():
    """Student interface"""
    st.title("👨‍🎓 Панель студента")
    
    sidebar = st.sidebar
    sidebar.title("Навигация")
    
    if sidebar.button("🚪 Выйти", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.user = None
        st.rerun()
    
    student_id = st.session_state.user['id']
    
    # Get student groups
    groups = db.get_student_groups(student_id)
    
    if not groups:
        st.info("Вы не привязаны ни к одной группе.")
        return
    
    # Get periods
    periods = db.get_student_periods(student_id)
    
    if not periods:
        st.info("Периоды не найдены.")
        return
    
    # Select period
    selected_period = sidebar.selectbox("Выберите месяц", options=periods)
    
    # Select subject
    subjects_list = db.get_all_subjects()
    selected_subject = sidebar.selectbox("Выберите предмет", options=[s['name'] for s in subjects_list])
    
    year, month = map(int, selected_period.split('-'))
    last_day = calendar.monthrange(year, month)[1]
    exam_days = [last_day - 1, last_day]
    
    st.markdown(f"### Табель за {selected_period} - {selected_subject}")
    
    # Get student data
    data = db.get_student_subject_data(student_id, selected_subject, selected_period)
    
    if not data:
        st.info("Данные не найдены.")
        return
    
    # Get month days
    month_days = db.get_month_days(selected_period)
    
    # Create table row
    row = {
        'ФИО ученика': st.session_state.user['username'],
        'Сумма баллов': f"{data['total_score']:.2f}",
        'Средний балл': f"{data['avg_score']:.2f}",
        'Кол-во Посещений': data['present']
    }
    
    # Add daily columns
    daily_scores = data.get('daily_scores', {})
    for day in month_days:
        day_value = ''
        if day in daily_scores:
            if daily_scores[day].get('score'):
                day_value = daily_scores[day]['score']
            elif daily_scores[day].get('status'):
                day_value = daily_scores[day]['status']
        row[f"{day:02d}.{month:02d}.{year}"] = day_value
    
    # Create DataFrame with single row
    df = pd.DataFrame([row])
    
    # Add CSS to highlight exam days columns
    exam_day_cols = [f"{day:02d}.{month:02d}.{year}" for day in exam_days]
    exam_col_indices = []
    for i, col in enumerate(df.columns):
        if col in exam_day_cols:
            exam_col_indices.append(i + 1)  # +1 because CSS nth-child is 1-indexed
    
    if exam_col_indices:
        css = f"""
        <style>
        .stDataFrame table th:nth-child({exam_col_indices[0]}),
        .stDataFrame table th:nth-child({exam_col_indices[1]}),
        .stDataFrame table td:nth-child({exam_col_indices[0]}),
        .stDataFrame table td:nth-child({exam_col_indices[1]}) {{
            background-color: #fff3cd !important;
        }}
        </style>
        """
        st.markdown(css, unsafe_allow_html=True)
    
    # Display table
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    # Info about exam days
    st.markdown(f"""
    <div style="background-color: #fff3cd; padding: 10px; border-radius: 5px; margin-top: 10px;">
        <strong>📅 Окно экзамена:</strong> {exam_days[0]:02d}.{month:02d}.{year} - {exam_days[1]:02d}.{month:02d}.{year} (последние 2 дня месяца выделены)
    </div>
    """, unsafe_allow_html=True)


def parent_page():
    """Parent interface"""
    st.title("👨‍👩‍👧 Панель родителя")
    
    sidebar = st.sidebar
    sidebar.title("Навигация")
    
    if sidebar.button("🚪 Выйти", use_container_width=True):
        st.session_state.authenticated = False
        st.session_state.user = None
        st.rerun()
    
    parent_id = st.session_state.user['id']
    
    # Initialize session state for payload
    if 'show_payload' not in st.session_state:
        st.session_state.show_payload = False
    if 'dify_payload' not in st.session_state:
        st.session_state.dify_payload = None
    
    # Get parent's students
    students = db.get_parent_students(parent_id)
    
    if not students:
        st.info("У вас нет привязанных студентов.")
        return
    
    # Select student
    student_options = {f"{s['username']} (ID: {s['id']})": s['id'] for s in students}
    selected_student_str = sidebar.selectbox("Выберите студента", options=list(student_options.keys()))
    selected_student_id = student_options[selected_student_str]
    
    st.markdown(f"### Студент: {selected_student_str.split(' ')[0]}")
    
    # Get student groups
    groups = db.get_student_groups(selected_student_id)
    
    if not groups:
        st.info("Студент не привязан к группам.")
        return
    
    # Get periods
    periods = db.get_student_periods(selected_student_id)
    
    if not periods:
        st.info("Периоды не найдены.")
        return
    
    # Select period
    selected_period = sidebar.selectbox("Выберите месяц", options=periods)
    
    # Reset payload when student or period changes
    current_key = f"{selected_student_id}_{selected_period}"
    if st.session_state.get('last_parent_key') != current_key:
        st.session_state.show_payload = False
        st.session_state.dify_payload = None
        st.session_state.last_parent_key = current_key
    
    st.markdown(f"### Отчет за {selected_period}")
    
    # Get group for student (assuming one group per student in MVP)
    group_id = groups[0]['id']
    
    # Display subject data
    subjects = ["AI", "English"]
    
    for subject in subjects:
        with st.expander(f"📚 {subject}", expanded=True):
            data = db.get_student_subject_data(selected_student_id, subject, selected_period)
            
            if data:
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Посещаемость:**")
                    st.write(f"- Присутствовал: {data['present']}")
                    st.write(f"- Отсутствовал: {data['absent']}")
                    st.write(f"- Опоздал: {data['late']}")
                with col2:
                    st.markdown("**Оценки:**")
                    st.write(f"- Средний балл: {data['avg_score']:.1f}")
                    st.write(f"- Экзамен: {data['exam_score']:.1f}")
                    st.write(f"- Итого: {data['total_score']:.1f}")
                
                if data['comment']:
                    st.info(f"💬 Комментарий: {data['comment']}")
            else:
                st.info("Данные не найдены.")
    
    st.markdown("---")
    
    # Check if month is closed
    sheets = db.get_month_sheets(group_id, selected_period)
    is_closed = sheets[0]['is_closed'] if sheets else False
    
    if is_closed:
        # Preview WhatsApp report
        if st.button("📱 Preview WhatsApp Report", use_container_width=True):
            try:
                payload = db.get_dify_payload(group_id, selected_student_id, parent_id, selected_period)
                st.session_state['dify_payload'] = payload
                st.session_state['show_payload'] = True
            except Exception as e:
                st.error(f"Ошибка формирования payload: {str(e)}")
        
        # Show payload if available
        if st.session_state.get('show_payload') and st.session_state.get('dify_payload'):
            payload = st.session_state['dify_payload']
            st.markdown("### Payload для Dify:")
            st.json(payload)
            
            # Send to Dify
            dify_url = db.get_setting('dify_api_url')
            dify_key = db.get_setting('dify_api_key')
            
            if dify_url:
                if st.button("🚀 Send to Dify", use_container_width=True, type="primary"):
                    try:
                        headers = {'Content-Type': 'application/json'}
                        if dify_key:
                            headers['Authorization'] = f"Bearer {dify_key}"
                        
                        response = requests.post(
                            dify_url,
                            json=payload,
                            headers=headers,
                            timeout=10
                        )
                        
                        st.markdown("### Результат запроса:")
                        st.code(f"Status Code: {response.status_code}")
                        
                        if response.status_code == 200:
                            st.success("✅ Запрос успешно отправлен!")
                            try:
                                st.json(response.json())
                            except:
                                st.text(response.text)
                        else:
                            st.error(f"❌ Ошибка: {response.status_code}")
                            st.text(response.text)
                    except requests.exceptions.RequestException as e:
                        st.error(f"❌ Ошибка соединения: {str(e)}")
            else:
                st.info("⚠️ Dify API URL не настроен. Показываю только payload.")
                st.success("✅ Mock: Payload готов к отправке")
    else:
        st.info("⏳ Месяц еще не закрыт. Отчет будет доступен после закрытия месяца ментором.")


# Main app
def main():
    if not st.session_state.authenticated:
        login_page()
    else:
        user_role = st.session_state.user['role']
        
        if user_role == 'Admin':
            admin_page()
        elif user_role == 'Mentor':
            mentor_page()
        elif user_role == 'Student':
            student_page()
        elif user_role == 'Parent':
            parent_page()
        else:
            st.error("Неизвестная роль пользователя")


if __name__ == "__main__":
    main()
