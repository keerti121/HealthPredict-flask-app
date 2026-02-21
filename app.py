from flask import Flask, render_template, request, redirect, url_for, flash
from flask_mail import Mail, Message
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import pickle
import numpy as np
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'secret_key'

# Configure email
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'noreply.yourappp@gmail.com'
app.config['MAIL_PASSWORD'] = 'kepw ursm xodb bkkr'
mail = Mail(app)

# Database setup
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
db = SQLAlchemy(app)

# Login manager setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# Global prediction history list
prediction_history = []

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    result = db.Column(db.String(50))
    confidence = db.Column(db.Float)
    timestamp = db.Column(db.String(50))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Load model
with open("model.pkl", "rb") as f:
    model = pickle.load(f)

@app.route("/")
def home():
    return render_template("home.html")

# RESET PASSWORD FORM ROUTE
@app.route("/reset_password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        email = request.form["email"]
        user = User.query.filter_by(email=email).first()
        if user:
            flash("Email found. You can set a new password below.", "success")
            return redirect(url_for("set_new_password", email=email))
        else:
            flash("No account found with this email.", "danger")
    return render_template("reset_password.html")


# SET NEW PASSWORD ROUTE
@app.route("/set_new_password/<email>", methods=["GET", "POST"])
def set_new_password(email):
    if request.method == "POST":
        new_password = request.form["password"]
        hashed_pw = generate_password_hash(new_password, method="pbkdf2:sha256")
        user = User.query.filter_by(email=email).first()
        if user:
            user.password = hashed_pw
            db.session.commit()
            flash("Your password has been reset. You can now log in.", "success")
            return redirect(url_for("login"))
        else:
            flash("Something went wrong.", "danger")
    return render_template("set_new_password.html", email=email)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user:
            flash(
                "This email is already registered. "
                "warning"
            )
            return redirect(url_for("register"))

        hashed_pw = generate_password_hash(password, method="pbkdf2:sha256")
        new_user = User(email=email, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()
        flash("Account created! You can now log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("home"))
        else:
            flash("Invalid credentials.", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return render_template("home.html")


@app.route("/predict", methods=["GET", "POST"])
@login_required
def predict():
    if request.method == "GET":
        
        return render_template("index.html", prediction_text=None, history=prediction_history)

    try:
    
        user_email = request.form["user_email"]

        # Mappings
        specialty_en_pt = {
            "Physiotherapy": "physiotherapy",
            "Occupational Therapy": "occupational therapy",
            "Psychotherapy": "psychotherapy",
            "Speech Therapy": "speech therapy",
            "Pedagogy": "pedagogo",
            "Assist": "assist",
            "Nursing": "enf",
            "No Specialty": "sem especialidade"
        }
        gender_en_pt = {"Male": "M", "Female": "F"}
        city_en_pt = {
            "Itajai": "ITAJAÍ", "Camboriu": "CAMBORIU", "Penha": "PENHA", "Itapema": "ITAPEMA",
            "Baln. Piçarras": "BALN. PIÇARRAS", "Navegantes": "NAVEGANTES",
            "B. Camboriu": "B. CAMBORIU", "Bombinhas": "BOMBINHAS", "Ilhota": "ILHOTA",
            "Luiz Alves": "LUIZ ALVES", "Porto Belo": "PORTO BELO"
        }
        appointment_shift_en_pt = {"Morning": "morning", "Afternoon": "afternoon"}
        no_show_reason_en_pt = {
            "Sick": "doente", "Rain": "chuva", "Flu": "gripe", "Travel": "viagem",
            "Rescheduled": "remarcado", "Medical Certificate": "atestado",
            "Hospitalized": "hospitalizado", "No Transport": "sem transporte",
            "Doctor Appointment": "consulta médica", "Admitted": "internado"
        }
        disability_en_pt = {"Intellectual": "intellectual", "Motor": "motor"}
        rain_intensity_en_pt = {"Heavy": "heavy", "Moderate": "moderate", "No Rain": "no_rain", "Weak": "weak"}
        heat_intensity_en_pt = {
            "Cold": "cold", "Very Cold": "heavy_cold", "Very Warm": "heavy_warm",
            "Mild": "mild", "Warm": "warm"
        }
        appointment_month_en_pt = {
            "January": "jan", "February": "feb", "March": "mar", "April": "april", "May": "may",
            "June": "june", "July": "july", "August": "aug", "September": "sept",
            "October": "oct", "November": "nov", "December": "dec"
        }

        # Encoders
        specialty_mapping = {'assist': 0, 'enf': 1, 'occupational therapy': 2, 'pedagogo': 3,
                             'physiotherapy': 4, 'psychotherapy': 5, 'sem especialidade': 6, 'speech therapy': 7}
        gender_mapping = {'F': 0, 'M': 1}
        city_mapping = {'B. CAMBORIU': 0, 'BALN. PIÇARRAS': 1, 'BOMBINHAS': 2, 'CAMBORIU': 3,
                        'ILHOTA': 4, 'ITAJAÍ': 5, 'ITAPEMA': 6, 'LUIZ ALVES': 7, 'NAVEGANTES': 8, 'PENHA': 9, 'PORTO BELO': 10}
        appointment_shift_mapping = {'afternoon': 0, 'morning': 1}
        no_show_reason_mapping = {'atestado': 0, 'chuva': 5, 'doente': 13, 'gripe': 20, 'viagem': 47,
                                  'remarcado': 36, 'hospitalizado': 21, 'sem transporte': 38, 'consulta médica': 9, 'internado': 22}
        disability_mapping = {'intellectual': 0, 'motor': 1}
        rain_intensity_mapping = {'heavy': 0, 'moderate': 1, 'no_rain': 2, 'weak': 3}
        heat_intensity_mapping = {'cold': 0, 'heavy_cold': 1, 'heavy_warm': 2, 'mild': 3, 'warm': 4}
        appointment_month_mapping = {'jan': 0, 'feb': 3, 'mar': 6, 'april': 0, 'may': 7,
                                     'june': 5, 'july': 4, 'aug': 1, 'sept': 10, 'oct': 9, 'nov': 8, 'dec': 2}

        # Translate
        specialty_pt = specialty_en_pt[request.form["specialty"]]
        gender_pt = gender_en_pt[request.form["gender"]]
        city_pt = city_en_pt[request.form["city"]]
        appointment_shift_pt = appointment_shift_en_pt[request.form["appointment_shift"]]
        no_show_reason_pt = no_show_reason_en_pt[request.form["no_show_reason"]]
        disability_pt = disability_en_pt[request.form["disability"]]
        rain_intensity_pt = rain_intensity_en_pt[request.form["rain_intensity"]]
        heat_intensity_pt = heat_intensity_en_pt[request.form["heat_intensity"]]
        appointment_month_pt = appointment_month_en_pt[request.form["appointment_month"]]

        # Encode
        specialty = specialty_mapping[specialty_pt]
        gender = gender_mapping[gender_pt]
        city = city_mapping[city_pt]
        appointment_shift = appointment_shift_mapping[appointment_shift_pt]
        no_show_reason = no_show_reason_mapping[no_show_reason_pt]
        disability = disability_mapping[disability_pt]
        rain_intensity = rain_intensity_mapping[rain_intensity_pt]
        heat_intensity = heat_intensity_mapping[heat_intensity_pt]
        appointment_month = appointment_month_mapping[appointment_month_pt]

        # Numeric
        appointment_year = float(request.form["appointment_year"])
        age = float(request.form["age"])
        under_12 = float(request.form["under_12_years_old"])
        over_60 = float(request.form["over_60_years_old"])
        needs_companion = float(request.form["patient_needs_companion"])
        avg_temp = float(request.form["average_temp_day"])
        avg_rain = float(request.form["average_rain_day"])
        max_temp = float(request.form["max_temp_day"])
        max_rain = float(request.form["max_rain_day"])
        rainy_before = float(request.form["rainy_day_before"])
        storm_before = float(request.form["storm_day_before"])

        # Predict
        features = np.array([[specialty, gender, no_show_reason, disability, city, 0,
                              appointment_month, appointment_year, appointment_shift, age,
                              under_12, over_60, needs_companion,
                              avg_temp, avg_rain, max_temp, max_rain,
                              rainy_before, storm_before, rain_intensity, heat_intensity]])
    

        prediction = model.predict(features)[0]
        proba = model.predict_proba(features)[0]
        confidence = round(max(proba) * 100, 2)

        result_label = "Not Show up" if prediction == 1 else "Showed Up"
        summary = f"Prediction: {result_label} (Confidence: {confidence}%)"

        # Save prediction
        new_pred = Prediction(
            user_id=current_user.id,
            result=result_label,
            confidence=confidence,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        db.session.add(new_pred)
        db.session.commit()

        # Email
        email_body = f"Hello user,\n\nHere is your appointment prediction:\n\n{summary}\n\nThank you."
        msg = Message(
            subject="Your Appointment Prediction",
            sender="noreply.yourappp@gmail.com",
            recipients=[user_email],
            body=email_body
        )
        mail.send(msg)

        prediction_history.append({
            "result": result_label,
            "confidence": confidence,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

        return render_template("index.html", prediction_text=summary, history=prediction_history)

    except Exception as e:
        return render_template("index.html", prediction_text=f"Error: {str(e)}")
    
@app.route("/history")
@login_required
def history():
 preds = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.id.desc()).all()
 return render_template("history.html", predictions=preds)

if __name__ == "__main__":
  app.run(debug=True)
