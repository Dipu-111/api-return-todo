
from flask import Flask,  request,  jsonify
from flask_sqlalchemy import SQLAlchemy

from flask_bcrypt import Bcrypt

from datetime import datetime, timedelta
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
import re
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI']= "sqlite:///todo.db"
# app.config['SQLALCHEMY_DATABASE_URI']= False
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'jhvlhdbfvkj;s akjsdbv adf sj s ;jf jf sk dk '  # Change in production!
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=1)
app.config['JWT_COOKIE_CSRF_PROTECT'] = False
app.config['JWT_CSRF_CHECK_FORM'] = False


jwt = JWTManager(app)
bcrypt = Bcrypt(app)
db = SQLAlchemy(app)

# model
class Todo(db.Model):
  
         
    sno = db.Column(db.Integer , primary_key=True)
    title = db.Column(db.String(200), nullable = False)
    desc = db.Column(db.String(500), nullable = False)
    datetime = db.Column(db.DateTime, default= datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
#     completed = db.Column(db.Boolean, default = False)
       #creating a dictoniary type to return in json and will work for all the request
    def to_dict(self):
         return{
            'sno': self.sno,
            'title':self.title,
            'desc':self.desc,
            'datetime':self.datetime.isoformat() if self.datetime else None,
       #      'completed':self.completed
       }




class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    todos = db.relationship('Todo', backref='user', lazy=True)
    
    def set_password(self, password): 
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')  # FIXED
        
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash,password)

# creating tables
with app.app_context():
     db.create_all()

# creating the register api

# ---------- AUTH ROUTES ----------
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Missing data'}), 400

    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    # Basic validation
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

    # Store password as plain text (simple)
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

    print(f"🔍 Looking for user: {username}")
    user = User.query.filter_by(username=username).first()
    
    print(f"👤 User found: {user}")
    
    if user:
        print(f"🔑 Stored hash: {user.password_hash}")
        print(f"✅ Password check: {user.check_password(password)}")
    
    if not user or not user.check_password(password):
       
        return jsonify({'error': 'Invalid credentials'}), 401
    

    access_token = create_access_token(identity=str(user.id))
    print("✅ Login successful, token created")
    
    return jsonify({
        'access_token': access_token,
        'user_id': user.id,
        'username': user.username
    }), 200
@app.route('/api/profile', methods=['GET'])
@jwt_required()
def profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email
    }), 200


# returning tha api all todos
@app.route("/api/todos", methods=['GET'])
@jwt_required()

def get_todos():
       
       user_id = get_jwt_identity()
       todos = Todo.query.filter_by(user_id=user_id).all() 
       todos_list =[todo.to_dict() for todo in todos]
       return jsonify({
        
           
         "todos":   todos_list

       })  , 200 

# get single todos
@app.route("/api/todos/<int:sno>", methods=['GET'])
@jwt_required()

def get_todo(sno):
    #    user_id = get_jwt_identity()
       
       todo = Todo.query.get(sno) 
       if not todo:
             return jsonify({'error':'todo not found'}),404
       todo_one =[todo.to_dict()]
       return jsonify({
           
          "todo":   (todo_one )

       })  , 200 
# create new todo
@app.route("/api/todos", methods=['POST'])
@jwt_required()

def create_todo():
       print("🔵🔵🔵 CREATE_TODO CALLED 🔵🔵🔵")
       print(f"Request headers: {dict(request.headers)}")
       print(f"Request data: {request.get_json()}")
       user_id = get_jwt_identity()
       
       # Get JSON data from request body
       data = request.get_json()
      
       if not data or not data.get('title'):
             return jsonify({
                   'error':'Title is required'
             }), 400
         # Create new todo object
       todo = Todo(
             title= data.get('title'),
             desc= data.get('desc',''),
              user_id=user_id #if not desc then use empty    
       )
       # adding the todo in the table
       db.session.add(todo)
       db.session.commit()
      
       return jsonify( todo.to_dict())  , 201 

# updating the todo
@app.route("/api/todos/<int:sno>", methods=['PUT'])
@jwt_required()

def update_todo(sno):
      user_id = get_jwt_identity()

      
      todo = Todo.query.filter_by(sno=sno, user_id=user_id).first()
      if not todo:
            return jsonify({'error':"todo not found"}), 404
      data = request.get_json()
      #changing the data having fields only
      if 'title' in data:
           todo.title = data.get('title')
      if 'desc' in data:
            todo.desc = data.get('desc')     
      db.session.commit()
      
      return jsonify(todo.to_dict()), 200 

# deleting the todo
@app.route('/api/delete/<int:sno>',methods=['DELETE'])
@jwt_required()

def delete_todo(sno):
      user_id = get_jwt_identity()

      todo= Todo.query.filter_by(sno=sno, user_id=user_id).first()
      if not todo:
            return jsonify({'error':"todo not found"}), 404
      db.session.delete(todo)
      db.session.commit()
      return '', 200





if __name__ =="__main__":
        app.run(debug=True, port=8000)
        
