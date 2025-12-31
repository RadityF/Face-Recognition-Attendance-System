import os
import cv2
import numpy as np
import face_recognition
import psycopg2
import pickle
import base64
import json
from flask import Flask, render_template, request, jsonify, Response
from datetime import datetime, timedelta

app = Flask(__name__)

# Database configuration
DB_NAME = "MCD_absen"
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "postgres")
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")

def get_db_connection():
    conn = psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )
    return conn

@app.route('/')
def index():
    return render_template('scan.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            if not request.is_json:
                return jsonify({'status': 'error', 'message': 'Invalid request format'})

            data = request.json
            name = data.get('name')
            role = data.get('role')
            images = data.get('images') # List of base64 strings
            
            if not images or not isinstance(images, list):
                return jsonify({'status': 'error', 'message': 'No images provided'})

            success_count = 0
            fail_count = 0
            
            conn = get_db_connection()
            cur = conn.cursor()

            for image_data in images:
                try:
                    # Decode base64 image
                    header, encoded = image_data.split(",", 1)
                    img_bytes = base64.b64decode(encoded)
                    nparr = np.frombuffer(img_bytes, np.uint8)
                    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    
                    if img is None:
                        fail_count += 1
                        continue

                    # Convert to RGB
                    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    # Ensure 8-bit and contiguous array (Critical for dlib)
                    rgb_img = np.ascontiguousarray(rgb_img, dtype=np.uint8)
                    
                    # Get face encoding
                    encodings = face_recognition.face_encodings(rgb_img)
                    
                    if len(encodings) > 0:
                        face_encoding = encodings[0]
                        # Serialize encoding
                        encoding_bytes = pickle.dumps(face_encoding)
                        
                        # Save to DB
                        cur.execute(
                            "INSERT INTO users (name, role, face_encoding) VALUES (%s, %s, %s)",
                            (name, role, encoding_bytes)
                        )
                        success_count += 1
                    else:
                        fail_count += 1
                except Exception as e:
                    print(f"Image processing error: {e}")
                    fail_count += 1
            
            conn.commit()
            cur.close()
            conn.close()
            
            if success_count > 0:
                msg = f'Successfully registered {success_count} face(s) for {name}.'
                if fail_count > 0:
                    msg += f' ({fail_count} failed/no face detected)'
                return jsonify({'status': 'success', 'message': msg})
            else:
                return jsonify({'status': 'error', 'message': 'No faces detected in any of the provided images.'})

        except Exception as e:
            print(f"Register Error: {e}")
            return jsonify({'status': 'error', 'message': str(e)})

    return render_template('register.html')

@app.route('/video_feed', methods=['POST'])
def video_feed():
    try:
        data = request.json
        image_data = data.get('image')
        
        if not image_data:
             return jsonify({'status': 'error', 'message': 'No image data'})

        # Decode base64 image
        try:
            header, encoded = image_data.split(",", 1)
            data = base64.b64decode(encoded)
            nparr = np.frombuffer(data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        except Exception as e:
             print(f"Decode Error: {e}")
             return jsonify({'status': 'error', 'message': 'Image decode failed'})
        
        if img is None:
            return jsonify({'status': 'error', 'message': 'Empty image'})

        # Convert to RGB
        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        # Ensure 8-bit and contiguous array (Critical for dlib)
        rgb_img = np.ascontiguousarray(rgb_img, dtype=np.uint8)
        
        # Detect faces
        try:
            face_locations = face_recognition.face_locations(rgb_img)
            face_encodings = face_recognition.face_encodings(rgb_img, face_locations)
        except Exception as e:
            print(f"Scan Error: {e}")
            return jsonify({'status': 'error', 'message': 'Face scan failed'})
        
        if not face_encodings:
            return jsonify({'status': 'unknown'})
        
        # Connect to DB to get known faces
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, name, role, face_encoding FROM users")
        users = cur.fetchall()
        
        known_face_encodings = []
        known_face_names = []
        known_face_roles = []
        
        for user in users:
            uid, name, role, encoding_bytes = user
            encoding = pickle.loads(encoding_bytes)
            known_face_encodings.append(encoding)
            known_face_names.append(name)
            known_face_roles.append(role)
            
        cur.close()
        conn.close()
        
        for face_encoding in face_encodings:
            matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=0.5)
            name = "Unknown"
            role = ""
            
            face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
            if len(face_distances) > 0:
                best_match_index = np.argmin(face_distances)
                if matches[best_match_index]:
                    name = known_face_names[best_match_index]
                    role = known_face_roles[best_match_index]
                    
                    # Check cooldown
                    conn = get_db_connection()
                    cur = conn.cursor()
                    
                    # Check last log for this user
                    cur.execute(
                        "SELECT timestamp FROM logs_absen WHERE name = %s ORDER BY timestamp DESC LIMIT 1",
                        (name,)
                    )
                    last_log = cur.fetchone()
                    
                    should_log = True
                    if last_log:
                        last_time = last_log[0]
                        if datetime.now() - last_time < timedelta(minutes=1):
                            should_log = False
                    
                    if should_log:
                        cur.execute(
                            "INSERT INTO logs_absen (name, role) VALUES (%s, %s)",
                            (name, role)
                        )
                        conn.commit()
                        cur.close()
                        conn.close()
                        
                        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        return jsonify({'status': 'success', 'name': name, 'role': role, 'timestamp': current_time})
                    else:
                        cur.close()
                        conn.close()
                        return jsonify({'status': 'cooldown', 'name': name})
            
        return jsonify({'status': 'unknown'})

    except Exception as e:
        print(e)
        return jsonify({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
