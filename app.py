from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
import json
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # 用于Flash消息

# 备忘录数据文件路径
DATA_FILE = 'memos.json'

# 确保数据文件存在
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, 'w') as f:
        json.dump([], f)

# 读取备忘录数据
def read_memos():
    with open(DATA_FILE, 'r') as f:
        return json.load(f)

# 写入备忘录数据
def write_memos(memos):
    with open(DATA_FILE, 'w') as f:
        json.dump(memos, f, indent=4, default=str)

# 生成唯一ID
def generate_id():
    memos = read_memos()
    if not memos:
        return 1
    return max(memo['id'] for memo in memos) + 1

@app.route('/')
def index():
    memos = read_memos()
    # 按优先级排序，P0 > P1 > P2
    priority_order = {'P0': 0, 'P1': 1, 'P2': 2}
    memos.sort(key=lambda x: (priority_order[x['priority']], x['created_at']), reverse=False)
    
    # 分组：未完成和已完成
    unfinished_memos = [memo for memo in memos if not memo['completed']]
    finished_memos = [memo for memo in memos if memo['completed']]
    
    return render_template('index.html', unfinished_memos=unfinished_memos, finished_memos=finished_memos)

@app.route('/add', methods=['GET', 'POST'])
def add_memo():
    if request.method == 'POST':
        title = request.form['title']
        details = request.form['details']
        due_date = request.form['due_date']
        priority = request.form['priority']
        
        if not title or not due_date:
            flash('标题和预计完成时间不能为空', 'error')
            return redirect(url_for('add_memo'))
        
        # 创建新备忘录
        new_memo = {
            'id': generate_id(),
            'title': title,
            'details': details,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'due_date': due_date,
            'priority': priority,
            'completed': False
        }
        
        # 保存到文件
        memos = read_memos()
        memos.append(new_memo)
        write_memos(memos)
        
        flash('备忘录添加成功', 'success')
        return redirect(url_for('index'))
    
    return render_template('add.html')

@app.route('/detail/<int:memo_id>')
def detail(memo_id):
    memos = read_memos()
    memo = next((m for m in memos if m['id'] == memo_id), None)
    if not memo:
        flash('备忘录不存在', 'error')
        return redirect(url_for('index'))
    return render_template('detail.html', memo=memo)

@app.route('/edit/<int:memo_id>', methods=['GET', 'POST'])
def edit(memo_id):
    memos = read_memos()
    memo = next((m for m in memos if m['id'] == memo_id), None)
    if not memo:
        flash('备忘录不存在', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form['title']
        details = request.form['details']
        due_date = request.form['due_date']
        priority = request.form['priority']
        
        if not title or not due_date:
            flash('标题和预计完成时间不能为空', 'error')
            return redirect(url_for('edit', memo_id=memo_id))
        
        # 更新备忘录
        memo['title'] = title
        memo['details'] = details
        memo['due_date'] = due_date
        memo['priority'] = priority
        
        write_memos(memos)
        flash('备忘录更新成功', 'success')
        return redirect(url_for('detail', memo_id=memo_id))
    
    return render_template('edit.html', memo=memo)

@app.route('/delete/<int:memo_id>')
def delete(memo_id):
    memos = read_memos()
    memos = [m for m in memos if m['id'] != memo_id]
    write_memos(memos)
    flash('备忘录删除成功', 'success')
    return redirect(url_for('index'))

@app.route('/toggle_completed/<int:memo_id>')
def toggle_completed(memo_id):
    memos = read_memos()
    memo = next((m for m in memos if m['id'] == memo_id), None)
    if memo:
        memo['completed'] = not memo['completed']
        write_memos(memos)
        flash('备忘录状态更新成功', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)