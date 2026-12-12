"""Calorie Tracker for Pakistani meals - Streamlit UI + Groq AI helper."""
import json
import os
import re
import uuid
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from groq import Groq

st.set_page_config(page_title="Calorie Tracker", page_icon="🥗")

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

GROQ_MODEL = "llama-3.3-70b-versatile"  # free Groq model; change here if Groq retires it
MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]
SEXES = ["Female", "Male"]

ACTIVITY = {
    "Sedentary (little or no exercise)": 1.2,
    "Light (exercise 1-3 days a week)": 1.375,
    "Moderate (exercise 3-5 days a week)": 1.55,
    "Very active (hard exercise 6-7 days a week)": 1.725,
}
GOALS = ["Maintain weight", "Gradual loss", "Gradual gain"]
MIN_KCAL = {"Female": 1200, "Male": 1500}  # safe daily minimum, never go below
MACRO_SPLIT = {"p": 0.20, "c": 0.50, "f": 0.30}  # share of calories
KCAL_PER_G = {"p": 4, "c": 4, "f": 9}
AI_LIMIT_PER_USER = 5   # free AI requests per profile per day
AI_LIMIT_GLOBAL = 200   # safety cap for all visitors together per day (protects the shared Groq key)

BLOCKED_MSG = (
    "Calorie targets are not given for people under 18, or during pregnancy or "
    "breastfeeding, because needs are different and change quickly. Please talk to a "
    "registered dietitian or your doctor. You can still use the food log as a diary."
)

