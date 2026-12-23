
from flask import Flask, render_template, request, redirect, url_for
import joblib
import pandas as pd
import sqlite3
import os
import json
from datetime import datetime

app = Flask(__name__)

# --------------------------------
# PROJECT PATHS
# --------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "models", "best_model.pkl")
DB_PATH = os.path.join(BASE_DIR, "students.db")

# --------------------------------
# LOAD MACHINE LEARNING MODEL
# --------------------------------

model = joblib.load(MODEL_PATH)

print("STUDENT AI MODEL LOADED SUCCESSFULLY!")


# --------------------------------
# DATABASE INITIALIZATION
# --------------------------------

def init_db():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            student_details TEXT,
            prediction TEXT NOT NULL,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# --------------------------------
# SAVE STUDENT PREDICTION
# --------------------------------

def save_prediction(student_name, details, prediction):

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO predictions
        (student_name, student_details, prediction, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        student_name,
        json.dumps(details),
        prediction,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


# --------------------------------
# GET PREDICTION HISTORY
# --------------------------------

def get_history():

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM predictions
        ORDER BY id DESC
    """)

    records = cursor.fetchall()
    conn.close()

    history = []

    for record in records:

        details = json.loads(
            record["student_details"] or "{}"
        )

        prediction = record["prediction"]

        is_at_risk = (
            "At Risk" in prediction
            and "Not At Risk" not in prediction
        )

        history.append({
            "name": record["student_name"],
            "studytime": details.get("studytime", 0),
            "absences": details.get("absences", 0),
            "grade": (
                str(details.get("G1", "-"))
                + " / "
                + str(details.get("G2", "-"))
            ),
            "prediction": prediction,
            "created_at": record["created_at"],
            "risk": 1 if is_at_risk else 0
        })

    return history


# --------------------------------
# DASHBOARD STATISTICS
# --------------------------------

def get_dashboard_stats():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),

            SUM(
                CASE
                    WHEN prediction LIKE '%At Risk%'
                    AND prediction NOT LIKE '%Not At Risk%'
                    THEN 1 ELSE 0
                END
            ),

            SUM(
                CASE
                    WHEN prediction LIKE '%Not At Risk%'
                    THEN 1 ELSE 0
                END
            )

        FROM predictions
    """)

    result = cursor.fetchone()
    conn.close()

    return {
        "total": result[0] or 0,
        "at_risk": result[1] or 0,
        "good": result[2] or 0
    }


# --------------------------------
# STUDENT PERFORMANCE CHART DATA
# --------------------------------

def get_performance_chart_data():

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT student_name, student_details
        FROM predictions
        ORDER BY id DESC
        LIMIT 5
    """)

    records = cursor.fetchall()
    conn.close()

    chart_data = []

    for name, details in records:

        details = json.loads(details or "{}")

        chart_data.append({
            "name": name,
            "G1": details.get("G1", 0),
            "G2": details.get("G2", 0)
        })

    return chart_data


# --------------------------------
# INITIALIZE DATABASE
# --------------------------------

init_db()

print("STUDENT DATABASE CONNECTED SUCCESSFULLY!")


# --------------------------------
# HOME PAGE
# --------------------------------

@app.route("/")
def home():

    return redirect(url_for("login"))


# --------------------------------
# LOGIN PAGE
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        return redirect(url_for("dashboard"))

    return render_template("login.html")


# --------------------------------
# DASHBOARD PAGE
# --------------------------------

@app.route("/dashboard")
def dashboard():

    stats = get_dashboard_stats()

    chart_data = get_performance_chart_data()

    return render_template(
        "dashboard.html",
        stats=stats,
        chart_data=chart_data
    )


# --------------------------------
# PREDICTION PAGE
# --------------------------------

@app.route("/prediction")
def prediction():

    return render_template(
        "prediction.html",
        result=None,
        message=None,
        error=None
    )


# --------------------------------
# HANDLE STUDENT PREDICTION
# --------------------------------

@app.route("/predict", methods=["POST"])
def predict():

    try:

        student_name = request.form.get("student_name")

        if not student_name:
            raise ValueError("Please enter student name.")

        student_data = pd.DataFrame([{

            "school": request.form.get("school"),
            "sex": request.form.get("sex"),
            "age": int(request.form.get("age")),
            "address": request.form.get("address"),
            "studytime": int(request.form.get("studytime")),
            "failures": int(request.form.get("failures")),
            "absences": int(request.form.get("absences")),
            "G1": int(request.form.get("G1")),
            "G2": int(request.form.get("G2"))

        }])

        # MACHINE LEARNING PREDICTION

        prediction_value = model.predict(student_data)[0]

        if prediction_value == 1:

            result = "⚠️ At Risk"

            message = (
                f"{student_name} may need "
                "additional academic support."
            )

        else:

            result = "🎉 Not At Risk"

            message = (
                f"{student_name} is predicted "
                "to be performing satisfactorily."
            )

        # SAVE PREDICTION

        save_prediction(
            student_name,
            student_data.iloc[0].to_dict(),
            result
        )

        print("STUDENT PREDICTION SAVED SUCCESSFULLY!")

        return render_template(
            "prediction.html",
            result=result,
            message=message,
            error=None
        )

    except Exception as e:

        print("Prediction Error:", e)

        return render_template(
            "prediction.html",
            result=None,
            message=None,
            error=str(e)
        )


# --------------------------------
# PREDICTION HISTORY PAGE
# --------------------------------

@app.route("/history")
def history():

    records = get_history()

    total_predictions = len(records)

    at_risk = sum(
        1 for record in records
        if "At Risk" in str(record["prediction"])
        and "Not At Risk" not in str(record["prediction"])
    )

    not_at_risk = total_predictions - at_risk

    return render_template(
        "history.html",
        history=records,
        total_predictions=total_predictions,
        at_risk=at_risk,
        not_at_risk=not_at_risk
    )


# --------------------------------
# LOGOUT
# --------------------------------

@app.route("/logout")
def logout():

    return redirect(url_for("login"))


# --------------------------------
# RUN FLASK APPLICATION
# --------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        use_reloader=False
    )
