from flask import Flask, render_template, request, session, redirect, url_for, flash
from datetime import datetime, timedelta, time
import json

app = Flask(__name__)
app.secret_key = 'your_secret_key'

users = {}

def calculate_plan(subjects, difficulties, exam_dates, daily_study_hours):
    exam_dates_dt = [datetime.strptime(ed, "%Y-%m-%d") for ed in exam_dates]
    today = datetime.now().date()
    total_difficulty = sum(difficulties)
    plan = {}

    for subj, diff, exam_date in zip(subjects, difficulties, exam_dates_dt):
        days_available = (exam_date.date() - today).days + 1
        if days_available <= 0:
            flash(f"Exam date for {subj} is in the past!", "error")
            continue

        total_subject_hours = (diff / total_difficulty) * daily_study_hours * days_available
        hours_per_day = total_subject_hours / days_available

        for day_offset in range(days_available):
            study_day = today + timedelta(days=day_offset)
            day_str = study_day.strftime('%Y-%m-%d')
            if day_str not in plan:
                plan[day_str] = []

            start_hour = 18
            start_minute = 0
            total_minutes = int(hours_per_day * 60)
            end_hour = start_hour + (total_minutes // 60)
            end_minute = start_minute + (total_minutes % 60)
            if end_minute >= 60:
                end_hour += 1
                end_minute -= 60
            if end_hour > 23:
                end_hour = 23
                end_minute = 59

            plan[day_str].append({
                'subject': subj,
                'hours': round(hours_per_day, 2),
                'start_time': f"{start_hour:02}:{start_minute:02}",
                'end_time': f"{end_hour:02}:{end_minute:02}",
                'status': 'Pending'
            })

    return dict(sorted(plan.items()))

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users:
            flash("Username already exists", "error")
            return render_template('register.html')
        users[username] = password
        flash("Registration successful! Please login.", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username in users and users[username] == password:
            session['user'] = username
            session.pop('study_plan', None)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid Credentials", "error")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        flash("Please login first", "error")
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['user'])

@app.route('/plan', methods=['GET', 'POST'])
def plan():
    if 'user' not in session:
        flash("Please login first", "error")
        return redirect(url_for('login'))

    if request.method == 'POST':
        subjects = request.form.getlist('subject[]')
        difficulties_str = request.form.getlist('difficulty[]')
        exam_dates = request.form.getlist('exam_date[]')
        daily_study_hours = request.form.get('daily_hours')

        if not subjects or not difficulties_str or not exam_dates or not daily_study_hours:
            flash("Please fill all fields.", "error")
            return redirect(url_for('plan'))

        try:
            difficulties = [int(d) for d in difficulties_str]
            daily_study_hours = float(daily_study_hours)
        except ValueError:
            flash("Invalid difficulty or daily hours.", "error")
            return redirect(url_for('plan'))

        study_plan = calculate_plan(subjects, difficulties, exam_dates, daily_study_hours)
        session['study_plan'] = json.dumps(study_plan)

        return render_template('plan_result.html', study_plan=study_plan, username=session['user'])

    return render_template('plan_form.html', username=session['user'])

@app.route('/today_tasks')
def today_tasks():
    if 'user' not in session:
        flash("Please login first", "error")
        return redirect(url_for('login'))

    study_plan_json = session.get('study_plan')
    if not study_plan_json:
        flash("No study plan found. Please create a plan first.", "error")
        return redirect(url_for('plan'))

    study_plan = json.loads(study_plan_json)
    today_str = datetime.now().strftime('%Y-%m-%d')
    tasks = study_plan.get(today_str, [])
    for task in tasks:
        task['date'] = today_str

    return render_template('tasks.html', tasks=tasks, title="Today's Tasks", username=session['user'])

@app.route('/weekly_tasks')
def weekly_tasks():
    if 'user' not in session:
        flash("Please login first", "error")
        return redirect(url_for('login'))

    study_plan_json = session.get('study_plan')
    if not study_plan_json:
        flash("No study plan found. Please create a plan first.", "error")
        return redirect(url_for('plan'))

    study_plan = json.loads(study_plan_json)
    today = datetime.now().date()
    tasks = []

    for day_offset in range(7):
        day = today + timedelta(days=day_offset)
        day_str = day.strftime('%Y-%m-%d')
        day_tasks = study_plan.get(day_str, [])
        for i, task in enumerate(day_tasks):
            task['date'] = day_str
            tasks.append(task)

    return render_template('tasks.html', tasks=tasks, title="Weekly Tasks", username=session['user'])

@app.route('/update_task', methods=['POST'])
def update_task():
    if 'user' not in session:
        return redirect(url_for('login'))

    date = request.form['date']
    index = int(request.form['index'])
    new_status = request.form['status']

    study_plan = json.loads(session.get('study_plan', '{}'))
    if date in study_plan and 0 <= index < len(study_plan[date]):
        study_plan[date][index]['status'] = new_status
        session['study_plan'] = json.dumps(study_plan)
        flash("Task status updated", "success")

    return redirect(request.referrer or url_for('dashboard'))

@app.route('/delete_task', methods=['POST'])
def delete_task():
    if 'user' not in session:
        return redirect(url_for('login'))

    date = request.form['date']
    index = int(request.form['index'])

    study_plan = json.loads(session.get('study_plan', '{}'))
    if date in study_plan and 0 <= index < len(study_plan[date]):
        del study_plan[date][index]
        if not study_plan[date]:
            del study_plan[date]
        session['study_plan'] = json.dumps(study_plan)
        flash("Task deleted", "success")

    return redirect(request.referrer or url_for('dashboard'))

@app.route('/add_task', methods=['POST'])
def add_task():
    if 'user' not in session:
        return redirect(url_for('login'))

    date = request.form['date']
    subject = request.form['subject']
    hours = float(request.form['hours'])
    start_time = request.form['start_time']
    end_time = request.form['end_time']

    task = {
        'subject': subject,
        'hours': hours,
        'start_time': start_time,
        'end_time': end_time,
        'status': 'Pending'
    }

    study_plan = json.loads(session.get('study_plan', '{}'))
    if date not in study_plan:
        study_plan[date] = []
    study_plan[date].append(task)
    session['study_plan'] = json.dumps(study_plan)
    flash("Task added successfully", "success")

    return redirect(request.referrer or url_for('dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
