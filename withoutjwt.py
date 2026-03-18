from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime
import re

print("🔥🔥🔥 FLASK APP IS STARTING 🔥🔥🔥")
print("Checking if /api/todos route exists...")

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///todo.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

bcrypt = Bcrypt(app)
db = SQLAlchemy(app)

# Model
class Todo(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    desc = db.Column(db.String(500), nullable=False)
    datetime = db.Column(db.DateTime, default=datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def to_dict(self):
        return {
            'sno': self.sno,
            'title': self.title,
            'desc': self.desc,
            'datetime': self.datetime.isoformat() if self.datetime else None,
        }

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    todos = db.relationship('Todo', backref='user', lazy=True)
    
    def set_password(self, password): 
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

# Create tables
with app.app_context():
    db.create_all()

# ---------- AUTH ROUTES ----------
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Missing data'}), 400

    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if not username or not email or not password:
        return jsonify({'error': 'All fields required'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'error': 'Username already exists'}), 409
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        return jsonify({'error': 'Invalid email'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already exists'}), 409

    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': 'User created successfully'}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    print("📥 Login data received:", data)

    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(username=username).first()
    
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid credentials'}), 401

    # Return user data WITHOUT token
    return jsonify({
        'user_id': user.id,
        'username': user.username
    }), 200

# ---------- TODO ROUTES (NO JWT) ----------
@app.route("/api/todos", methods=['GET'])
def get_todos():
    print("✅✅✅ GET_TODOS IS BEING CALLED ✅✅✅")
    # Get user_id from query parameter instead of token
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    
    print(f"User ID: {user_id}")
    
    todos = Todo.query.filter_by(user_id=user_id).all()
    print(f"Found {len(todos)} todos")
    
    todos_list = [todo.to_dict() for todo in todos]
    return jsonify({"todos": todos_list}), 200

@app.route("/api/todos/<int:sno>", methods=['GET'])
def get_todo(sno):
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    
    todo = Todo.query.filter_by(sno=sno, user_id=user_id).first()
    if not todo:
        return jsonify({'error': 'todo not found'}), 404
    
    return jsonify(todo.to_dict()), 200

@app.route("/api/todos", methods=['POST'])
def create_todo():
    print("🔵🔵🔵 CREATE_TODO CALLED 🔵🔵🔵")
    data = request.get_json()
    
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    
    if not data or not data.get('title'):
        return jsonify({'error': 'Title is required'}), 400
    
    todo = Todo(
        title=data.get('title'),
        desc=data.get('desc', ''),
        user_id=user_id
    )
    db.session.add(todo)
    db.session.commit()
    
    return jsonify(todo.to_dict()), 201

@app.route("/api/todos/<int:sno>", methods=['PUT'])
def update_todo(sno):
    data = request.get_json()
    user_id = data.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    
    todo = Todo.query.filter_by(sno=sno, user_id=user_id).first()
    if not todo:
        return jsonify({'error': 'todo not found'}), 404
    
    if 'title' in data:
        todo.title = data.get('title')
    if 'desc' in data:
        todo.desc = data.get('desc')
    db.session.commit()
    
    return jsonify(todo.to_dict()), 200

@app.route('/api/delete/<int:sno>', methods=['DELETE'])
def delete_todo(sno):
    user_id = request.args.get('user_id')
    if not user_id:
        return jsonify({'error': 'user_id required'}), 400
    
    todo = Todo.query.filter_by(sno=sno, user_id=user_id).first()
    if not todo:
        return jsonify({'error': 'todo not found'}), 404
    
    db.session.delete(todo)
    db.session.commit()
    return '', 200

if __name__ == "__main__":
    app.run(debug=True, port=8000)