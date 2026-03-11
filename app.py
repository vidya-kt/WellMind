# app.py

from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from dotenv import load_dotenv
import os
from datetime import datetime
import json

# DB + User model imports
from models.db import get_db_connection
from models.user_model import (
    login_user,
    register_user,
    get_user_by_email,
    update_user_password,
    update_user_profile    # REQUIRED FIX
)

# Password hashing utilities (needed in app.py)
from werkzeug.security import check_password_hash, generate_password_hash

# Email verification
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from flask_mail import Mail, Message

# ML backend
import matplotlib
matplotlib.use("Agg")


import re
import logging

logger = logging.getLogger("app")
logger.setLevel(logging.DEBUG)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] app: %(message)s"))
    logger.addHandler(handler)


# -----------------------
# Load env + Flask setup
# -----------------------
load_dotenv()
print("MAIL USER:", os.getenv("MAIL_USERNAME"))
print("MAIL PASS:", os.getenv("MAIL_PASSWORD"))
print("GEMINI KEY:", os.getenv("GEMINI_API_KEY"))


app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "mysecret")

app.config.update(
    MAIL_SERVER='smtp.gmail.com',
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USE_SSL=False,
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_USERNAME")
)

mail = Mail(app)
s = URLSafeTimedSerializer(app.secret_key)

# Test DB connection
conn = get_db_connection()
print("DB Connected Successfully!")
conn.close()


@app.context_processor
def inject_now():
    return {'current_year': datetime.now().year}


@app.route("/")
def home():
    return redirect("/login")


# -----------------------
# Auth routes (unchanged)
# -----------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect("/dashboard")

    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = login_user(email, password)
        print("DEBUG USER ROW:", user)  # remove later

        if user:
            session["user_id"] = user["user_id"]     # ✔ WORKS NOW
            session["user_name"] = user["name"]
            session["email"] = user["email"]

            flash("Logged in successfully!", "success")
            return redirect("/dashboard")
        else:
            flash("Invalid email or password!", "danger")
            return redirect("/login")

    return render_template("login.html", body_class="login-page")


@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect("/dashboard")

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        preferred_name = request.form.get("preferred_name") or None

        import re

        password = request.form.get("password")

        if not password:
            flash("Password cannot be empty!", "warning")
            return redirect("/register")

        if len(password) < 6:
            flash("Password must be at least 6 characters long!", "warning")
            return redirect("/register")

        if not re.search(r"[A-Za-z]", password):
            flash("Password must contain at least one letter!", "warning")
            return redirect("/register")

        if not re.search(r"[0-9]", password):
            flash("Password must contain at least one number!", "warning")
            return redirect("/register")

        email_pattern = r"[^@]+@[^@]+\.[^@]+"
        if not re.match(email_pattern, email):
            flash("Please enter a valid email!", "warning")
            return redirect("/register")

        try:
            register_user(name, email, password, preferred_name)
            flash("Registration successful! Login now", "success")
            return redirect("/login")
        except Exception:
            flash("Email already registered!", "danger")
            return redirect("/register")

    return render_template("register.html", body_class="register-page")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully!", "success")
    return redirect("/login")


@app.route("/profile")
def profile():
    if "user_id" not in session:
        flash("Please login first!", "warning")
        return redirect("/login")

    # This is safe now
    user = get_user_by_email(session["email"])

    return render_template("profile.html", user=user)



@app.route("/profile/update", methods=["POST"])
def update_profile():
    if "user_id" not in session:
        flash("Please login first!", "warning")
        return redirect("/login")

    user_id = session["user_id"]
    full_name = request.form.get("full_name")
    preferred_name = request.form.get("preferred_name")


    update_user_profile(user_id, full_name, preferred_name)
    flash("Profile updated successfully!", "success")
    return redirect("/profile")

