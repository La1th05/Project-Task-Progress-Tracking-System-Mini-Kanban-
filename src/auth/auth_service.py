from src.db import transaction
import sqlite3
import secrets
import hashlib
import hmac

PBKDF2_ITERATIONS = 100000
ROLE_LEADER = "Project Leader"
ROLE_MEMBER = "Team Member"
VALID_ROLES = (ROLE_LEADER, ROLE_MEMBER)

def Hash_passwords(password):
    if not password or len(password)<6:
        raise ValueError("Password must be at least 6 characters long.")
    #return a randome text in hexadeceimal 
    salt=secrets.token_hex(16)
    #applying PBKDF2 algo
    digest=hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS
    ).hex()
    #return algo,iterations number, salt value , and encryption result
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest}"
    
def verfiy_password(password,stored_hash):
    #to check the user password with the password saved to the database
    try:
        algo, iter_str,salt,excepted_digest=stored_hash.split("$",3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except ValueError:
        return False
    actual_digest=hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()
    return hmac.compare_digest(actual_digest,excepted_digest)

def _clean_user(row):
    #remove the password hash before retrive user data
    return {
        "id":row["id"],
        "full_name":row["full_name"],
        "email":row["email"],
        "role":row["role"],
    }
def register_user(
    conn,
    full_name,
    email,
    role,
    password):
    clean_name=full_name.strip()
    clean_email=email.strip()
    #checks the user data 
    if not clean_name:
        raise ValueError("Full name is required.")
    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValueError("A valid email address is required.")
    if role not in VALID_ROLES:
        raise ValueError(f"Role must be one of: {', '.join(VALID_ROLES)}.")
    password_hash=Hash_passwords(password)
    try:
        with transaction(conn):
            cur=conn.execute(
                """
                INSERT INTO users (full_name,email,password_hash,role)
                VALUES (?,?,?,?)
                """,(clean_name,clean_email,password_hash,role)
            )
            user_id=int(cur.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ValueError("An account with this email already exists.") from exc
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _clean_user(row)

def login(conn, email, password):
    clean_email=email.strip().lower()
    
    if not clean_email or not password:
        raise ValueError("Invalid email or password. Try again.")
    
    row = conn.execute(
    "SELECT id, full_name, email, password_hash, role FROM users WHERE lower(email) = ?",
    (clean_email,),).fetchone()
    
    if row is None or not verfiy_password(password,row["password_hash"]):
        raise ValueError("Invalid email or password. Try again.")
    
    user=_clean_user(row)
    user["redirect_to"]= "dashboard" if user["role"] == ROLE_LEADER else "board"
    
    return user

def require_authenticated(current_user):
    #to check if the users session ends
    if not current_user or "id" not in current_user or current_user.get("role") not in VALID_ROLES:
        raise ValueError("Authentication required. Please sign in.")
    return current_user

def require_leader (current_user):
    #to check if the task is eligible for the user
    user= require_authenticated(current_user)
    if user["role"] != ROLE_LEADER:
        raise ValueError("Action restricted to Project Leader only.")
    return user

def list_user(conn,current_user):
    #list all the availble users
    require_authenticated(current_user)
    row=conn.execute(
        "SELECT id,full_name,email,role FROM users ORDER BY full_name"
    ).fetchall()
    return [_clean_user(r)for r in row]
