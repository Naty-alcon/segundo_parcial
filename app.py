from flask import Flask, render_template, request, redirect, session, g
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)
app.secret_key = 'clave_secreta_segura'
DATABASE = 'blog.db'

# -------------------- Conexión a la base de datos --------------------
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

# -------------------- Registro --------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        try:
            db.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                       (username, generate_password_hash(password)))
            db.commit()
            return redirect('/login')
        except sqlite3.IntegrityError:
            return "El nombre de usuario ya está registrado."
    return render_template('register.html')

# -------------------- Login --------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/dashboard')
        else:
            return "Credenciales incorrectas."
    return render_template('login.html')

# -------------------- Logout --------------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# -------------------- Página principal --------------------
@app.route('/')
def index():
    db = get_db()
    posts = db.execute('''
        SELECT posts.*, users.username FROM posts
        JOIN users ON posts.user_id = users.id
        ORDER BY posts.created_at DESC
    ''').fetchall()
    return render_template('index.html', posts=posts)

# -------------------- Dashboard --------------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    db = get_db()
    user_posts = db.execute('SELECT * FROM posts WHERE user_id = ?', (session['user_id'],)).fetchall()
    return render_template('dashboard.html', user_posts=user_posts)

# -------------------- Crear Post --------------------
@app.route('/create_post', methods=['POST'])
def create_post():
    if 'user_id' not in session:
        return redirect('/login')
    title = request.form['title']
    content = request.form['content']
    db = get_db()
    db.execute('INSERT INTO posts (title, content, user_id) VALUES (?, ?, ?)',
               (title, content, session['user_id']))
    db.commit()
    return redirect('/dashboard')

# -------------------- Editar Post --------------------
@app.route('/edit_post/<int:id>', methods=['GET', 'POST'])
def edit_post(id):
    if 'user_id' not in session:
        return redirect('/login')
    db = get_db()
    post = db.execute('SELECT * FROM posts WHERE id = ? AND user_id = ?', (id, session['user_id'])).fetchone()
    if not post:
        return "No autorizado."
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        db.execute('UPDATE posts SET title = ?, content = ? WHERE id = ?', (title, content, id))
        db.commit()
        return redirect('/dashboard')
    return render_template('edit_post.html', post=post)

# -------------------- Eliminar Post --------------------
@app.route('/delete_post/<int:id>')
def delete_post(id):
    if 'user_id' not in session:
        return redirect('/login')
    db = get_db()
    db.execute('DELETE FROM posts WHERE id = ? AND user_id = ?', (id, session['user_id']))
    db.commit()
    return redirect('/dashboard')

# -------------------- Ejecutar la app --------------------
if __name__ == '__main__':
    app.run(debug=True)