@app.route("/profile/password", methods=["POST"])
def update_profile_password():
    if "user_id" not in session:
        flash("Please login first!", "warning")
        return redirect("/login")

    user = get_user_by_email(session["email"])
    current_pw = request.form.get("current_password")
    new_pw = request.form.get("new_password")
    confirm_pw = request.form.get("confirm_password")

    # Verify current password
    if not check_password_hash(user["password_hash"], current_pw):
        flash("Current password is incorrect!", "danger")
        return redirect("/profile")

    if new_pw != confirm_pw:
        flash("New passwords do not match!", "warning")
        return redirect("/profile")

    update_user_password(user["email"], new_pw)
    flash("Password updated successfully!", "success")
    return redirect("/profile")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please login first!", "warning")
        return redirect("/login")

    return render_template("dashboard.html", name=session["user_name"])


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if session.get("user_id"):
        return redirect("/dashboard")

    if request.method == "POST":
        email = request.form["email"]
        user = get_user_by_email(email)

        if not user:
            flash("No account found with that email!", "danger")
            return redirect("/forgot-password")

        token = s.dumps(email, salt="password-reset")
        # consider using url_for(..., _external=True) when deploying
        reset_url = f"http://192.168.68.103:5000/reset-password/{token}"

        msg = Message("WellMind - Password Reset Request", recipients=[email])
        msg.html = f"""
        <h3>Hello {user['name']},</h3>
        <p>We received a request to reset your <b>WellMind</b> account password.</p>
        <p>
        <a href="{reset_url}" style="
            background-color:#198754;
            color:#ffffff;
            padding:10px 20px;
            border-radius:6px;
            text-decoration:none;
            font-weight:bold;">
        Reset Password
        </a>
        </p>
        <p>This link will expire in <b>10 minutes</b>.</p>
        <p>If you didn’t request this, please ignore this message.</p>
        <br>
        <p>Best regards,<br><b>WellMind Team 🌿</b></p>
        """

        try:
            mail.send(msg)
            flash("Password reset link sent! Please check your email.", "success")
        except Exception as e:
            flash(f"Email send error: {e}", "danger")

        return redirect("/login")

    return render_template("forgot_password.html", body_class="forgot-page")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    if session.get("user_id"):
        return redirect("/dashboard")

    try:
        email = s.loads(token, salt="password-reset", max_age=600)
    except SignatureExpired:
        flash("⏰ The reset link has expired. Please request a new one.", "warning")
        return redirect(url_for("forgot_password"))
    except BadSignature:
        flash("⚠️ Invalid or corrupted reset link. Please request a new one.", "danger")
        return redirect(url_for("forgot_password"))

    if request.method == "POST":
        new_password = request.form["password"].strip()
        confirm_password = request.form["confirm_password"].strip()

        if not new_password:
            flash("Password cannot be empty!", "warning")
            return redirect(request.url)

        if len(new_password) < 6:
            flash("Password must be at least 6 characters long!", "warning")
            return redirect(request.url)

        if not re.search(r"[a-zA-Z]", new_password):
            flash("Password must contain at least one letter!", "warning")
            return redirect(request.url)

        if not re.search(r"[0-9]", new_password):
            flash("Password must contain at least one number!", "warning")
            return redirect(request.url)

        if new_password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect(request.url)

        update_user_password(email, new_password)
        flash("Password reset successful! You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("reset_password.html", email=email, body_class="reset-page")


# -----------------------
# DASS-21 route
# -----------------------
@app.route("/dass21", methods=["GET", "POST"])
def dass21():
    questions = [
        "I found it hard to wind down",
        "I was aware of dryness of my mouth",
        "I couldn’t seem to experience any positive feeling at all",
        "I experienced breathing difficulty (e.g. excessively rapid breathing)",
        "I found it difficult to work up the initiative to do things",
        "I tended to over-react to situations",
        "I experienced trembling (e.g. in the hands)",
        "I felt that I was using a lot of nervous energy",
        "I was worried about situations in which I might panic",
        "I felt that I had nothing to look forward to",
        "I found myself getting agitated",
        "I found it difficult to relax",
        "I felt down-hearted and blue",
        "I was intolerant of anything that kept me from getting on with what I was doing",
        "I felt I was close to panic",
        "I was unable to become enthusiastic about anything",
        "I felt I wasn’t worth much as a person",
        "I felt that I was rather touchy",
        "I was aware of the action of my heart in the absence of physical exertion",
        "I felt scared without any good reason",
        "I felt that life was meaningless"
    ]

    meanings = {
        1: "Having difficulty relaxing your mind or calming down.",
        2: "Your mouth felt dry due to stress or anxiety.",
        3: "Finding it hard to feel happy or positive.",
        4: "Feeling short of breath or breathing too fast.",
        5: "Feeling low energy and not motivated to start things.",
        6: "Reacting too strongly to small situations.",
        7: "Feeling shaky or trembling physically.",
        8: "Feeling restless or using a lot of nervous energy.",
        9: "Worrying about losing control or panicking.",
        10: "Feeling like there is nothing enjoyable coming ahead.",
        11: "Getting easily irritated or agitated.",
        12: "Finding it hard to relax your body or mind.",
        13: "Feeling sad, low, or depressed.",
        14: "Feeling irritated when things disturb your routine.",
        15: "Feeling like a panic attack was about to happen.",
        16: "Not feeling excited or enthusiastic about anything.",
        17: "Feeling worthless or low self-esteem.",
        18: "Feeling overly sensitive or touchy.",
        19: "Feeling your heart beating fast even without activity.",
        20: "Feeling scared or afraid without a clear reason.",
        21: "Feeling like life lacks meaning or purpose."
    }

    def level(score, scale):
        levels = {
            "depression": [9, 13, 20, 27],
            "anxiety": [7, 9, 14, 19],
            "stress": [14, 18, 25, 33]
        }
        limits = levels[scale]
        if score <= limits[0]:
            return "Normal"
        elif score <= limits[1]:
            return "Mild"
        elif score <= limits[2]:
            return "Moderate"
        elif score <= limits[3]:
            return "Severe"
        else:
            return "Extremely Severe"

    if request.method == "POST":
        # Save form_data early so we can repopulate on error
        session["form_data"] = request.form.to_dict()

        sleep = request.form.get("sleep")
        social = request.form.get("social")
        exercise = request.form.get("exercise")
        screen_time = request.form.get("screen_time")
        age = request.form.get("age")

        if not all([sleep, social, exercise, screen_time, age]):
            flash("⚠️ Please fill out all lifestyle fields before submitting.", "warning")
            session.modified = True
            return redirect(url_for("dass21"))

        responses = []
        for i in range(21):
            val = request.form.get(f"q{i+1}")
            if val is None:
                flash("⚠️ Please answer all DASS-21 questions before submitting.", "warning")
                session.modified = True
                return redirect(url_for("dass21"))
            responses.append(int(val))

        try:
            sleep_f = float(sleep)
            exercise_i = int(exercise)
            screen_time_f = float(screen_time)
            age_i = int(age)
        except ValueError:
            flash("⚠️ Invalid input detected. Please check all numeric fields.", "danger")
            return redirect(url_for("dass21"))

        # score indices (1-based in your design)
        depression_idx = [3, 5, 10, 13, 16, 17, 21]
        anxiety_idx = [2, 4, 7, 9, 15, 19, 20]
        stress_idx = [1, 6, 8, 11, 12, 14, 18]

        # Collect or recover user responses safely
        responses = []
        form_data = session.get("form_data")
        if form_data:
            responses = [int(form_data.get(f"q{i + 1}", 0)) for i in range(21)]
        else:
            responses = [0] * 21  # placeholder

        depression_score = sum(responses[i - 1] for i in depression_idx) * 2
        anxiety_score = sum(responses[i - 1] for i in anxiety_idx) * 2
        stress_score = sum(responses[i - 1] for i in stress_idx) * 2

        depression_level = level(depression_score, "depression")
        anxiety_level = level(anxiety_score, "anxiety")
        stress_level = level(stress_score, "stress")

        severity_order = ["Normal", "Mild", "Moderate", "Severe", "Extremely Severe"]
        overall_level = max(
            [depression_level, anxiety_level, stress_level],
            key=lambda x: severity_order.index(x)
        )

        session["dass_result"] = {
            "sleep": sleep_f,
            "social": social,
            "exercise": exercise_i,
            "screen_time": screen_time_f,
            "age": age_i,
            "depression_score": depression_score,
            "anxiety_score": anxiety_score,
            "stress_score": stress_score,
            "depression": depression_level,
            "anxiety": anxiety_level,
            "stress": stress_level,
            "overall": overall_level
        }

        session.modified = True
        flash("✅ Assessment submitted successfully!", "success")
        return redirect(url_for("predict_result"))

    return render_template(
        "dass21_form.html",
        questions=questions,
        meanings=meanings,
        form_data=session.get("form_data", {}),
        body_class="dass21-page"
    )


@app.route("/test-flash")
def test_flash():
    flash("✅ Flash test working inside dass21 page!", "success")
    return redirect(url_for("dass21"))


@app.route("/chatbot")
def chatbot_ui():
    return render_template("chatbot.html")


@app.route("/chatbot_placeholder")
def chatbot_placeholder():
    return render_template("chatbot_placeholder.html")


@app.route("/predict_result")
def predict_result():
    dass_data = session.get("dass_result")
    if not dass_data:
        flash("⚠️ Please complete the DASS-21 assessment first.", "warning")
        return redirect(url_for("dass21"))

    try:
        # ---------------------------------------------------
        # 1️⃣ Prepare Input Data
        # ---------------------------------------------------
        import seaborn as sns
        import shap
        from matplotlib import cm
        import traceback
        import numpy as np  #  make sure this is here
        import pandas as pd
        import joblib
        import glob
        import os
        from datetime import datetime
        features = pd.DataFrame([{
            "depression_score": dass_data["depression_score"],
            "anxiety_score": dass_data["anxiety_score"],
            "stress_score": dass_data["stress_score"],
            "sleep_quality": dass_data["sleep"],
            "exercise_freq": dass_data["exercise"],
            "screen_time": dass_data["screen_time"],
            "social_engagement": dass_data["social"],
            "age": dass_data["age"]
        }])
        features["social_engagement"] = features["social_engagement"].map({"Low": 0, "Medium": 1, "High": 2})

        # ---------------------------------------------------
        # 2️⃣ Load Model and Scaler
        # ---------------------------------------------------
        model = joblib.load("models/lgbm_calibrated.pkl")
        base_model = joblib.load("models/lgbm_combined.pkl")
        scaler = joblib.load("models/scaler_combined.pkl")
        label_encoder = joblib.load("models/label_encoder_combined.pkl")

        scaled_features = scaler.transform(features)
        X_input_df = pd.DataFrame(scaled_features, columns=features.columns)

        # ---------------------------------------------------
        # 3️⃣ Predict Mental Health Condition
        # ---------------------------------------------------
        proba = model.predict_proba(X_input_df)
        prediction = np.argmax(proba, axis=1)[0]
        predicted_label = label_encoder.inverse_transform([prediction])[0]
        predicted_label = predicted_label.capitalize()
        confidence = float(np.max(proba))

        # ---------------------------------------------------
        # ❗  Low-Confidence Handling (Safety Layer)
        # ---------------------------------------------------
        if confidence < 0.55:  # you can adjust threshold later
            return render_template(
                "prediction_result.html",
                predicted_label="Uncertain",
                confidence=round(confidence * 100, 2),
                shap_image=None,  # no SHAP if uncertain
                lifestyle=dass_data,
                user_explanation="Your responses show mixed emotional patterns, so the system is not fully confident in the result. Please consider retaking the test or speaking to the WellMind assistant for guidance."
            )

        # ---------------------------------------------------
        # 4️⃣ Corrected SHAP Visualization (Full Multiclass Safe Version)
        # ---------------------------------------------------

        shap_plot_dir = "static/shap_plots"
        os.makedirs(shap_plot_dir, exist_ok=True)

        # Cleanup old SHAP plots
        old_files = sorted(glob.glob(os.path.join(shap_plot_dir, "*.png")), key=os.path.getmtime)
        for old in old_files[:-5]:
            try:
                os.remove(old)
            except:
                pass

        shap_filename = f"shap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        shap_plot_path = os.path.join(shap_plot_dir, shap_filename)

        # ---- Create SAFE background (LightGBM-compatible) ----
        background = X_input_df.copy()
        if len(background) > 100:
            background = background.sample(100, random_state=42)

        explainer = shap.TreeExplainer(base_model, feature_perturbation="interventional")
        raw_shap = explainer.shap_values(X_input_df)

        # =====================================================
        # ✅ FIX 1 — Properly extract SHAP for predicted CLASS
        # =====================================================
        # LightGBM outputs:
        #   list of arrays → [class0, class1, ...]
        #   OR single array (n_samples, n_classes, n_features)

        if isinstance(raw_shap, list):
            # Classic LightGBM: raw_shap[class][sample][feature]
            shap_for_class = raw_shap[prediction][0]
        else:
            # New SHAP: raw_shap[sample][class][feature]
            if raw_shap.ndim == 3:
                shap_for_class = raw_shap[0, prediction, :]
            elif raw_shap.ndim == 2:
                shap_for_class = raw_shap[prediction, :]
            else:
                raise ValueError("Unexpected SHAP output shape:", raw_shap.shape)

        shap_for_class = np.array(shap_for_class).flatten()


        # =====================================================
        # SAFE SHAP–FEATURE ALIGNMENT (Fix all length mismatches)
        # =====================================================

        # Convert SHAP array into a flat NumPy vector
        shap_arr = np.array(shap_for_class).flatten()
        feat_arr = list(X_input_df.columns)

        len_shap = len(shap_arr)
        len_feat = len(feat_arr)

        print("⚠️ SHAP length:", len_shap)
        print("⚠️ Feature length:", len_feat)

        # Auto-fix mismatches to prevent ValueError
        if len_shap != len_feat:
            print("🔧 SHAP–feature mismatch detected! Auto-aligning...")

            # Case 1: SHAP has MORE values → trim SHAP
            if len_shap > len_feat:
                shap_arr = shap_arr[:len_feat]

            # Case 2: SHAP has FEWER values → pad with zeros
            elif len_shap < len_feat:
                pad_len = len_feat - len_shap
                shap_arr = np.concatenate([shap_arr, np.zeros(pad_len)])

        # Build final importance DataFrame safely
        importance_df = pd.DataFrame({
            "Feature": feat_arr,
            "Impact": np.abs(shap_arr)
        }).sort_values(by="Impact", ascending=True)

        # =====================================================
        # SHAP Bar Plot (Styled)
        # =====================================================
        import matplotlib.pyplot as plt
        from matplotlib import colors as mcolors

        cmap = mcolors.LinearSegmentedColormap.from_list(
            "wellmind",
            ["#1B5E20", "#4CAF50", "#A5D6A7", "#F1F8E9"]
        )

        vmin, vmax = importance_df["Impact"].min(), importance_df["Impact"].max()
        norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
        bar_colors = cmap(norm(importance_df["Impact"]))

        plt.style.use("seaborn-v0_8-whitegrid")
        fig, ax = plt.subplots(figsize=(8.5, 5.5))
        fig.patch.set_facecolor("#f8f9fa")
        ax.set_facecolor("#ffffff")

        bars = ax.barh(
            importance_df["Feature"],
            importance_df["Impact"],
            color=bar_colors,
            edgecolor="#2E7D32",
            linewidth=1.0
        )

        ax.set_title(
            "Top Factors Influencing Your Mental Health",
            fontsize=15, fontweight="bold", color="#1B5E20", pad=20
        )
        ax.set_xlabel("Impact Strength on Prediction", fontsize=11, color="#333")
        ax.set_ylabel("Lifestyle & Emotional Factors", fontsize=11, color="#333")
        ax.grid(axis="x", linestyle="--", alpha=0.4, color="#9E9E9E")

        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + (0.01 * vmax),
                bar.get_y() + bar.get_height() / 2,
                f"{width:.3f}",
                ha="left", va="center",
                fontsize=9.5, color="#1B5E20", fontweight="medium"
            )

        sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
        sm.set_array([])
        cbar = fig.colorbar(sm, ax=ax, orientation="vertical", pad=0.03)
        cbar.set_label("Relative Feature Impact", fontsize=10, color="#1B5E20")
        cbar.ax.tick_params(labelsize=8, colors="#1B5E20")

        plt.tight_layout()
        plt.savefig(shap_plot_path, bbox_inches="tight", dpi=220, facecolor=fig.get_facecolor())
        plt.close()

        # Convert to web path for Flask
        shap_plot_path = shap_plot_path.replace("\\", "/")
        if "static/" in shap_plot_path:
            shap_web_path = shap_plot_path.split("static/", 1)[1]
        else:
            shap_web_path = shap_plot_path
        shap_web_path = shap_web_path.lstrip("/")

        # =====================================================
        # 5️⃣ FIXED Personalized Explanation
        # =====================================================

        # This time: interpret SIGN CORRECTLY for MULTICLASS

        feature_impacts_signed = dict(zip(X_input_df.columns, shap_for_class))
        sorted_feats_signed = sorted(feature_impacts_signed.items(), key=lambda x: abs(x[1]), reverse=True)
        top3 = [f[0] for f in sorted_feats_signed[:3]]
        top_feature, impact_value = sorted_feats_signed[0]

        predicted_label = label_encoder.inverse_transform([prediction])[0]

        # --------------------------------------------
        # USER-FRIENDLY PERSONALIZED INSIGHT
        # --------------------------------------------

        def generate_user_friendly_explanation(top_feature, predicted_label, top3,
                                               depression_score, anxiety_score, stress_score):

            dep_sev = get_dass_severity(depression_score, "depression")
            anx_sev = get_dass_severity(anxiety_score, "anxiety")
            str_sev = get_dass_severity(stress_score, "stress")

            severity_parts = []

            if dep_sev in ["Severe", "Extremely Severe"]:
                severity_parts.append(f"your depression level is {dep_sev.lower()}")
            if anx_sev in ["Severe", "Extremely Severe"]:
                severity_parts.append(f"your anxiety level is {anx_sev.lower()}")
            if str_sev in ["Moderate", "Severe", "Extremely Severe"]:
                severity_parts.append(f"your stress level is {str_sev.lower()}")

            if severity_parts:
                severity_text = "From your assessment, " + ", and ".join(severity_parts) + "."
            else:
                severity_text = "Your assessment scores fall within normal or mild ranges."

            feature_friendly_names = {
                "stress_score": "stress level",
                "anxiety_score": "anxiety level",
                "depression_score": "mood-related symptoms",
                "sleep_quality": "sleep quality",
                "exercise_freq": "physical activity",
                "screen_time": "screen time habits",
                "social_engagement": "social interaction"
            }

            top_feature_name = feature_friendly_names.get(top_feature, top_feature)

            ai_text = (
                f"The AI model found that changes in your {top_feature_name} had the strongest influence "
                f"on this prediction. This does not mean it is your most severe symptom, "
                f"but it had the biggest impact on how the model reached its decision."
            )

            readable_top3 = [feature_friendly_names.get(f, f) for f in top3]
            factors_text = "Other contributing areas included: " + ", ".join(readable_top3) + "."

            return f"{severity_text} {ai_text} {factors_text}"

        user_explanation = generate_user_friendly_explanation(
            top_feature,
            predicted_label,
            top3,
            dass_data["depression_score"],
            dass_data["anxiety_score"],
            dass_data["stress_score"]
        )

        # ---------------------------------------------------
        # 6️⃣ Store assessment in DB
        # ---------------------------------------------------
        try:
            from models.assessment_model import (
                insert_dass_responses, insert_dass_scores,
                insert_lifestyle_data, insert_prediction,
                insert_progress, get_latest_progress
            )

            user_id = session.get("user_id")
            if user_id:
                responses = [int(session["form_data"].get(f"q{i + 1}", 0)) for i in
                             range(21)] if "form_data" in session else [0] * 21
                response_id = insert_dass_responses(user_id, responses)

                score_id = insert_dass_scores(
                    response_id,
                    dass_data["depression_score"],
                    dass_data["anxiety_score"],
                    dass_data["stress_score"],
                    dass_data["overall"]
                )

                lifestyle_id = insert_lifestyle_data(
                    user_id,
                    dass_data["sleep"],
                    dass_data["exercise"],
                    dass_data["screen_time"],
                    dass_data["social"],
                    dass_data["age"]
                )

                top3_features = [{"feature": f} for f in top3] if "top3" in locals() else None
                insert_prediction(
                    user_id,
                    score_id,
                    lifestyle_id,
                    predicted_label,
                    round(confidence * 100, 2),
                    top3_features
                )

                prev = get_latest_progress(user_id)
                if prev:
                    prev_total = (prev["depression_score"] + prev["anxiety_score"] + prev["stress_score"])
                    curr_total = dass_data["depression_score"] + dass_data["anxiety_score"] + dass_data["stress_score"]
                    improvement = "Improved" if curr_total < prev_total else (
                        "Worse" if curr_total > prev_total else "NoChange")
                else:
                    improvement = "New"

                insert_progress(
                    user_id,
                    dass_data["depression_score"],
                    dass_data["anxiety_score"],
                    dass_data["stress_score"],
                    predicted_label,
                    improvement
                )

                print("✅ Assessment stored successfully in database.")
                session.pop("form_data", None)
                session.pop("dass_result", None)
                session.modified = True
        except Exception as e:
            print("⚠️ Database storage failed:", e)

        # ---------------------------------------------------
        # 7️⃣ Render Result Page
        # ---------------------------------------------------
        return render_template(
            "prediction_result.html",
            predicted_label=predicted_label.capitalize(),
            confidence=round(confidence * 100, 2),
            shap_image=shap_web_path,
            lifestyle=dass_data,
            user_explanation=user_explanation
        )

    except Exception as e:
        print("❌ Prediction error occurred:")
        traceback.print_exc()
        flash("An error occurred during prediction. Please check console for details.", "danger")
        return redirect(url_for("dass21"))


