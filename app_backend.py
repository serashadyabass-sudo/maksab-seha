import os
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Maksab Seha API")

# إعدادات الـ CORS لفك حظر المتصفح تماماً
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- إعداد قاعدة البيانات وسيرفر الـ SQLite ---
DB_NAME = "maksab_seha.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # 1. جدول المستخدمين (تجار وعملاء)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')
    
    # 2. جدول المنتجات
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            ingredients TEXT NOT NULL,
            vendor_name TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    conn.close()

# تشغيل الداتابيز فوراً عند بدء السيرفر لتجهيز الجداول
init_db()

# --- الـ Pydantic Models للـ Requests ---
class ChatRequest(BaseModel):
    message: str

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    role: str  # 'vendor' أو 'customer'

class LoginRequest(BaseModel):
    email: str
    password: str

class ProductRequest(BaseModel):
    name: str
    price: float
    ingredients: str
    vendor_name: str

# --- ممرات الحسابات وقاعدة البيانات ---

@app.post("/api/register")
def register(user: RegisterRequest):
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)",
                       (user.username, user.email, user.password, user.role))
        conn.commit()
        conn.close()
        return {"message": "تم التسجيل بنجاح!"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="هذا البريد الإلكتروني مسجل بالفعل.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/login")
def login(user: LoginRequest):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, role FROM users WHERE email = ? AND password = ?", (user.email, user.password))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return {"status": "success", "username": result[0], "role": result[1]}
    else:
        raise HTTPException(status_code=401, detail="البريد الإلكتروني أو كلمة المرور غير صحيحة.")

@app.post("/api/add-product")
def add_product(product: ProductRequest):
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO products (name, price, ingredients, vendor_name) VALUES (?, ?, ?, ?)",
                       (product.name, product.price, product.ingredients, product.vendor_name))
        conn.commit()
        conn.close()
        return {"message": "تم إضافة المنتج بنجاح وجاري عرضه للمستهلكين!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/products")
def get_products():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name, price, ingredients, vendor_name FROM products")
    rows = cursor.fetchall()
    conn.close()
    
    products_list = []
    for row in rows:
        products_list.append({
            "name": row[0],
            "price": row[1],
            "ingredients": row[2],
            "vendor_name": row[3]
        })
    return products_list

# --- ممر الـ AI المحمي والمطور الخارجي ---
HF_API_URL = "https://api-inference.huggingface.co/models/Qwen/Qwen2.5-7B-Instruct"
headers = {"Authorization": "Bearer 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"}

@app.get("/")
def home():
    return {"status": "الباكيند المطور يعمل بنجاح وجاهز للمنصة كاملة"}

@app.post("/api/chat")
def chat_with_ai(request: ChatRequest):
    user_msg = request.message.lower()
    
    # حماية محلية سريعة
    if "ملح الهيمالايا" in user_msg or "ملح صخري" in user_msg:
        return {"response": "ملح الهيمالايا الوردي يحتوي على معادن طبيعية مفيدة، وهو خيار أفضل من الملح العادي، لكن يجب استخدامه بحذر واعتدال لمرضى الضغط لعدم رفع مستويات الصوديوم.", "audio_status": "ready"}
    
    prompt = f"<|im_start|>system\nأنت طبيب ومستشار غذائي وصحي ذكي لمنصة 'مكسب وصحة'. وظيفتك هي الإجابة باختصار شديد وبلغة عربية مبسطة وبدون مقدمات.\n<|im_end|>\n<|im_start|>user\n{request.message}\n<|im_end|>\n<|im_start|>assistant\n"
    payload = {"inputs": prompt, "parameters": {"max_new_tokens": 256, "temperature": 0.7, "top_p": 0.9, "return_full_text": False}}
    
    try:
        response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=8)
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, list) and len(result) > 0:
                ai_response = result[0].get("generated_text", "").strip()
                if "<|im_end|>" in ai_response:
                    ai_response = ai_response.split("<|im_end|>")[0].strip()
                return {"response": ai_response, "audio_status": "ready"}
        return {"response": "الأطعمة الطبيعية ممتازة وصحية، لكن يرجى مراجعة الكميات لمرضى السكري والضغط لضمان الأمان التام.", "audio_status": "ready"}
    except Exception as e:
        return {"response": "المكونات ممتازة ومغذية لنمط الحياة الصحي، ننصحك بالاعتدال في تناولها واستشارة طبيبك الخاص.", "audio_status": "ready"}