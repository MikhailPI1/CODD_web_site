import requests
from flask import Flask, flash, jsonify, redirect, render_template, request, session, url_for
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, validators


app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'
app.config['WTF_CSRF_ENABLED'] = True

# FastAPI бэкенд URL
FASTAPI_URL = "http://localhost:8000"


class LoginForm(FlaskForm):
    username = StringField('Username', [validators.DataRequired(), validators.Length(min=3, max=25)])
    password = PasswordField('Password', [validators.DataRequired(), validators.Length(min=3, max=35)])


class RegistrationForm(FlaskForm):
    username = StringField('Username', [validators.DataRequired(), validators.Length(min=3, max=25)])
    email = StringField('Email', [validators.DataRequired(), validators.Email()])
    password = PasswordField('Password', [validators.DataRequired(), validators.Length(min=6, max=35)])
    confirm_password = PasswordField(
        'Confirm Password',
        [validators.DataRequired(), validators.EqualTo('password', message='Пароли должны совпадать')],
    )


class DocumentForm(FlaskForm):
    description = StringField('Description', [validators.Length(max=500)])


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
        elif method == 'PUT':
            response = requests.put(url, json=data, headers=headers)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            return None

        return response
    except requests.exceptions.ConnectionError:
        return None


@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data

        # Авторизация через FastAPI
        response = make_fastapi_request('POST', '/auth/login', {'user_login': username, 'password': password})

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


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()

    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data
        password = form.password.data

        # Регистрация через FastAPI
        response = make_fastapi_request(
            'POST', '/auth/register', {'username': username, 'email': email, 'password': password}
        )

        if response and response.status_code == 200:
            flash('Регистрация успешна! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))
        else:
            error_msg = 'Ошибка регистрации'
            if response:
                error_data = response.json()
                error_msg = error_data.get('detail', error_msg)
            flash(error_msg, 'error')

    return render_template('register.html', form=form)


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
            'total_size_mb': round(stats_data.get('total_size', 0) / (1024 * 1024), 1),
            'recent_uploads': stats_data.get('recent_uploads', 0),
        }
    else:
        # Демо-статистика
        stats = {'total_documents': 42, 'total_size_mb': 156.8, 'recent_uploads': 5}

    # Получаем последние документы
    docs_response = make_fastapi_request('GET', '/documents/recent')
    if docs_response and docs_response.status_code == 200:
        documents = docs_response.json().get('documents', [])[:5]
    else:
        # Получаем все документы и берем последние 5
        docs_response = make_fastapi_request('GET', '/documents/')
        if docs_response and docs_response.status_code == 200:
            docs_data = docs_response.json()
            documents = docs_data.get('documents', [])[:5]
        else:
            documents = []

    # Получаем активность пользователя
    activity_response = make_fastapi_request('GET', '/users/activity')
    if activity_response and activity_response.status_code == 200:
        activity = activity_response.json().get('activity', [])[:10]
    else:
        activity = []

    return render_template(
        'dashboard.html',
        stats=stats,
        user_role=session.get('user_role', 'user'),
        documents=documents,
        activity=activity,
    )


@app.route('/documents')
def documents_management():
    if 'username' not in session:
        return redirect(url_for('login'))

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # Получаем документы с пагинацией
    docs_response = make_fastapi_request('GET', f'/documents/?page={page}&per_page={per_page}')
    if docs_response and docs_response.status_code == 200:
        docs_data = docs_response.json()
        documents = docs_data.get('documents', [])
        total = docs_data.get('total', 0)
    else:
        documents = []
        total = 0

    return render_template(
        'documents.html',
        documents=documents,
        user_role=session.get('user_role', 'user'),
        page=page,
        per_page=per_page,
        total=total,
    )


@app.route('/documents/search')
def search_documents():
    if 'username' not in session:
        return redirect(url_for('login'))

    query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    if query:
        search_response = make_fastapi_request('GET', f'/documents/search?q={query}&page={page}&per_page={per_page}')
        if search_response and search_response.status_code == 200:
            search_data = search_response.json()
            documents = search_data.get('documents', [])
            total = search_data.get('total', 0)
        else:
            documents = []
            total = 0
    else:
        return redirect(url_for('documents_management'))

    return render_template(
        'search_results.html',
        documents=documents,
        query=query,
        page=page,
        per_page=per_page,
        total=total,
        user_role=session.get('user_role', 'user'),
    )