from chatbot.routes_chatbot import chatbot_api

app.add_url_rule("/chatbot_api", "chatbot_api", chatbot_api, methods=["POST"])

import json
import re
from datetime import datetime, timedelta
from flask import render_template, request, redirect, url_for, flash, session
from models.weekly_report_model import (
    get_latest_weekly_assessment,
    generate_gemini_chat_summary,
    get_weekly_report_type,
    insert_weekly_report,
    get_user_weekly_reports,
    get_weekly_report_by_id,
    get_all_weekly_assessments,
    get_weekly_chat_history
)
from models.db import get_db_connection


# -------------------------------------------------------------
# GEMINI WEEKLY INSIGHT (FINAL)
# -------------------------------------------------------------
def generate_gemini_weekly_insight(dass_total, themes, sleep_score, is_crisis, chat_summary,progress_status=None,user_name="there"):
    """Generate weekly insight using Gemini with strict safety rules."""

    chat_summary = re.sub(r"[^\w\s,.!?]", "", chat_summary or "")

    from chatbot.gemini_client import create_chat_reply

    # Crisis override
    if is_crisis:
        return (
            "You expressed severe emotional pain. Please reach out to someone you trust "
            "or call Tele-MANAS at 14416. If you feel unsafe, please contact emergency "
            "services immediately. You deserve safety and support."
        )

    # Progress-aware context
    if progress_status == "Improving":
        progress_text = "Your recent assessments show improvement over the week."
    elif progress_status == "Worsening":
        progress_text = "Your recent assessments show increasing emotional strain."
    elif progress_status == "Stable":
        progress_text = "Your assessments indicate no major emotional change this week."
    else:
        progress_text = "There is not enough data yet to evaluate progress."


    prompt = f"""
WEEKLY WELLNESS INSIGHT — SECOND PERSON — MAX 60 WORDS

The user's name is "{user_name}". Address them naturally by name.
No diagnosis. No labels. No assumptions.
Warm, simple, supportive.

DATA:
- Emotional score: {dass_total}
- Themes noticed: {themes}
- Sleep score: {sleep_score}
- Weekly trend: {progress_text}

Recent chat summary:
{chat_summary}

Guidance rules:
- If weekly trend shows improvement, encourage continuing current helpful habits.
- If weekly trend is stable, suggest trying one new gentle activity.
- If weekly trend shows worsening, suggest comfort-focused actions and reaching out for support.


Write 2–3 short sentences:
1. Brief emotional reflection on the week
2. One small actionable suggestion
3. One reassurance

Avoid emojis. Start immediately. No headings.
"""

    try:
        result = create_chat_reply(
            user_message=prompt,
            history=[],
            has_assessment=False,
            context_text=""
        )

        output = (result or "").strip()

        def progress_fallback(progress_status, user_name):
            if progress_status == "Improving":
                return f"{user_name}, this week shows positive movement. Keeping up small supportive habits can help maintain this progress. You're doing well."

            elif progress_status == "Worsening":
                return f"{user_name}, this week may have felt heavier. Gentle comfort and reaching out to someone you trust could make things feel less overwhelming."

            elif progress_status == "Stable":
                return f"{user_name}, things seem steady this week. A small comforting activity might help bring a little ease."

            else:
                return f"{user_name}, you're navigating a lot right now. Taking one small, caring step today is enough."

        if not output or len(output.split()) < 5:
            return progress_fallback(progress_status, user_name)

        if len(output.split()) > 60:
            print("⚠️ Gemini output too long:", output)
            return progress_fallback(progress_status, user_name)

        if not any(word in output.lower() for word in ["you", user_name.lower()]):
            print("⚠️ Gemini output missing second person:", output)
            return progress_fallback(progress_status, user_name)

        return output


    except Exception as e:
        print("❌ Gemini insight error:", e)
        return progress_fallback(progress_status, user_name)