# ----------------------------------------------------------------------------
# Food database: name, portion, grams (or ml), kcal, protein, carbs, fat
# Approximate averages for home-style cooking; recipes vary, so edit or add
# your own foods in the "My foods" tab for better accuracy.
# ----------------------------------------------------------------------------
FOODS_RAW = [
    ("Roti (chapati)", "1 medium", 40, 120, 3.5, 22, 2),
    ("Roti with ghee", "1 medium", 45, 150, 3.5, 22, 5.5),
    ("Paratha (plain)", "1 medium", 80, 260, 5, 33, 12),
    ("Aloo paratha", "1 medium", 120, 300, 6, 40, 13),
    ("Naan", "1 piece", 90, 260, 8, 46, 5),
    ("Puri", "1 piece", 35, 130, 2.5, 15, 7),
    ("Chawal (boiled rice)", "1 cup cooked", 160, 205, 4.2, 45, 0.4),
    ("Chicken biryani", "1 plate", 350, 530, 22, 65, 20),
    ("Chicken pulao", "1 plate", 300, 440, 20, 55, 15),
    ("Khichdi", "1 plate", 250, 300, 10, 50, 6),
    ("Daal masoor", "1 katori", 150, 180, 10, 24, 5),
    ("Daal chana", "1 katori", 150, 220, 11, 28, 7),
    ("Daal mash", "1 katori", 150, 200, 11, 25, 6),
    ("Chicken salan", "1 katori", 200, 280, 24, 6, 18),
    ("Chicken karahi", "1 katori", 200, 320, 26, 7, 21),
    ("Gosht (beef/mutton) salan", "1 katori", 200, 360, 24, 6, 26),
    ("Nihari", "1 bowl", 250, 450, 28, 8, 34),
    ("Haleem", "1 katori", 200, 260, 16, 22, 12),
    ("Seekh kabab", "1 piece", 60, 140, 10, 2, 10),
    ("Chapli kabab", "1 piece", 100, 250, 15, 8, 18),
    ("Chicken tikka", "2 pieces", 100, 165, 25, 3, 6),
    ("Fish fry", "1 piece", 100, 220, 20, 7, 12),
    ("Aloo gobi", "1 katori", 150, 150, 3, 16, 8),
    ("Aloo sabzi", "1 katori", 150, 170, 3, 22, 8),
    ("Bhindi", "1 katori", 150, 140, 3, 10, 10),
    ("Palak (saag)", "1 katori", 150, 150, 5, 8, 11),
    ("Chana masala", "1 katori", 150, 230, 10, 30, 8),
    ("Rajma", "1 katori", 150, 190, 9, 27, 5),
    ("Egg (boiled)", "1 egg", 50, 75, 6.3, 0.6, 5.3),
    ("Egg (fried)", "1 egg", 46, 90, 6, 0.4, 7),
    ("Omelette", "2 eggs", 110, 200, 13, 2, 15),
    ("Dahi (yogurt)", "1 katori", 100, 62, 3.5, 4.7, 3.3),
    ("Raita", "1 katori", 100, 68, 3, 6, 3.5),
    ("Lassi (sweet)", "1 glass", 250, 230, 7, 36, 6),
    ("Chai (milk + sugar)", "1 cup", 150, 78, 2.5, 10, 3),
    ("Chai (milk, no sugar)", "1 cup", 150, 46, 2.5, 3.5, 2.5),
    ("Milk (full cream)", "1 glass", 250, 160, 8, 12, 9),
    ("Banana", "1 medium", 118, 105, 1.3, 27, 0.4),
    ("Apple", "1 medium", 180, 95, 0.5, 25, 0.3),
    ("Mango", "1 cup sliced", 165, 100, 1.4, 25, 0.6),
    ("Orange / malta", "1 medium", 130, 62, 1.2, 15, 0.2),
    ("Khajoor (dates)", "3 pieces", 20, 60, 0.5, 14.5, 0.1),
    ("Samosa (fried)", "1 piece", 70, 190, 3.5, 20, 11),
    ("Pakora", "5 pieces", 80, 220, 5, 18, 14),
    ("Chana chaat", "1 plate", 150, 210, 9, 30, 5),
    ("Tea biscuits", "2 biscuits", 16, 75, 1, 11, 3),
    ("Rusk", "1 piece", 12, 50, 1.4, 9, 1),
    ("Almonds (badam)", "10 pieces", 12, 72, 2.5, 2.6, 6),
    ("Peanuts (roasted)", "1 small handful", 30, 170, 7.5, 5, 14),
    ("Cold drink (can)", "1 can", 330, 140, 0, 35, 0),
    ("Bread (white)", "1 slice", 30, 80, 2.7, 15, 1),
    ("Sooji halwa", "1 katori", 100, 280, 3.5, 40, 12.5),
    ("Kheer", "1 katori", 150, 230, 6, 34, 8),
    ("Gulab jamun", "1 piece", 40, 150, 2, 23, 6),
    ("Ghee", "1 teaspoon", 5, 45, 0, 0, 5),
]
FOODS = [
    {"name": n, "portion": pt, "grams": g, "kcal": k, "p": p, "c": c, "f": f}
    for n, pt, g, k, p, c, f in FOODS_RAW
]

