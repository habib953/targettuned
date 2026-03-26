import sqlite3
import os

DB_FILE = "targettuned.db"

def show_users():
    if not os.path.exists(DB_FILE):
        print("Database not found. Make sure the server has been run at least once.")
        return

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    try:
        c.execute("SELECT user_id, email, password_hash, plan, subscription_status, last_reset FROM users")
        users = c.fetchall()
    except sqlite3.OperationalError:
        print("Error reading users table. Make sure the database is migrated.")
        conn.close()
        return
        
    conn.close()
    
    print("\n" + "=" * 80)
    print(f"{'USER ID':<15} | {'EMAIL':<25} | {'PLAN':<8} | {'STATUS':<10} | {'AUTH METHOD'}")
    print("=" * 80)
    
    if not users:
        print("No users registered yet.")
    else:
        for u in users:
            user_id = u[0]
            email = str(u[1]) if u[1] else "No Email"
            plan = u[3]
            status = u[4]
            # If a password hash exists, they used Email/Pass, else Google SSO or Guest
            if u[2]:
                auth_method = "Email & Password"
            elif "usr_g_" in user_id:
                auth_method = "Google SSO"
            else:
                auth_method = "Guest Mode"
                
            print(f"{user_id:<15} | {email:<25} | {plan:<8} | {status:<10} | {auth_method}")
            
    print("=" * 80)
    print(f"Total Users Registered: {len(users)}\n")

if __name__ == "__main__":
    show_users()