# ---------------- Severity Ranking ----------------
SEVERITY_RANK = {
    "Normal": 0,
    "Mild": 1,
    "Moderate": 2,
    "Severe": 3,
    "Extremely Severe": 4
}

# ---------------- DASS Severity Calculation ----------------
def get_dass_severity(score, scale):
    score = float(score)

    if scale == "depression":
        if score <= 9: return "Normal"
        elif score <= 13: return "Mild"
        elif score <= 20: return "Moderate"
        elif score <= 27: return "Severe"
        else: return "Extremely Severe"

    elif scale == "anxiety":
        if score <= 7: return "Normal"
        elif score <= 9: return "Mild"
        elif score <= 14: return "Moderate"
        elif score <= 19: return "Severe"
        else: return "Extremely Severe"

    elif scale == "stress":
        if score <= 14: return "Normal"
        elif score <= 18: return "Mild"
        elif score <= 25: return "Moderate"
        elif score <= 33: return "Severe"
        else: return "Extremely Severe"

def compare_severity(first_level, last_level):
    return SEVERITY_RANK.get(last_level, 0) - SEVERITY_RANK.get(first_level, 0)

import numpy as np

def analyze_trend(scores, scale_name):
    """
    Analyze trend using slope (direction) and standard deviation (stability)
    """
    if len(scores) < 2:
        return {
            "trend": "Insufficient Data",
            "stability": "",
            "note": f"Not enough {scale_name} assessments to determine trend."
        }

    x = np.arange(len(scores))  # time points: 0,1,2,...
    slope = np.polyfit(x, scores, 1)[0]  # linear trend
    fluctuation = np.std(scores)  # emotional variability

    # ----- Direction -----
    if slope < -1:
        direction = "Improving"
    elif slope > 1:
        direction = "Worsening"
    else:
        direction = "Stable"

    # ----- Stability -----
    if fluctuation > 5:
        stability = "with noticeable emotional fluctuations"
    else:
        stability = "with a stable emotional pattern"

    # ----- Human-friendly explanation -----
    if direction == "Stable" and fluctuation > 5:
        note = f"Your {scale_name} levels stayed around similar levels this week, but there were some emotional ups and downs."
    elif direction == "Stable":
        note = f"Your {scale_name} levels remained fairly consistent throughout the week."
    elif direction == "Improving":
        note = f"Your {scale_name} levels showed gradual improvement over the week."
    elif direction == "Worsening":
        note = f"Your {scale_name} levels increased over the week, suggesting rising emotional strain."
    else:
        note = f"Not enough {scale_name} assessments to determine a trend."

    return {
        "trend": direction,
        "stability": stability,
        "note": note
    }


