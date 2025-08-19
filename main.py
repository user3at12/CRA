#work for C4T_Rebooted-APT remember to remove from Github please!!!
from flask import Flask, request, jsonify,session, redirect
from pgclient import pgclient
import os
import time
app = Flask(__name__)

app.secret_key = os.urandom(16)

@app.post("/login")
def login():
    try:
        content_length_header = request.headers.get("Content-Length", "0")

        raw_body = request.get_data()
        decoded_body = raw_body.decode(errors="replace")  
        try:
            content_length = int(content_length_header)
        except ValueError:
            return jsonify({"error": "Invalid Content-Length"}), 400
        
        rows = db.run_query("SELECT * from users where username=$1",[decoded_body],content_length)
        if rows:
            session['id'] = rows[0]['col0']
            session['username'] = rows[0]['col1']
            session['role'] = rows[0]['col3']
        return redirect("/admin")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/admin")
def admin():
    if session['role'] == "admin":
        return os.env['flag']
    else:
        return "skill issue"
if __name__ == "__main__":
    time.sleep(5)
    
    db = pgclient()
    app.run(port=5000, debug=False,host="0.0.0.0")


