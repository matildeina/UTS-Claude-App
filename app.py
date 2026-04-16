import os
import boto3
import pymysql
from flask import Flask, render_template, request, redirect
from dotenv import load_dotenv

load_dotenv() # Mengambil variabel dari file .env

app = Flask(__name__)

# --- KONFIGURASI CLOUD (DIAMBIL DARI ENV) ---
S3_BUCKET = os.getenv('S3_BUCKET_NAME')
S3_REGION = os.getenv('S3_REGION')
DB_HOST = os.getenv('DB_HOST')
DB_USER = os.getenv('DB_USER')
DB_PASS = os.getenv('DB_PASS')
DB_NAME = os.getenv('DB_NAME')

# --- FUNGSI DATABASE (RDS) ---
def get_db_connection():
    return pymysql.connect(
        host=DB_HOST, user=DB_USER, password=DB_PASS,
        database=DB_NAME, cursorclass=pymysql.cursors.DictCursor
    )

# --- HALAMAN UTAMA (FITUR 1: LIST DATA) ---
@app.route('/')
def index():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM reports") # Pastikan tabel ini ada di RDS nanti
        data = cursor.fetchall()
    conn.close()
    return render_template('index.html', reports=data)

# --- FITUR UPLOAD KE S3 (FITUR 2 & 3) ---
@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return "Tidak ada file"
    
    file = request.files['file']
    description = request.form.get('description')

    if file:
        # 1. Upload ke S3
        s3 = boto3.client('s3')
        s3.upload_fileobj(file, S3_BUCKET, file.filename)
        file_url = f"https://{S3_BUCKET}.s3.{S3_REGION}.amazonaws.com/{file.filename}"

        # 2. Simpan URL dan Deskripsi ke RDS
        conn = get_db_connection()
        with conn.cursor() as cursor:
            sql = "INSERT INTO reports (description, image_url) VALUES (%s, %s)"
            cursor.execute(sql, (description, file_url))
        conn.commit()
        conn.close()

        return redirect('/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)