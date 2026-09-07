# AgileFlow - Agile Project Management System

**AgileFlow** is an Agile project management web application developed by **Team 2 (Project Pulse)** for **FIT2101 Software Engineering Process and Management** at Monash University.

---

## ⚡ Quick Start (Run in 3 Easy Steps)

```bash
# 1. Clone the repository and enter the directory
git clone https://git.infotech.monash.edu/fit2101/fit2101-s2-2026/fit2101-group-repo/MA_Monday1230pm_Team2.git
cd MA_Monday1230pm_Team2

# 2. Create a virtual environment and install Django
python -m venv fit2101.venv
.\fit2101.venv\Scripts\activate  # Windows
pip install django

# 3. Run the application (Automatically migrates, seeds data, and starts server)
python run.py
```

👉 Open your browser at: **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

---

## 🔐 Login Instructions

By running `python run.py`, sample data is automatically seeded, including accounts for the team members.

You can log into the application (or the Django Admin panel at `/admin/`) using any of the following usernames. **The default password for all seeded accounts is:** `password123`

Available usernames:
- `chloe`
- `hiromu`
- `ethan`
- `siddharth`
- `yaoxing`

---

## 🧪 Run Automated Tests

```bash
python manage.py test backlog
```

---

## 👥 Team 2 (Project Pulse)

* **Ethan Tiang Yong Xuan** (35626127) - Scrum Master
* **Chloe Lai Phui Yan** (35622342) - Product Owner
* **Hiromu Tao** (36557609) - Lead Developer
* **Siddharth Mahendran** (33590656) - UI/UX Lead
* **Li YaoXing** (35578009) - QA & DevOps Lead

---

## 📌 Features in Sprint 1 (Iteration 1)

* **`US-03: View Product Backlog`**: 4-column structured list view displaying Task Name, Tags (`UI, UX`, `Front-end`, `Database`), Priority color badges (`Low` = Lime-Green, `Medium`/`Important` = Yellow/Orange, `Urgent` = Red), Story Point box (0–10), Sprints sidebar with status pills, tag filtering, and sorting dropdown.