# ------------------------------------------------------------------
# FINAL COMPLETE /generate-weekly-report  (FULL + CHAT-ONLY FIXED)
# ------------------------------------------------------------------
@app.route('/generate-weekly-report', methods=['GET', 'POST'])
def generate_weekly_report():

    # ---------- Auth ----------
    if 'user_id' not in session:
        flash("Please login first!", "warning")
        return redirect(url_for('login'))

    user_id = session['user_id']

    # ---------- Time window ----------
    end_date = datetime.now().replace(hour=23, minute=59, second=59, microsecond=999999)
    start_date = end_date - timedelta(days=6)

    # ---------- Force refresh ----------
    force_new = request.args.get('force') == 'true' or request.form.get('force') == 'true'

    # ---------- Helper: format datetime ----------
    def fmt_dt(val):
        if not val:
            return None
        try:
            return val.strftime("%Y-%m-%d %H:%M:%S")
        except:
            return str(val)

    # ---------- Cached report ----------
    existing_reports = get_user_weekly_reports(user_id, limit=1)
    today_report = None

    for report in existing_reports:
        try:
            cached = json.loads(report["report_data"])
        except:
            cached = None

        if cached and cached.get("week_start") == start_date.strftime("%Y-%m-%d") and \
           cached.get("week_end") == end_date.strftime("%Y-%m-%d"):
            today_report = cached
            break

    # ---------- Helper: detect new chat messages ----------
    def has_new_chat_messages(user_id, report_data):
        last_generated = report_data.get("generated_at")
        if not last_generated:
            return True
        try:
            last_generated_dt = datetime.fromisoformat(last_generated)
        except:
            return True

        conn = get_db_connection()
        c = conn.cursor()
        c.execute("""
            SELECT COUNT(*) FROM chat_messages
            WHERE user_id=%s AND created_at > %s
        """, (user_id, last_generated_dt))
        cnt = c.fetchone()[0]
        conn.close()
        return cnt > 0

    # ---------- If cached and valid ----------
    if today_report and not force_new and not has_new_chat_messages(user_id, today_report):
        print("🔍 Using cached report")

        if today_report["type"] == "full":
            return render_template("weekly_report_full.html", report=today_report)
        else:
            return render_template("weekly_report_chat.html", report=today_report)

    # ---------- NEW REPORT ----------
    print(f"🔍 Generating NEW report for: {start_date} → {end_date}")

    report_type = get_weekly_report_type(user_id, start_date, end_date)
    if report_type == "none":
        flash("No activity in last 7 days!", "warning")
        return redirect(url_for('dashboard'))

    # ---------- Load raw chat history (for crisis detection) ----------
    chat_history = get_weekly_chat_history(user_id, start_date, end_date) or []

    # ---------- Generate Gemini chat summary ----------
    chat_summary = generate_gemini_chat_summary(user_id, start_date, end_date) or {}

    # ---------- CRISIS DETECTION (TIER + FREQUENCY) ----------
    # Tier-1 (immediate): explicit intent / strong phrases -> immediate crisis
    tier1_phrases = [
        "i want to die", "i wanna die", "i'm going to kill myself", "i will kill myself",
        "i will end my life", "i plan to kill myself", "i want to end my life",
        "i'm going to end my life", "suicide", "i will kill myself now", "i want to die now"
    ]

    # Tier-2 (concerning but not explicit intent) -> require repetition across messages
    tier2_phrases = [
        "no reason to live", "hopeless", "worthless", "i can't go on", "i can't go on anymore",
        "give up", "end it all", "ending my life", "suicidal ideation", "suicidal thoughts",
        "i don't want to live", "nothing matters", "not worth living"
    ]

    def normalize_text(s):
        if not s:
            return ""
        return re.sub(r"[^\w\s]", " ", s.lower())

    # We'll count occurrences per message (max 1 per message per tier)
    tier2_message_count = 0
    tier1_found = False
    tier1_matches = []
    tier2_matches = []

    for msg in chat_history:
        text = normalize_text(msg.get("message", ""))
        # check tier1 phrases
        for p in tier1_phrases:
            if p in text:
                tier1_found = True
                tier1_matches.append(p)
        # check tier2 phrases (count at most once per message)
        found_t2_in_msg = False
        for p in tier2_phrases:
            if p in text and not found_t2_in_msg:
                tier2_message_count += 1
                tier2_matches.append(p)
                found_t2_in_msg = True

    # Optionally also check the generated gemini summary for tier1/tier2 mentions (lower priority)
    gemini_summary_text = normalize_text(chat_summary.get("gemini_summary", ""))
    # check tier1 in gemini summary (do not rely solely on it, but include for detection)
    for p in tier1_phrases:
        if p in gemini_summary_text:
            tier1_found = True
            tier1_matches.append(p)
    # check tier2 in gemini summary (increment as 0.5 message-equivalent — but only if no raw messages found)
    tier2_summary_count = 0
    for p in tier2_phrases:
        if p in gemini_summary_text:
            tier2_summary_count += 1

    # Decision logic:
    # - If any Tier-1 phrase found anywhere -> immediate crisis
    # - Else if Tier-2 phrases appear in 2 or more separate raw messages -> crisis
    # - Else if Tier-2 mentions appear in 1 raw message + at least 1 in gemini summary -> crisis (optional safety net)
    is_crisis = False
    crisis_evidence = {
        "tier1_found": bool(tier1_found),
        "tier1_matches": list(set(tier1_matches)),
        "tier2_message_count": tier2_message_count,
        "tier2_summary_count": tier2_summary_count,
        "tier2_matches": list(set(tier2_matches))
    }

    if tier1_found:
        is_crisis = True
        print("🔍 Crisis detected: TIER-1 (explicit intent)", crisis_evidence)
    elif tier2_message_count >= 2:
        is_crisis = True
        print("🔍 Crisis detected: TIER-2 repeated in messages", crisis_evidence)
    elif tier2_message_count >= 1 and tier2_summary_count >= 1:
        # hybrid rule: one raw mention + mention in summary counts as repetition
        is_crisis = True
        print("🔍 Crisis detected: TIER-2 mixed (message + summary)", crisis_evidence)
    else:
        print("🔍 No crisis detected", crisis_evidence)

    # ---------- Emotional Signal Status (based on chat activity) ----------
    emotional_signal_status = "Calm"

    if is_crisis:
        emotional_signal_status = "High Distress"
    elif chat_summary.get("themes_detected") not in ["N/A", "", None]:
        emotional_signal_status = "Emotional Strain"

    # ======================================================================
    # ----------------------------- FULL REPORT -----------------------------
    # ======================================================================
    if report_type == "full":

        assessment = get_latest_weekly_assessment(user_id, start_date, end_date)
        all_assessments = get_all_weekly_assessments(user_id, start_date, end_date) or []
        total_assessments = len(all_assessments)

        progress_status = "Insufficient Data"
        progress_reason = ""

        if total_assessments < 2:
            progress_status = "Insufficient Data"
            progress_reason = "Less than two assessments available for comparison."



        else:

            dep_scores = [a["depressionscore"] for a in all_assessments]

            anx_scores = [a["anxietyscore"] for a in all_assessments]

            str_scores = [a["stressscore"] for a in all_assessments]

            dep_result = analyze_trend(dep_scores, "depression")

            anx_result = analyze_trend(anx_scores, "anxiety")

            str_result = analyze_trend(str_scores, "stress")

            # Decide overall trend (priority: Worsening > Stable > Improving)

            trend_priority = ["Worsening", "Stable", "Improving"]

            overall_trend = sorted(

                [dep_result["trend"], anx_result["trend"], str_result["trend"]],

                key=lambda x: trend_priority.index(x)

            )[0]

            progress_status = overall_trend

            # Collect trends and fluctuation types
            trends = {
                "depression": dep_result,
                "anxiety": anx_result,
                "stress": str_result
            }

            improving = [k for k, v in trends.items() if v["trend"] == "Improving"]
            worsening = [k for k, v in trends.items() if v["trend"] == "Worsening"]
            stable = [k for k, v in trends.items() if v["trend"] == "Stable"]

            high_fluctuation = [
                k for k, v in trends.items()
                if "fluctuations" in v["stability"]
            ]

            # ---------------- Build human-style summary ----------------

            if improving and not worsening:
                progress_reason = (
                    f"Your emotional health showed overall improvement this week, "
                    f"especially in {', '.join(improving)} levels."
                )

            elif worsening and not improving:
                progress_reason = (
                    f"There was an overall increase in emotional strain this week, "
                    f"mainly in {', '.join(worsening)} levels."
                )

            elif improving and worsening:
                progress_reason = (
                    f"Your emotional state showed mixed changes — some areas improved "
                    f"while others became more challenging."
                )

            elif high_fluctuation:
                progress_reason = (
                    "Your emotional levels remained generally stable this week, "
                    "but there were noticeable ups and downs in how you felt day to day."
                )

            else:
                progress_reason = (
                    "Your emotional levels stayed fairly consistent throughout the week."
                )

        earliest_date = fmt_dt(all_assessments[0]["submission_date"]) if total_assessments else None
        latest_date = fmt_dt(all_assessments[-1]["submission_date"]) if total_assessments else None

        report_data = {
            "period": "Last 7 Days",
            "week_start": start_date.strftime("%Y-%m-%d"),
            "week_end": end_date.strftime("%Y-%m-%d"),
            "type": "full",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "weekly_summary": {
                "total_assessments": total_assessments,
                "earliest_assessment_date": earliest_date,
                "latest_assessment_date": latest_date
            },
            "dass_scores": {
                "depression": round(assessment.get("depressionscore", 0), 1),
                "anxiety": round(assessment.get("anxietyscore", 0), 1),
                "stress": round(assessment.get("stressscore", 0), 1),
                "severity": assessment.get("severitylevel", "Normal")
            },
            "lifestyle": {
                "sleep": f"{round(assessment.get('sleepquality', 0), 1)}/10",
                "exercise": assessment.get("exercisefreq", "N/A"),
                "screen_time": f"{round(assessment.get('screentime', 0), 1)} hrs",
                "social": assessment.get("socialengagement", "N/A")
            },
            "weekly_progress": {
                "assessment_trend": {
                    "status": progress_status,
                    "reason": progress_reason
                },
                "emotional_signals": {
                    "status": emotional_signal_status,
                    "note": "Based on recent conversations, not assessment scores."
                }
            },
            "prediction": {
                "condition": assessment.get("predictedcondition", "N/A"),
                "confidence": (
                    f"{(float(assessment.get('confidence', 0)) * 100):.0f}%"
                    if float(assessment.get("confidence", 0)) <= 1
                    else f"{float(assessment.get('confidence', 0)):.0f}%"
                )
            },
            "chat": {
                "summary": chat_summary.get("gemini_summary", "No recent conversations"),
                "active_days": chat_summary.get("active_days", 0),
                "total_messages": chat_summary.get("total_messages", 0),
                "themes": chat_summary.get("themes_detected", "N/A")
            }
        }

        # ---------- Crisis insert ----------
        report_data["is_crisis"] = is_crisis
        report_data["crisis_text"] = (
            "Your chats include language that may indicate severe emotional distress. "
            "If you are in immediate danger, call Tele-MANAS (14416) or your local emergency services."
            if is_crisis else ""
        )

        # ---------- AI Insight ----------
        total_dass = (
            report_data["dass_scores"]["depression"]
            + report_data["dass_scores"]["anxiety"]
            + report_data["dass_scores"]["stress"]
        )

        try:
            sleep_score = float(report_data["lifestyle"]["sleep"].split("/")[0])
        except:
            sleep_score = 5.0

        user_name = session.get("user_name", "there")

        report_data["ai_insight"] = generate_gemini_weekly_insight(
            dass_total=total_dass,
            themes=report_data["chat"]["themes"],
            sleep_score=sleep_score,
            is_crisis=is_crisis,
            progress_status=progress_status,
            chat_summary=report_data["chat"]["summary"],
            user_name=user_name
        )

        insert_weekly_report(user_id, start_date.date(), end_date.date(), "full", report_data)
        return render_template("weekly_report_full.html", report=report_data)

    # ======================================================================
    # ----------------------------- CHAT ONLY -------------------------------
    # ======================================================================
    report_data = {
        "period": "Last 7 Days",
        "week_start": start_date.strftime("%Y-%m-%d"),
        "week_end": end_date.strftime("%Y-%m-%d"),
        "type": "chat_only",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "chat": {
            "summary": chat_summary.get("gemini_summary", "No recent conversations"),
            "active_days": chat_summary.get("active_days", 0),
            "total_messages": chat_summary.get("total_messages", 0),
            "themes": chat_summary.get("themes_detected", "N/A")
        },
        "is_crisis": is_crisis,
        "crisis_text": (
            "Your chats include language that may indicate emotional crisis. Please reach out to someone you trust or call Tele-MANAS (14416)."
            if is_crisis else ""
        )
    }

    report_data["weekly_progress"] = {
        "assessment_trend": {
            "status": "Insufficient Data",
            "reason": "Assessment data is required to evaluate trend."
        },
        "emotional_signals": {
            "status": emotional_signal_status,
            "note": "Based on recent conversations."
        }
    }

    # Insight for chat-only
    report_data["ai_insight"] = generate_gemini_weekly_insight(
        dass_total=0,
        themes=report_data["chat"]["themes"],
        sleep_score=5,
        is_crisis=is_crisis,
        chat_summary=report_data["chat"]["summary"]
    )

    insert_weekly_report(user_id, start_date.date(), end_date.date(), "chat_only", report_data)
    return render_template("weekly_report_chat.html", report=report_data)