# ----------------------------------------------------------------------------
# Styling: large buttons, works in light and dark mode (theme colours are
# inherited from Streamlit's own theme, switch it in the app menu).
# ----------------------------------------------------------------------------
st.markdown(
    """
<style>
.block-container {max-width: 820px; padding-top: 2rem;}
.stButton > button, .stDownloadButton > button {
    width: 100%; min-height: 3.2rem; font-size: 1.05rem; font-weight: 600;
    border-radius: 14px;
}
.stButton > button[kind="primary"] {background-color: #0f766e; border-color: #0f766e; color: #fff;}
.stButton > button[kind="primary"]:hover {background-color: #115e59; border-color: #115e59; color: #fff;}
div[data-testid="stMetricValue"] {font-size: 2rem;}
button[data-baseweb="tab"] {font-size: 1.05rem; padding: 0.7rem 1rem;}
</style>
""",
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# Storage (one JSON file per profile name, kept in the data/ folder)
# ----------------------------------------------------------------------------
def user_file(name: str) -> Path:
    safe = re.sub(r"[^a-z0-9_]", "", name.strip().lower().replace(" ", "_")) or "me"
    return DATA_DIR / f"{safe}.json"


def new_data() -> dict:
    return {"profile": {}, "custom_foods": [], "log": {}, "ai_usage": {}}


def load_data(path: Path) -> dict:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            for key, default in new_data().items():
                data.setdefault(key, default)
            return data
        except (json.JSONDecodeError, OSError):
            pass
    return new_data()


def init_user(name: str) -> None:
    path = user_file(name)
    if st.session_state.get("path") != path:
        st.session_state.path = path
        st.session_state.data = load_data(path)


def save() -> None:
    text = json.dumps(st.session_state.data, indent=2)
    st.session_state.path.write_text(text, encoding="utf-8")


def flash(kind: str, message: str) -> None:
    st.session_state.flash = (kind, message)


def pos(options: list, value, default: int = 0) -> int:
    return options.index(value) if value in options else default


# ----------------------------------------------------------------------------
# Calculations (simple and explainable)
# ----------------------------------------------------------------------------
def compute_target(p: dict) -> dict:
    """Mifflin-St Jeor BMR x activity factor, goal adjustment, safety floor."""
    if p["age"] < 18 or (p["sex"] == "Female" and p.get("pregnant")):
        return {"blocked": True}
    sex_term = 5 if p["sex"] == "Male" else -161
    bmr = 10 * p["weight"] + 6.25 * p["height_cm"] - 5 * p["age"] + sex_term
    factor = ACTIVITY[p["activity"]]
    tdee = bmr * factor
    if p["goal"] == "Gradual loss":
        adjust = -min(500, 0.20 * tdee)  # at most 500 kcal or 20% below
    elif p["goal"] == "Gradual gain":
        adjust = 300
    else:
        adjust = 0
    raw = tdee + adjust
    floor = MIN_KCAL[p["sex"]]
    target = round(max(raw, floor))
    macros = {k: round(target * share / KCAL_PER_G[k]) for k, share in MACRO_SPLIT.items()}
    return {
        "blocked": False, "sex_term": sex_term, "bmr": bmr, "factor": factor,
        "tdee": tdee, "adjust": adjust, "raw": raw, "floor": floor,
        "floored": raw < floor, "target": target, "macros": macros,
    }


def totals(entries: list) -> dict:
    return {k: sum(e[k] * e["servings"] for e in entries) for k in ("kcal", "p", "c", "f")}


def entries_for(day: date) -> list:
    return st.session_state.data["log"].get(day.isoformat(), [])


def all_foods() -> list:
    return FOODS + st.session_state.data["custom_foods"]


def current_target():
    p = st.session_state.data["profile"]
    return compute_target(p) if p else None


# ----------------------------------------------------------------------------
# Groq AI helper
# ----------------------------------------------------------------------------
@st.cache_resource
def global_ai_counter() -> dict:
    """Shared by every visitor while the app is running."""
    return {"day": "", "count": 0}


def today_ai_usage() -> dict:
    today = date.today().isoformat()
    usage = st.session_state.data.setdefault("ai_usage", {})
    if usage.get("day") != today:
        usage.clear()
        usage.update(day=today, count=0)
    return usage


def ai_left() -> int:
    return max(AI_LIMIT_PER_USER - today_ai_usage()["count"], 0)


def check_ai_limits():
    """Returns an error message if the daily limit is reached, else None."""
    today = date.today().isoformat()
    shared = global_ai_counter()
    if shared["day"] != today:
        shared.update(day=today, count=0)
    if ai_left() == 0:
        return (f"You have used your {AI_LIMIT_PER_USER} free AI requests for today. "
                "They reset tomorrow, and everything else in the app still works.")
    if shared["count"] >= AI_LIMIT_GLOBAL:
        return "The free AI has reached its daily limit for all users. Please try again tomorrow."
    return None


def record_ai_use() -> None:
    today_ai_usage()["count"] += 1
    global_ai_counter()["count"] += 1
    save()


def groq_chat(system: str, user: str, json_mode: bool = False):
    """Returns (text, error). Never raises."""
    try:
        key = st.secrets["GROQ_API_KEY"]
    except Exception:
        key = os.environ.get("GROQ_API_KEY")
    if not key:
        return None, "AI is off. Add GROQ_API_KEY in the app's Secrets to switch it on."
    limit_message = check_ai_limits()
    if limit_message:
        return None, limit_message
    try:
        extra = {"response_format": {"type": "json_object"}} if json_mode else {}
        reply = Groq(api_key=key).chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.3,
            max_tokens=400,
            **extra,
        )
        record_ai_use()  # only successful requests are counted
        return reply.choices[0].message.content, None
    except Exception as exc:  # network, quota, model name, etc.
        return None, f"The AI request did not work: {exc}"


