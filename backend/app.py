from flask import Flask, request, jsonify
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask_cors import CORS
import config
import bcrypt

# app define 
app = Flask(__name__)
CORS(app)
# ✅ config
app.config['MYSQL_HOST'] = config.MYSQL_HOST
app.config['MYSQL_USER'] = config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = config.MYSQL_PASSWORD
app.config['MYSQL_DB'] = config.MYSQL_DB
app.config['JWT_SECRET_KEY'] = 'super-secret-key'

mysql = MySQL(app)
jwt = JWTManager(app)

# Home route
@app.route('/')
def home():
    return "Database connected successfully!"

# Register API
@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    hashed_pw = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt())

    cursor = mysql.connection.cursor()
    cursor.execute(
        "INSERT INTO users (name, email, password, skills) VALUES (%s, %s, %s, %s)",
        (data['name'], data['email'], hashed_pw, data['skills'])
    )
    mysql.connection.commit()
    cursor.close()

    return jsonify({"message": "User registered successfully"})

# Login API 
@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM users WHERE email=%s", (data['email'],))
    user = cursor.fetchone()

    if user:
        stored_password = user[3].encode('utf-8')

        if bcrypt.checkpw(data['password'].encode('utf-8'), stored_password):
            token = create_access_token(identity=data['email'])
            return jsonify({"token": token})

    return jsonify({"message": "Invalid credentials"}), 401

@app.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    current_user = get_jwt_identity()
    return jsonify({"message": f"Welcome {current_user}"})

@app.route('/recommend/<int:user_id>', methods=['GET'])
@jwt_required()
def recommend(user_id):
    cursor = mysql.connection.cursor()

    # user skills
    cursor.execute("SELECT skills FROM users WHERE id=%s", (user_id,))
    user = cursor.fetchone()

    if not user:
        return jsonify({"message": "User not found"}), 404

    user_skills = set(user[0].split(','))

    # jobs fetch
    cursor.execute("SELECT id, title, skills FROM jobs")
    jobs = cursor.fetchall()

    recommendations = []

    for job in jobs:
        job_skills = set(job[2].split(','))

        match = len(user_skills.intersection(job_skills))
        score = match / len(job_skills)

        recommendations.append({
            "job_id": job[0],
            "title": job[1],
            "score": score
        })

    # sort by score
    recommendations.sort(key=lambda x: x['score'], reverse=True)

    return jsonify(recommendations)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)