@app.route('/weekly-report-history')
def weekly_report_history():

    user_id = session['user_id']
    reports = get_user_weekly_reports(user_id)
    return render_template('weekly_report_history.html', reports=reports)


@app.route('/weekly-report-view/<int:report_id>')
def view_weekly_report(report_id):

    user_id = session['user_id']
    report = get_weekly_report_by_id(report_id, user_id)

    if not report:
        flash("Report not found or access denied.", "danger")
        return redirect(url_for('weekly_report_history'))

    report_data = json.loads(report['report_data'])

    if report['report_type'] == 'full':
        return render_template('weekly_report_full.html', report=report_data)
    else:
        return render_template('weekly_report_chat.html', report=report_data)

@app.route('/test-gemini')
def test_gemini():
    """Test Gemini API integration"""
    try:
        from chatbot.gemini_client import create_chat_reply
        test_prompt = "Analyze: User said 'Work stress is overwhelming' then 'Breathing helps a bit'"
        response = create_chat_reply(test_prompt, [], False, "")
        return f"""
        <h2>✅ GEMINI WORKING!</h2>
        <p><strong>Raw Response:</strong> {response[:300]}...</p>
        <hr>
        <a href="/dashboard" class="btn btn-primary">Back to Dashboard</a>
        """
    except ImportError:
        return "<h2>❌ Error: chatbot.gemini_client not found</h2>"
    except Exception as e:
        return f"""
        <h2>❌ GEMINI ERROR</h2>
        <pre>{str(e)}</pre>
        <p>Check GEMINI_API_KEY in .env file</p>
        <a href="/dashboard" class="btn btn-primary">Back to Dashboard</a>
        """

@app.route('/delete-reports', methods=['POST'])
def delete_reports():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    report_ids = request.form.getlist("report_ids")

    if not report_ids:
        flash("No reports selected.", "warning")
        return redirect(url_for('weekly_report_history'))

    conn = get_db_connection()
    cursor = conn.cursor()

    placeholders = ", ".join(["%s"] * len(report_ids))

    query = f"""
        UPDATE weekly_reports
        SET is_deleted = TRUE
        WHERE report_id IN ({placeholders})
        AND user_id = %s
    """

    values = report_ids + [session['user_id']]
    cursor.execute(query, values)

    conn.commit()
    cursor.close()
    conn.close()

    flash(f"Removed {len(report_ids)} report(s) from history.", "success")
    return redirect(url_for('weekly_report_history'))



if __name__ == "__main__":
    # while debugging it's sometimes helpful to set use_reloader=False if you still see weird thread errors;
    # but generally this is fine.
    app.run(host="0.0.0.0", port=5000, debug=True)