TIP_SYSTEM = (
    "You are a kind, encouraging eating-habits coach for adults in Pakistan. "
    "Never shame, scold or use guilt. Never suggest skipping meals or eating below the "
    "person's target. No medical claims. Reply in at most 3 short, simple sentences "
    "with one practical idea using common Pakistani foods."
)
ESTIMATE_SYSTEM = (
    "You estimate nutrition for one portion of a food, usually Pakistani home cooking. "
    'Reply only with JSON: {"grams": number, "kcal": number, "protein": number, '
    '"carbs": number, "fat": number}. Use typical average values.'
)


# ----------------------------------------------------------------------------
# Custom food form (callbacks run before widgets are drawn, so they can reset them)
# ----------------------------------------------------------------------------
CF_DEFAULTS = {"cf_name": "", "cf_portion": "", "cf_grams": 100.0, "cf_kcal": 0.0,
               "cf_p": 0.0, "cf_c": 0.0, "cf_f": 0.0}
for _k, _v in CF_DEFAULTS.items():
    st.session_state.setdefault(_k, _v)


def ai_estimate() -> None:
    s = st.session_state
    if not s.cf_name.strip():
        flash("warning", "Type the food name first.")
        return
    text, err = groq_chat(
        ESTIMATE_SYSTEM, f"Food: {s.cf_name}\nPortion: {s.cf_portion or '1 serving'}", json_mode=True
    )
    if err:
        flash("warning", err)
        return
    try:
        v = json.loads(text)
        s.cf_grams = min(max(float(v["grams"]), 1.0), 2000.0)
        s.cf_kcal = min(max(float(v["kcal"]), 0.0), 3000.0)
        s.cf_p = min(max(float(v["protein"]), 0.0), 300.0)
        s.cf_c = min(max(float(v["carbs"]), 0.0), 500.0)
        s.cf_f = min(max(float(v["fat"]), 0.0), 300.0)
        flash("info", "AI estimate filled in. It is only a guess, so please check the numbers before adding.")
    except (ValueError, KeyError, TypeError):
        flash("warning", "The AI answer could not be read. Please enter the values yourself.")


def add_custom_food() -> None:
    s = st.session_state
    name = s.cf_name.strip()
    if not name:
        flash("warning", "Please enter a food name.")
        return
    s.data["custom_foods"].append({
        "name": name, "portion": s.cf_portion.strip() or "1 serving",
        "grams": s.cf_grams, "kcal": s.cf_kcal, "p": s.cf_p, "c": s.cf_c, "f": s.cf_f,
    })
    save()
    for k, v in CF_DEFAULTS.items():
        s[k] = v
    flash("success", f"Added {name} to your foods.")