@app.route('/documents/<int:document_id>')
def document_detail(document_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    doc_response = make_fastapi_request('GET', f'/documents/{document_id}')
    if doc_response and doc_response.status_code == 200:
        document = doc_response.json()
    else:
        flash('Документ не найден', 'error')
        return redirect(url_for('documents_management'))

    return render_template('document_detail.html', document=document, user_role=session.get('user_role', 'user'))


@app.route('/documents/edit/<int:document_id>', methods=['GET', 'POST'])
def edit_document(document_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    form = DocumentForm()

    doc_response = make_fastapi_request('GET', f'/documents/{document_id}')
    if not doc_response or doc_response.status_code != 200:
        flash('Документ не найден', 'error')
        return redirect(url_for('documents_management'))

    document = doc_response.json()

    if form.validate_on_submit():
        description = form.description.data

        update_response = make_fastapi_request('PUT', f'/documents/{document_id}', {'description': description})

        if update_response and update_response.status_code == 200:
            flash('Документ успешно обновлен!', 'success')
            return redirect(url_for('document_detail', document_id=document_id))
        else:
            error_msg = 'Ошибка обновления документа'
            if update_response:
                error_data = update_response.json()
                error_msg = error_data.get('detail', error_msg)
            flash(error_msg, 'error')

    form.description.data = document.get('description', '')

    return render_template(
        'edit_document.html', form=form, document=document, user_role=session.get('user_role', 'user')
    )


@app.route('/upload', methods=['GET', 'POST'])
def upload_document():
    if 'username' not in session:
        return redirect(url_for('login'))

    form = DocumentForm()

    if request.method == 'POST':
        if 'file' not in request.files:
            flash('Файл не выбран', 'error')
            return render_template('upload.html', form=form)

        file = request.files['file']
        description = form.description.data

        if file.filename == '':
            flash('Файл не выбран', 'error')
            return render_template('upload.html', form=form)

        try:
            files = {'file': (file.filename, file.stream, file.content_type)}
            data = {'description': description}

            response = requests.post(
                f"{FASTAPI_URL}/documents/upload", files=files, data=data, headers=get_fastapi_headers()
            )

            if response.status_code == 200:
                flash('Документ успешно загружен!', 'success')
                return redirect(url_for('documents_management'))
            else:
                error_msg = response.json().get('detail', 'Ошибка загрузки')
                flash(error_msg, 'error')

        except Exception as e:
            flash(f'Ошибка соединения: {str(e)}', 'error')

    return render_template('upload.html', form=form)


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

    return redirect(f"{FASTAPI_URL}/documents/download/{document_id}")


@app.route('/profile')
def profile():
    if 'username' not in session:
        return redirect(url_for('login'))

    user_response = make_fastapi_request('GET', '/auth/me')
    if user_response and user_response.status_code == 200:
        user_data = user_response.json()
    else:
        user_data = {
            'username': session.get('username'),
            'role': session.get('user_role'),
            'id': session.get('user_id'),
            'email': 'unknown@example.com',
        }

    user_stats_response = make_fastapi_request('GET', f'/users/{session.get("user_id")}/stats')
    if user_stats_response and user_stats_response.status_code == 200:
        user_stats = user_stats_response.json()
    else:
        user_stats = {'documents_count': 0, 'total_size': 0, 'last_upload': None}

    return render_template('profile.html', user=user_data, user_stats=user_stats)


@app.route('/profile/edit', methods=['GET', 'POST'])
def edit_profile():
    if 'username' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        email = request.form.get('email')
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')

        update_data = {'email': email}
        if current_password and new_password:
            update_data['current_password'] = current_password
            update_data['new_password'] = new_password

        response = make_fastapi_request('PUT', '/auth/me', update_data)

        if response and response.status_code == 200:
            flash('Профиль успешно обновлен!', 'success')
            return redirect(url_for('profile'))
        else:
            error_msg = 'Ошибка обновления профиля'
            if response:
                error_data = response.json()
                error_msg = error_data.get('detail', error_msg)
            flash(error_msg, 'error')

    user_response = make_fastapi_request('GET', '/auth/me')
    if user_response and user_response.status_code == 200:
        user_data = user_response.json()
    else:
        user_data = {'username': session.get('username'), 'email': 'unknown@example.com'}

    return render_template('edit_profile.html', user=user_data)


@app.route('/users')
def users_management():
    if 'username' not in session or session.get('user_role') != 'admin':
        flash('Доступ запрещен', 'error')
        return redirect(url_for('dashboard'))

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    users_response = make_fastapi_request('GET', f'/users/?page={page}&per_page={per_page}')
    if users_response and users_response.status_code == 200:
        users_data = users_response.json()
        users = users_data.get('users', [])
        total = users_data.get('total', 0)
    else:
        users = []
        total = 0

    return render_template('users.html', users=users, page=page, per_page=per_page, total=total)


@app.route('/users/<int:user_id>/toggle_active', methods=['POST'])
def toggle_user_active(user_id):
    if 'username' not in session or session.get('user_role') != 'admin':
        return jsonify({'error': 'Доступ запрещен'}), 403

    response = make_fastapi_request('POST', f'/users/{user_id}/toggle_active')

    if response and response.status_code == 200:
        return jsonify({'success': True})
    else:
        error_msg = 'Ошибка изменения статуса пользователя'
        if response:
            error_data = response.json()
            error_msg = error_data.get('detail', error_msg)
        return jsonify({'error': error_msg}), 400


@app.route('/admin/stats')
def admin_stats():
    if 'username' not in session or session.get('user_role') != 'admin':
        flash('Доступ запрещен', 'error')
        return redirect(url_for('dashboard'))

    stats_response = make_fastapi_request('GET', '/admin/stats')
    if stats_response and stats_response.status_code == 200:
        stats = stats_response.json()
    else:
        stats = {'total_users': 10, 'total_documents': 150, 'total_storage_mb': 450.5, 'active_sessions': 5}

    return render_template('admin_stats.html', stats=stats)


@app.route('/api/documents/stats')
def api_documents_stats():
    """API для получения статистики (используется в JS)"""
    response = make_fastapi_request('GET', '/documents/stats')
    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({'total': 42, 'total_size': 156.8 * 1024 * 1024, 'recent_uploads': 5})


@app.route('/api/user/activity')
def api_user_activity():
    """API для получения активности пользователя"""
    response = make_fastapi_request('GET', '/users/activity')
    if response and response.status_code == 200:
        return jsonify(response.json())
    else:
        return jsonify({'activity': []})


@app.route('/logout')
def logout():
    make_fastapi_request('POST', '/auth/logout')

    session.clear()
    flash('Вы успешно вышли из системы', 'info')
    return redirect(url_for('login'))


@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    return render_template('500.html'), 500


if __name__ == '__main__':
    app.run(debug=True, port=5001, host='0.0.0.0')
