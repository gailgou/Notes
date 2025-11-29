from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pytz

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///notes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# 获取本地时间
local_tz = pytz.timezone('Asia/Shanghai')

def get_local_time():
    return datetime.now(local_tz)

# 备忘录模型
class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=get_local_time)
    due_time = db.Column(db.DateTime, nullable=True)
    priority = db.Column(db.String(2), default='P1')  # P0, P1, P2
    is_completed = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<Note {self.title}>'

# 初始化数据库
with app.app_context():
    db.create_all()

# 首页 - 显示备忘录列表
@app.route('/')
def index():
    # 按优先级和完成状态排序
    # 未完成的按优先级排序，已完成的按完成时间排序
    completed_notes = Note.query.filter_by(is_completed=True).order_by(Note.created_at.desc()).all()
    incomplete_notes = Note.query.filter_by(is_completed=False).order_by(
        db.case(
            (Note.priority == 'P0', 0),
            (Note.priority == 'P1', 1),
            (Note.priority == 'P2', 2),
            else_=3
        )
    ).all()
    
    return render_template('index.html', incomplete_notes=incomplete_notes, completed_notes=completed_notes)

# 添加备忘录
@app.route('/add', methods=['GET', 'POST'])
def add_note():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        priority = request.form['priority']
        
        # 处理预计完成时间
        due_time_str = request.form['due_time']
        due_time = None
        if due_time_str:
            try:
                due_time = datetime.strptime(due_time_str, '%Y-%m-%dT%H:%M')
                due_time = local_tz.localize(due_time)
            except ValueError:
                flash('预计完成时间格式不正确')
                return redirect(url_for('add_note'))
        
        new_note = Note(
            title=title,
            content=content,
            due_time=due_time,
            priority=priority
        )
        
        try:
            db.session.add(new_note)
            db.session.commit()
            flash('备忘录添加成功！')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'添加备忘录失败: {str(e)}')
    
    return render_template('add_note.html')

# 查看备忘录详情
@app.route('/note/<int:note_id>')
def view_note(note_id):
    note = Note.query.get_or_404(note_id)
    return render_template('view_note.html', note=note)

# 编辑备忘录
@app.route('/edit/<int:note_id>', methods=['GET', 'POST'])
def edit_note(note_id):
    note = Note.query.get_or_404(note_id)
    
    if request.method == 'POST':
        note.title = request.form['title']
        note.content = request.form['content']
        note.priority = request.form['priority']
        note.is_completed = 'is_completed' in request.form
        
        # 处理预计完成时间
        due_time_str = request.form['due_time']
        if due_time_str:
            try:
                due_time = datetime.strptime(due_time_str, '%Y-%m-%dT%H:%M')
                note.due_time = local_tz.localize(due_time)
            except ValueError:
                flash('预计完成时间格式不正确')
                return redirect(url_for('edit_note', note_id=note_id))
        else:
            note.due_time = None
        
        try:
            db.session.commit()
            flash('备忘录更新成功！')
            return redirect(url_for('view_note', note_id=note_id))
        except Exception as e:
            db.session.rollback()
            flash(f'更新备忘录失败: {str(e)}')
    
    # 为表单准备时间格式
    due_time_formatted = note.due_time.strftime('%Y-%m-%dT%H:%M') if note.due_time else ''
    
    return render_template('edit_note.html', note=note, due_time_formatted=due_time_formatted)

# 删除备忘录
@app.route('/delete/<int:note_id>')
def delete_note(note_id):
    note = Note.query.get_or_404(note_id)
    
    try:
        db.session.delete(note)
        db.session.commit()
        flash('备忘录删除成功！')
    except Exception as e:
        db.session.rollback()
        flash(f'删除备忘录失败: {str(e)}')
    
    return redirect(url_for('index'))

# 标记备忘录完成状态
@app.route('/toggle_completed/<int:note_id>')
def toggle_completed(note_id):
    note = Note.query.get_or_404(note_id)
    note.is_completed = not note.is_completed
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash(f'更新状态失败: {str(e)}')
    
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)