# ----------------------------------------------------------------------------
# Tabs
# ----------------------------------------------------------------------------
def dashboard_tab(day: date) -> None:
    result = current_target()
    entries = entries_for(day)
    eaten = totals(entries)
    st.subheader("Today" if day == date.today() else day.strftime("%A, %d %B"))

    if result is None:
        st.info("Start in the Profile tab: add your details to get a daily target.")
    elif result["blocked"]:
        st.info(BLOCKED_MSG)

    if result and not result["blocked"]:
        target = result["target"]
        remaining = target - eaten["kcal"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Target", f"{target}")
        c2.metric("Eaten", f"{eaten['kcal']:.0f}")
        c3.metric("Remaining" if remaining >= 0 else "Over", f"{abs(remaining):.0f}")
        st.progress(min(eaten["kcal"] / target, 1.0))
        if remaining >= 0:
            st.caption(f"You have about {remaining:.0f} kcal left for the day.")
        else:
            st.caption("A little over today's target, and that is okay. One day does not "
                       "undo your progress, and tomorrow is a fresh start.")
        macro_goals = result["macros"]
    else:
        st.metric("Calories eaten", f"{eaten['kcal']:.0f} kcal")
        macro_goals = None

    st.markdown("##### Macros")
    cols = st.columns(3)
    for col, (key, label) in zip(cols, [("p", "Protein"), ("c", "Carbs"), ("f", "Fat")]):
        col.metric(label, f"{eaten[key]:.0f} g")
        if macro_goals:
            col.progress(min(eaten[key] / macro_goals[key], 1.0))
            col.caption(f"Goal {macro_goals[key]} g")

    st.markdown("##### Last 7 days")
    days = [day - timedelta(days=i) for i in range(6, -1, -1)]
    values = [totals(entries_for(d))["kcal"] for d in days]
    st.bar_chart(pd.DataFrame({"Day": pd.to_datetime(days), "Calories": values}), x="Day", y="Calories")
    logged = [v for v in values if v > 0]
    if logged:
        st.caption(f"Average on days you logged: {sum(logged) / len(logged):.0f} kcal "
                   f"({len(logged)} of 7 days logged).")

    if result and not result["blocked"] and entries:
        if st.button("💡 Get a friendly tip for today", type="primary"):
            foods = ", ".join(e["name"] for e in entries)
            prompt = (f"Goal: {st.session_state.data['profile']['goal']}. "
                      f"Target {result['target']} kcal, eaten {eaten['kcal']:.0f} kcal, "
                      f"protein {eaten['p']:.0f} g. Foods eaten today: {foods}.")
            with st.spinner("Thinking..."):
                text, err = groq_chat(TIP_SYSTEM, prompt)
            st.warning(err) if err else st.info(text)
        st.caption(f"AI requests left today: {ai_left()}")


def log_tab(day: date) -> None:
    st.subheader("Add food")
    foods = all_foods()
    i = st.selectbox("Food (type to search)", range(len(foods)),
                     format_func=lambda k: f"{foods[k]['name']} - {foods[k]['portion']}")
    c1, c2 = st.columns(2)
    meal = c1.selectbox("Meal", MEALS)
    servings = c2.number_input("Number of portions", 0.25, 20.0, 1.0, 0.25)
    f = foods[i]
    st.caption(f"{servings:g} x {f['portion']} ({f['grams']:g} g) = {f['kcal'] * servings:.0f} kcal · "
               f"P {f['p'] * servings:.0f} g · C {f['c'] * servings:.0f} g · F {f['f'] * servings:.0f} g")
    if st.button("Add to log", type="primary"):
        entry = {"id": uuid.uuid4().hex[:8], "meal": meal, "name": f["name"], "portion": f["portion"],
                 "servings": servings, "kcal": f["kcal"], "p": f["p"], "c": f["c"], "f": f["f"]}
        st.session_state.data["log"].setdefault(day.isoformat(), []).append(entry)
        save()
        flash("success", f"Added {f['name']} to {meal.lower()}.")
        st.rerun()

    st.divider()
    entries = entries_for(day)
    if not entries:
        st.info("Nothing logged for this day yet. Add your first meal above.")
    for m in MEALS:
        meal_entries = [e for e in entries if e["meal"] == m]
        if not meal_entries:
            continue
        st.markdown(f"#### {m} · {totals(meal_entries)['kcal']:.0f} kcal")
        for e in meal_entries:
            with st.container(border=True):
                st.markdown(f"**{e['name']}** ({e['portion']})")
                t = totals([e])
                st.caption(f"{t['kcal']:.0f} kcal · P {t['p']:.0f} g · C {t['c']:.0f} g · F {t['f']:.0f} g")
                a, b = st.columns(2)
                new_serv = a.number_input("Portions", 0.25, 20.0, float(e["servings"]), 0.25, key=f"s_{e['id']}")
                new_meal = b.selectbox("Meal", MEALS, index=pos(MEALS, e["meal"]), key=f"m_{e['id']}")
                b1, b2 = st.columns(2)
                if b1.button("Save changes", key=f"save_{e['id']}"):
                    e["servings"], e["meal"] = new_serv, new_meal
                    save()
                    flash("success", "Changes saved.")
                    st.rerun()
                if b2.button("Delete", key=f"del_{e['id']}"):
                    st.session_state.data["log"][day.isoformat()] = [x for x in entries if x["id"] != e["id"]]
                    save()
                    flash("success", "Entry deleted.")
                    st.rerun()


def foods_tab() -> None:
    st.subheader("Add your own food")
    st.text_input("Food name", key="cf_name", placeholder="e.g. Mummy's aloo keema")
    st.text_input("Portion", key="cf_portion", placeholder="e.g. 1 katori")
    st.button("✨ Estimate with AI", on_click=ai_estimate)
    st.caption(f"AI requests left today: {ai_left()}")
    c1, c2 = st.columns(2)
    c1.number_input("Grams (or ml) per portion", 1.0, 2000.0, step=10.0, key="cf_grams")
    c2.number_input("Calories (kcal)", 0.0, 3000.0, step=10.0, key="cf_kcal")
    c3, c4, c5 = st.columns(3)
    c3.number_input("Protein (g)", 0.0, 300.0, step=1.0, key="cf_p")
    c4.number_input("Carbs (g)", 0.0, 500.0, step=1.0, key="cf_c")
    c5.number_input("Fat (g)", 0.0, 300.0, step=1.0, key="cf_f")
    st.button("Save food", type="primary", on_click=add_custom_food)

    st.divider()
    st.markdown("#### My foods")
    custom = st.session_state.data["custom_foods"]
    if not custom:
        st.info("Foods you add will appear here and in the Food log.")
    for idx, food in enumerate(custom):
        with st.container(border=True):
            st.markdown(f"**{food['name']}** ({food['portion']})")
            st.caption(f"{food['kcal']:.0f} kcal · P {food['p']:.0f} g · C {food['c']:.0f} g · F {food['f']:.0f} g")
            if st.button("Delete food", key=f"delfood_{idx}"):
                custom.pop(idx)
                save()
                flash("success", "Food deleted. Past log entries are not changed.")
                st.rerun()


def profile_tab() -> None:
    p = st.session_state.data["profile"]
    st.subheader("Your profile")
    c1, c2 = st.columns(2)
    age = c1.number_input("Age (years)", 1, 100, int(p.get("age", 25)))
    sex = c2.selectbox("Sex (used in the equation)", SEXES, index=pos(SEXES, p.get("sex")))
    pregnant = False
    if sex == "Female":
        pregnant = st.checkbox("I am pregnant or breastfeeding", value=bool(p.get("pregnant", False)))

    saved_cm = float(p.get("height_cm", 160.0))
    unit = st.radio("Height unit", ["cm", "ft / in"], horizontal=True)
    if unit == "cm":
        height_cm = st.number_input("Height (cm)", 100.0, 250.0, saved_cm, 1.0)
    else:
        total_in = saved_cm / 2.54
        f1, f2 = st.columns(2)
        feet = f1.number_input("Feet", 3, 8, min(max(int(total_in // 12), 3), 8))
        inches = f2.number_input("Inches", 0.0, 11.5, min(round(total_in % 12, 1), 11.5), 0.5)
        height_cm = (feet * 12 + inches) * 2.54

    weight = st.number_input("Weight (kg)", 25.0, 300.0, float(p.get("weight", 60.0)), 0.5)
    activity = st.selectbox("Activity level", list(ACTIVITY), index=pos(list(ACTIVITY), p.get("activity")))
    goal = st.selectbox("Goal", GOALS, index=pos(GOALS, p.get("goal")))

    if st.button("Save profile", type="primary"):
        st.session_state.data["profile"] = {
            "age": int(age), "sex": sex, "pregnant": pregnant, "height_cm": round(height_cm, 1),
            "weight": weight, "activity": activity, "goal": goal,
        }
        save()
        flash("success", "Profile saved.")
        st.rerun()

    result = current_target()
    if not result:
        return
    st.divider()
    if result["blocked"]:
        st.info(BLOCKED_MSG)
        return
    st.markdown("#### How your target is calculated")
    sign = "+ 5" if p["sex"] == "Male" else "- 161"
    adjust = result["adjust"]
    lines = [
        "Step 1  BMR (Mifflin-St Jeor)",
        f"        = 10 x {p['weight']:g} + 6.25 x {p['height_cm']:g} - 5 x {p['age']} {sign}",
        f"        = {result['bmr']:.0f} kcal",
        f"Step 2  Daily need = BMR x {result['factor']} = {result['tdee']:.0f} kcal",
        f"Step 3  Goal ({p['goal']}) = {adjust:+.0f} kcal  ->  {result['raw']:.0f} kcal",
        f"Step 4  Safe minimum for {p['sex'].lower()}s = {result['floor']} kcal",
        f"        Daily target = {result['target']} kcal",
        "",
        f"Macros (20% protein, 50% carbs, 30% fat): "
        f"{result['macros']['p']} g protein, {result['macros']['c']} g carbs, {result['macros']['f']} g fat",
    ]
    st.code("\n".join(lines), language=None)
    if result["floored"]:
        st.info(f"Your calculated goal was below {result['floor']} kcal, so your target is set to "
                f"{result['floor']} kcal, the lowest we recommend.")
    st.caption("This is a general estimate for healthy adults, not medical advice.")


# ----------------------------------------------------------------------------
# Sidebar and main layout
# ----------------------------------------------------------------------------
def backup_ui() -> None:
    with st.expander("Backup and restore"):
        st.caption("Download a copy of your data now and then, so you never lose it.")
        st.download_button("Download my data", json.dumps(st.session_state.data, indent=2),
                           file_name="calorie_tracker_backup.json", mime="application/json")
        upload = st.file_uploader("Restore from a backup file", type="json")
        if upload and st.button("Restore"):
            try:
                data = json.load(upload)
                if not all(k in data for k in ("profile", "custom_foods", "log")):
                    raise ValueError("missing keys")
                data["ai_usage"] = st.session_state.data.get("ai_usage", {})  # keep today's AI count
                st.session_state.data = data
                save()
                flash("success", "Backup restored.")
                st.rerun()
            except (ValueError, json.JSONDecodeError):
                st.error("That file is not a valid backup.")


with st.sidebar:
    st.header("🥗 Calorie Tracker")
    name = st.text_input("Profile name", value="me", help="Each name keeps its own separate data.")
    init_user(name)
    day = st.date_input("Date", value=date.today(), max_value=date.today())
    backup_ui()

if "flash" in st.session_state:
    kind, message = st.session_state.pop("flash")
    {"success": st.success, "warning": st.warning, "info": st.info}[kind](message)

tab_dash, tab_log, tab_foods, tab_profile = st.tabs(["📊 Dashboard", "🍽️ Food log", "➕ My foods", "👤 Profile"])
with tab_dash:
    dashboard_tab(day)
with tab_log:
    log_tab(day)
with tab_foods:
    foods_tab()
with tab_profile:
    profile_tab()
