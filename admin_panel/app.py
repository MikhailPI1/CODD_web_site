from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, validators
import requests
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
app.config['WTF_CSRF_ENABLED'] = True

# FastAPI бэкенд URL
FASTAPI_URL = "http://localhost:8000"

class LoginForm(FlaskForm):
    username = StringField('Username', [
        validators.DataRequired(),
        validators.Length(min=3, max=25)
    ])
    password = PasswordField('Password', [
        validators.DataRequired(),
        validators.Length(min=3, max=35)
    ])

def get_fastapi_headers():
    """Получить заголовки для запросов к FastAPI"""
    token = session.get('access_token')
    if token:
        return {'Authorization': f'Bearer {token}'}
    return {}

def make_fastapi_request(method, endpoint, data=None):
    """Универсальная функция для запросов к FastAPI"""
    url = f"{FASTAPI_URL}{endpoint}"
    headers = get_fastapi_headers()
    
    try:
        if method == 'GET':
            response = requests.get(url, headers=headers)
        elif method == 'POST':
            response = requests.post(url, json=data, headers=headers)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            return None
        
        return response
    except requests.exceptions.ConnectionError:
        return None

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        
        # Авторизация через FastAPI
        response = make_fastapi_request('POST', '/auth/login', {
            'user_login': username,
            'password': password
        })
        
        if response and response.status_code == 200:
            token_data = response.json()
            session['access_token'] = token_data['access_token']
            session['username'] = username
            session['user_role'] = 'admin'  # Будем получать из API
            
            # Получаем информацию о пользователе
            user_response = make_fastapi_request('GET', '/auth/me')
            if user_response and user_response.status_code == 200:
                user_data = user_response.json()
                session['user_role'] = user_data.get('role', 'user')
                session['user_id'] = user_data.get('id')
            
            flash('Добро пожаловать в систему!', 'success')
            return redirect(url_for('dashboard'))
        else:
            # Fallback для демо (если бэкенд не доступен)
            if username == 'admin' and password == 'admin123':
                session['username'] = username
                session['user_role'] = 'admin'
                session['user_id'] = 1
                flash('Добро пожаловать, Администратор! (демо-режим)', 'success')
                return redirect(url_for('dashboard'))
            elif username == 'user' and password == 'user123':
                session['username'] = username
                session['user_role'] = 'editor'
                session['user_id'] = 2
                flash('Добро пожаловать! (демо-режим)', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template('login.html', form=form)

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Получаем статистику из FastAPI
    stats_response = make_fastapi_request('GET', '/documents/stats')
    if stats_response and stats_response.status_code == 200:
        stats_data = stats_response.json()
        stats = {
            'total_documents': stats_data.get('total', 0),
            'total_size_mb': round(stats_data.get('total_size', 0) / (1024 * 1024), 1)
        }
    else:
        # Демо-статистика
        stats = {
            'total_documents': 42,
            'total_size_mb': 156.8
        }
    
    # Получаем последние документы
    docs_response = make_fastapi_request('GET', '/documents/')
    if docs_response and docs_response.status_code == 200:
        docs_data = docs_response.json()
        documents = docs_data.get('documents', [])[:5]  # Последние 5 документов
    else:
        documents = []
    
    return render_template('dashboard.html', 
                         stats=stats, 
                         user_role=session.get('user_role', 'user'),
                         documents=documents)

@app.route('/documents')
def documents_management():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Получаем все документы пользователя
    docs_response = make_fastapi_request('GET', '/documents/')
    if docs_response and docs_response.status_code == 200:
        docs_data = docs_response.json()
        documents = docs_data.get('documents', [])
    else:
        documents = []
    
    return render_template('documents.html', 
                         documents=documents,
                         user_role=session.get('user_role', 'user'))

@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Получаем информацию о пользователе из FastAPI
    user_response = make_fastapi_request('GET', '/auth/me')
    if user_response and user_response.status_code == 200:
        user_data = user_response.json()
    else:
        user_data = {
            'username': session.get('username'),
            'role': session.get('user_role'),
            'id': session.get('user_id')
        }
    
    return render_template('profile.html', user=user_data)

@app.route('/upload', methods=['POST'])
def upload_document():
    if 'username' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    
    if 'file' not in request.files:
        return jsonify({'error': 'Файл не выбран'}), 400
    
    file = request.files['file']
    description = request.form.get('description', '')
    
    if file.filename == '':
        return jsonify({'error': 'Файл не выбран'}), 400
    

    try:
        files = {'file': (file.filename, file.stream, file.content_type)}
        data = {'description': description}
        
        response = requests.post(
            f"{FASTAPI_URL}/documents/upload",
            files=files,
            data=data,
            headers=get_fastapi_headers()
        )
        
        if response.status_code == 200:
            flash('Документ успешно загружен!', 'success')
            return jsonify({'success': True})
        else:
            error_msg = response.json().get('detail', 'Ошибка загрузки')
            return jsonify({'error': error_msg}), 400
            
    except Exception as e:
        return jsonify({'error': f'Ошибка соединения: {str(e)}'}), 500

@app.route('/delete_document/<int:document_id>', methods=['DELETE'])
def delete_document(document_id):
    if 'username' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    
    response = make_fastapi_request('DELETE', f'/documents/{document_id}')
    
    if response and response.status_code == 200:
        flash('Документ успешно удален!', 'success')
        return jsonify({'success': True})
    else:
        error_msg = 'Ошибка удаления документа'
        if response:
            error_data = response.json()
            error_msg = error_data.get('detail', error_msg)
        return jsonify({'error': error_msg}), 400

@app.route('/download/<int:document_id>')
def download_document(document_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    
    # Перенаправляем на FastAPI для скачивания
    return redirect(f"{FASTAPI_URL}/documents/download/{document_id}")

# API endpoints для фронтенда
@app.route('/api/documents/stats')
def api_documents_stats():
    """API для получения статистики (используется в JS)"""
    response = make_fastapi_request('GET', '/documents/stats')
    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({
            'total': 42,
            'total_size': 156.8 * 1024 * 1024,
            'recent_uploads': 5
        })

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы успешно вышли из системы', 'info')
    return redirect(url_for('login'))

# Error handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001, host='0.0.0.0')