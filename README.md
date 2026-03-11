# WellMind – Mental Health Monitoring System

## Overview

WellMind is a web-based mental health monitoring platform designed to help users understand their emotional well-being through structured self-assessment and lifestyle reflection. The system integrates the **DASS-21 (Depression, Anxiety, and Stress Scale)** assessment with lifestyle factors such as sleep quality, physical activity, screen time, and social engagement. A **LightGBM machine learning model** analyzes these inputs to identify emotional patterns, while **SHAP explainable AI** provides transparent insights into the factors influencing predictions. The platform also includes a **Gemini-powered chatbot** that offers supportive interaction and a **weekly trend reporting system** to help users track changes in their emotional state over time.

---

## Features

* User authentication and profile management
* **DASS-21 emotional assessment** for stress, anxiety, and depression
* Lifestyle data tracking (sleep quality, exercise, screen time, social interaction)
* **Machine learning prediction using LightGBM**
* **Explainable AI visualization using SHAP**
* Gemini-based chatbot for supportive conversations
* Weekly emotional trend reports and insights
* Crisis detection logic for concerning language patterns

---

## Technologies Used

### Backend

* Python
* Flask

### Machine Learning

* LightGBM
* Scikit-learn
* SHAP

### Data Processing

* Pandas
* NumPy

### Visualization

* Matplotlib
* Seaborn

### AI Integration

* Google Gemini API

### Database

* MySQL

---

## Project Structure

```text
WellMind
│
├── app.py
├── ablation_study.py
├── accuracy_check.py
├── diagnostics.py
├── improve_dataset.py
├── train_lightgbm_model.py
│
├── models/
├── chatbot/
├── templates/
├── static/
├── data/
│
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Installation

Clone the repository:

```
git clone https://github.com/yourusername/wellmind-mental-health-monitor.git
cd wellmind-mental-health-monitor
```

Create a virtual environment:

```
python -m venv venv
```

Activate environment:

```
venv\Scripts\activate
```

Install dependencies:

```
pip install -r requirements.txt
```

---

## Running the Application

```
python app.py
```

Then open your browser and go to:

```
http://localhost:5000
```

---

## Disclaimer

This system is designed for **educational and self-reflection purposes only** and does not replace professional mental health diagnosis or treatment.

---

## Author

**Vidya K T**  
MCA Student – Bangalore Institute of Technology

Developed as part of an academic project for the MCA program.

