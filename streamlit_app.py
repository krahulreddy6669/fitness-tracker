"""
Fitness Goal Tracker

A comprehensive fitness tracking app with:
- Dashboard with KPI cards and sparklines
- Workout logging with calorie estimation
- Goal setting with progress tracking
- Progress charts and analytics
- Adaptive suggestions based on workout patterns
- Achievement and streak system
"""

from datetime import date, datetime, timedelta
import random

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Fitness tracker",
    page_icon=":material/fitness_center:",
    layout="wide",
)

# =============================================================================
# Constants
# =============================================================================

EXERCISE_TYPES = ["Running", "Cycling", "Weight training", "Yoga", "Swimming", "HIIT", "Walking", "Stretching"]
INTENSITY_LABELS = {1: "Very light", 2: "Light", 3: "Moderate", 4: "Hard", 5: "Maximum"}
CHART_HEIGHT = 300

# Calories per minute by exercise type and intensity (approximate)
CALORIES_PER_MIN = {
    "Running": {1: 6, 2: 8, 3: 11, 4: 14, 5: 17},
    "Cycling": {1: 4, 2: 6, 3: 9, 4: 12, 5: 15},
    "Weight training": {1: 3, 2: 5, 3: 7, 4: 9, 5: 11},
    "Yoga": {1: 2, 2: 3, 3: 4, 4: 5, 5: 7},
    "Swimming": {1: 5, 2: 7, 3: 10, 4: 13, 5: 16},
    "HIIT": {1: 7, 2: 10, 3: 13, 4: 16, 5: 19},
    "Walking": {1: 2, 2: 3, 3: 4, 4: 6, 5: 8},
    "Stretching": {1: 1, 2: 2, 3: 3, 4: 3, 5: 4},
}

MOTIVATIONAL_QUOTES = [
    "The only bad workout is the one that didn't happen.",
    "Your body can stand almost anything. It's your mind that you have to convince.",
    "Strive for progress, not perfection.",
    "Don't count the days, make the days count.",
    "The pain you feel today will be the strength you feel tomorrow.",
    "Success is what comes after you stop making excuses.",
    "Push yourself because no one else is going to do it for you.",
    "Fitness is not about being better than someone else. It's about being better than you used to be.",
    "Wake up with determination. Go to bed with satisfaction.",
    "You don't have to be extreme, just consistent.",
    "It never gets easier, you just get stronger.",
    "Discipline is choosing between what you want now and what you want most.",
    "Small daily improvements over time lead to stunning results.",
    "The best project you'll ever work on is yourself.",
    "Fall in love with taking care of yourself.",
]

ACHIEVEMENTS = {
    "first_workout": {"name": "First step", "desc": "Logged your first workout", "icon": ":material/star:", "threshold": 1},
    "streak_3": {"name": "Getting going", "desc": "3-day workout streak", "icon": ":material/local_fire_department:", "threshold": 3},
    "streak_7": {"name": "Week warrior", "desc": "7-day workout streak", "icon": ":material/whatshot:", "threshold": 7},
    "streak_14": {"name": "Unstoppable", "desc": "14-day workout streak", "icon": ":material/bolt:", "threshold": 14},
    "streak_30": {"name": "Iron will", "desc": "30-day workout streak", "icon": ":material/diamond:", "threshold": 30},
    "workouts_10": {"name": "Dedicated", "desc": "Logged 10 workouts", "icon": ":material/fitness_center:", "threshold": 10},
    "workouts_25": {"name": "Committed", "desc": "Logged 25 workouts", "icon": ":material/military_tech:", "threshold": 25},
    "workouts_50": {"name": "Half century", "desc": "Logged 50 workouts", "icon": ":material/emoji_events:", "threshold": 50},
    "workouts_100": {"name": "Centurion", "desc": "Logged 100 workouts", "icon": ":material/workspace_premium:", "threshold": 100},
    "calories_5k": {"name": "Burner", "desc": "Burned 5,000 total calories", "icon": ":material/local_fire_department:", "threshold": 5000},
    "calories_25k": {"name": "Furnace", "desc": "Burned 25,000 total calories", "icon": ":material/whatshot:", "threshold": 25000},
    "variety_5": {"name": "All-rounder", "desc": "Tried 5 different exercises", "icon": ":material/interests:", "threshold": 5},
}


# =============================================================================
# Seed data generation
# =============================================================================


def generate_seed_data() -> list[dict]:
    """Generate 30 days of realistic seed workout data."""
    rng = random.Random(42)
    workouts = []
    today = date.today()

    for day_offset in range(30, 0, -1):
        workout_date = today - timedelta(days=day_offset)
        # ~70% chance of workout on any given day
        if rng.random() < 0.70:
            exercise = rng.choice(EXERCISE_TYPES[:6])  # Pick from main exercises
            intensity = rng.randint(2, 5)
            duration = rng.choice([20, 25, 30, 35, 40, 45, 50, 60])
            cals_per_min = CALORIES_PER_MIN[exercise][intensity]
            calories = int(duration * cals_per_min * rng.uniform(0.9, 1.1))

            workouts.append({
                "date": workout_date.isoformat(),
                "exercise": exercise,
                "duration": duration,
                "intensity": intensity,
                "calories": calories,
                "notes": "",
            })

    return workouts


# =============================================================================
# Session state initialization
# =============================================================================


def init_session_state():
    """Initialize all session state with seed data."""
    if "workouts" not in st.session_state:
        st.session_state.workouts = generate_seed_data()
    st.session_state.setdefault("weekly_workout_goal", 5)
    st.session_state.setdefault("weekly_calorie_goal", 3000)
    st.session_state.setdefault("unlocked_achievements", set())


init_session_state()


# =============================================================================
# Helper functions
# =============================================================================


def get_workouts_df() -> pd.DataFrame:
    """Convert workout log to DataFrame."""
    if not st.session_state.workouts:
        return pd.DataFrame(columns=["date", "exercise", "duration", "intensity", "calories", "notes"])
    df = pd.DataFrame(st.session_state.workouts)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values("date", ascending=False).reset_index(drop=True)


def calculate_streak(df: pd.DataFrame) -> int:
    """Calculate current consecutive workout day streak."""
    if df.empty:
        return 0
    dates = sorted(df["date"].dt.date.unique(), reverse=True)
    today = date.today()
    # Allow today or yesterday as most recent
    if dates[0] != today and dates[0] != today - timedelta(days=1):
        return 0
    streak = 1
    for i in range(1, len(dates)):
        if dates[i] == dates[i - 1] - timedelta(days=1):
            streak += 1
        else:
            break
    return streak


def get_this_week_workouts(df: pd.DataFrame) -> pd.DataFrame:
    """Get workouts from the current week (Mon-Sun)."""
    if df.empty:
        return df
    today = date.today()
    start_of_week = today - timedelta(days=today.weekday())
    return df[df["date"].dt.date >= start_of_week]


def check_achievements(df: pd.DataFrame) -> list[str]:
    """Check and unlock achievements, return newly unlocked ones."""
    if df.empty:
        return []

    newly_unlocked = []
    total_workouts = len(df)
    total_calories = int(df["calories"].sum())
    streak = calculate_streak(df)
    variety = df["exercise"].nunique()

    checks = {
        "first_workout": total_workouts >= 1,
        "streak_3": streak >= 3,
        "streak_7": streak >= 7,
        "streak_14": streak >= 14,
        "streak_30": streak >= 30,
        "workouts_10": total_workouts >= 10,
        "workouts_25": total_workouts >= 25,
        "workouts_50": total_workouts >= 50,
        "workouts_100": total_workouts >= 100,
        "calories_5k": total_calories >= 5000,
        "calories_25k": total_calories >= 25000,
        "variety_5": variety >= 5,
    }

    for key, met in checks.items():
        if met and key not in st.session_state.unlocked_achievements:
            st.session_state.unlocked_achievements.add(key)
            newly_unlocked.append(key)

    return newly_unlocked


def get_adaptive_suggestions(df: pd.DataFrame) -> list[dict]:
    """Generate adaptive fitness suggestions based on workout patterns."""
    suggestions = []
    if df.empty:
        suggestions.append({
            "icon": ":material/rocket_launch:",
            "title": "Start your journey",
            "text": "Log your first workout to get personalized suggestions. Even a 15-minute walk counts!",
            "color": "blue",
        })
        return suggestions

    today = date.today()
    recent = df[df["date"].dt.date >= today - timedelta(days=7)]
    last_14 = df[df["date"].dt.date >= today - timedelta(days=14)]

    # Rest day suggestion
    recent_dates = sorted(recent["date"].dt.date.unique(), reverse=True)
    if len(recent_dates) >= 1 and recent_dates[0] == today - timedelta(days=0):
        consecutive = 1
        for i in range(1, len(recent_dates)):
            if recent_dates[i] == recent_dates[i - 1] - timedelta(days=1):
                consecutive += 1
            else:
                break
        if consecutive >= 5:
            suggestions.append({
                "icon": ":material/self_improvement:",
                "title": "Consider a rest day",
                "text": f"You've worked out {consecutive} days in a row. Recovery is essential for muscle growth and injury prevention. Try light stretching or yoga tomorrow.",
                "color": "orange",
            })

    # Intensity progression
    if len(recent) >= 3:
        avg_recent_intensity = recent["intensity"].mean()
        if avg_recent_intensity < 3:
            suggestions.append({
                "icon": ":material/trending_up:",
                "title": "Push a little harder",
                "text": f"Your average intensity this week is {avg_recent_intensity:.1f}/5. Try bumping it up by one level in your next session to keep progressing.",
                "color": "blue",
            })
        elif avg_recent_intensity >= 4.5:
            suggestions.append({
                "icon": ":material/shield:",
                "title": "Watch your intensity",
                "text": "Your recent workouts have been very intense. Mix in some moderate sessions to avoid overtraining and reduce injury risk.",
                "color": "orange",
            })

    # Variety
    recent_types = recent["exercise"].nunique() if not recent.empty else 0
    if recent_types <= 1 and len(recent) >= 3:
        all_types = set(EXERCISE_TYPES[:6])
        used_types = set(recent["exercise"].unique())
        unused = list(all_types - used_types)
        if unused:
            suggestion = random.choice(unused)
            suggestions.append({
                "icon": ":material/interests:",
                "title": "Mix it up",
                "text": f"You've been doing the same exercise all week. Try **{suggestion}** to work different muscle groups and stay motivated.",
                "color": "blue",
            })

    # Declining activity
    if not last_14.empty:
        first_week = last_14[last_14["date"].dt.date < today - timedelta(days=7)]
        second_week = recent
        if len(first_week) > 0 and len(second_week) < len(first_week):
            drop = len(first_week) - len(second_week)
            suggestions.append({
                "icon": ":material/trending_down:",
                "title": "Activity is dropping",
                "text": f"You did {drop} fewer workout(s) this week compared to last week. A short 20-minute session can help you get back on track.",
                "color": "red",
            })

    # Calorie goal check
    week_cals = int(recent["calories"].sum()) if not recent.empty else 0
    goal = st.session_state.weekly_calorie_goal
    days_left = 7 - today.weekday()
    if days_left > 0 and week_cals < goal:
        remaining = goal - week_cals
        per_day = remaining // max(days_left, 1)
        if per_day > 0:
            suggestions.append({
                "icon": ":material/local_fire_department:",
                "title": "Calorie goal within reach",
                "text": f"You need {remaining:,} more calories to hit your weekly goal. That's about {per_day:,} calories per day over the remaining {days_left} days.",
                "color": "green",
            })

    # Duration suggestion
    if len(recent) >= 3:
        avg_duration = recent["duration"].mean()
        if avg_duration < 25:
            suggestions.append({
                "icon": ":material/timer:",
                "title": "Extend your sessions",
                "text": f"Your average workout is {avg_duration:.0f} minutes. Try adding 5-10 minutes to get more benefit from each session.",
                "color": "blue",
            })

    # Streak motivation
    streak = calculate_streak(df)
    if streak >= 3:
        suggestions.append({
            "icon": ":material/whatshot:",
            "title": f"{streak}-day streak!",
            "text": f"You're on fire with a {streak}-day streak. Keep going — consistency beats intensity every time.",
            "color": "green",
        })

    if not suggestions:
        suggestions.append({
            "icon": ":material/check_circle:",
            "title": "You're on track",
            "text": "Great balance of workouts, intensity, and variety. Keep doing what you're doing!",
            "color": "green",
        })

    return suggestions


# =============================================================================
# Page: Dashboard
# =============================================================================


def page_dashboard():
    df = get_workouts_df()
    newly_unlocked = check_achievements(df)

    # Show toast for new achievements
    for key in newly_unlocked:
        ach = ACHIEVEMENTS[key]
        st.toast(f"Achievement unlocked: {ach['name']}!", icon=ach["icon"])

    # Motivational quote
    quote = random.choice(MOTIVATIONAL_QUOTES)
    st.caption(f"*\"{quote}\"*")

    # KPI row
    streak = calculate_streak(df)
    this_week = get_this_week_workouts(df)
    week_workouts = len(this_week)
    week_calories = int(this_week["calories"].sum()) if not this_week.empty else 0
    total_workouts = len(df)

    # Sparkline data: last 7 days of calories
    spark_data = []
    for i in range(6, -1, -1):
        d = date.today() - timedelta(days=i)
        day_cals = int(df[df["date"].dt.date == d]["calories"].sum()) if not df.empty else 0
        spark_data.append(day_cals)

    # Sparkline data: last 7 days of workout count
    spark_workouts = []
    for i in range(6, -1, -1):
        d = date.today() - timedelta(days=i)
        day_count = len(df[df["date"].dt.date == d]) if not df.empty else 0
        spark_workouts.append(day_count)

    with st.container(horizontal=True):
        st.metric(
            ":material/local_fire_department: Current streak",
            f"{streak} days",
            f"{'Keep it up!' if streak >= 3 else 'Start today!'}",
            border=True,
        )
        st.metric(
            ":material/exercise: Workouts this week",
            f"{week_workouts}",
            f"Goal: {st.session_state.weekly_workout_goal}",
            border=True,
            chart_data=spark_workouts,
            chart_type="bar",
        )
        st.metric(
            ":material/local_fire_department: Calories this week",
            f"{week_calories:,}",
            f"Goal: {st.session_state.weekly_calorie_goal:,}",
            border=True,
            chart_data=spark_data,
            chart_type="line",
        )
        st.metric(
            ":material/fitness_center: Total workouts",
            f"{total_workouts}",
            f"{len(st.session_state.unlocked_achievements)} achievements",
            border=True,
        )

    # Goal progress bars
    col_a, col_b = st.columns(2)
    with col_a:
        with st.container(border=True):
            workout_pct = min(week_workouts / max(st.session_state.weekly_workout_goal, 1), 1.0)
            st.markdown(f"**Weekly workout progress** — {week_workouts}/{st.session_state.weekly_workout_goal}")
            st.progress(workout_pct)
    with col_b:
        with st.container(border=True):
            cal_pct = min(week_calories / max(st.session_state.weekly_calorie_goal, 1), 1.0)
            st.markdown(f"**Weekly calorie progress** — {week_calories:,}/{st.session_state.weekly_calorie_goal:,}")
            st.progress(cal_pct)

    # Recent workouts
    st.markdown("**Recent workouts**")
    if df.empty:
        st.info("No workouts yet. Log your first workout to get started!", icon=":material/add_circle:")
    else:
        display_df = df.head(10).copy()
        display_df["date"] = display_df["date"].dt.strftime("%b %d, %Y")
        display_df["intensity"] = display_df["intensity"].map(INTENSITY_LABELS)
        display_df["duration"] = display_df["duration"].astype(str) + " min"
        display_df["calories"] = display_df["calories"].apply(lambda x: f"{x:,}")
        display_df = display_df.drop(columns=["notes"], errors="ignore")
        display_df.columns = ["Date", "Exercise", "Duration", "Intensity", "Calories"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    # Achievements section
    with st.expander("Achievements", icon=":material/emoji_events:"):
        cols = st.columns(4)
        for i, (key, ach) in enumerate(ACHIEVEMENTS.items()):
            with cols[i % 4]:
                unlocked = key in st.session_state.unlocked_achievements
                if unlocked:
                    st.markdown(f"{ach['icon']} **{ach['name']}**")
                    st.badge(ach["desc"], color="green")
                else:
                    st.markdown(f":material/lock: ~~{ach['name']}~~")
                    st.caption(ach["desc"])


# =============================================================================
# Page: Log workout
# =============================================================================


def page_log_workout():
    st.markdown("#### :material/edit_note: Log a workout")

    with st.container(border=True):
        col1, col2 = st.columns(2)
        with col1:
            workout_date = st.date_input("Date", value=date.today(), max_value=date.today())
            exercise = st.selectbox("Exercise type", EXERCISE_TYPES)
        with col2:
            duration = st.number_input("Duration (minutes)", min_value=5, max_value=300, value=30, step=5)
            intensity = st.slider("Intensity", 1, 5, 3, format="%d")

        st.caption(f"Intensity: **{INTENSITY_LABELS[intensity]}**")

        notes = st.text_input("Notes (optional)", placeholder="e.g. Morning run in the park")

        # Calorie estimate
        cals_per_min = CALORIES_PER_MIN.get(exercise, {}).get(intensity, 5)
        estimated_calories = int(duration * cals_per_min)

        st.markdown(f":material/local_fire_department: Estimated burn: **{estimated_calories:,} calories**")

        if st.button(":material/add: Log workout", type="primary", use_container_width=True):
            workout = {
                "date": workout_date.isoformat(),
                "exercise": exercise,
                "duration": duration,
                "intensity": intensity,
                "calories": estimated_calories,
                "notes": notes,
            }
            st.session_state.workouts.append(workout)
            st.toast("Workout logged!", icon=":material/check_circle:")
            # Check achievements immediately
            df = get_workouts_df()
            newly_unlocked = check_achievements(df)
            for key in newly_unlocked:
                ach = ACHIEVEMENTS[key]
                st.toast(f"Achievement unlocked: {ach['name']}!", icon=ach["icon"])
            st.rerun()

    # Quick log presets
    st.markdown("**Quick log presets**")
    preset_cols = st.columns(4)
    presets = [
        ("Running 30min", "Running", 30, 3),
        ("HIIT 20min", "HIIT", 20, 4),
        ("Yoga 45min", "Yoga", 45, 2),
        ("Weights 40min", "Weight training", 40, 3),
    ]
    for i, (label, ex, dur, inten) in enumerate(presets):
        with preset_cols[i]:
            if st.button(f":material/bolt: {label}", use_container_width=True, key=f"preset_{i}"):
                cpm = CALORIES_PER_MIN[ex][inten]
                st.session_state.workouts.append({
                    "date": date.today().isoformat(),
                    "exercise": ex,
                    "duration": dur,
                    "intensity": inten,
                    "calories": int(dur * cpm),
                    "notes": "Quick log",
                })
                st.toast(f"Logged {label}!", icon=":material/check_circle:")
                st.rerun()


# =============================================================================
# Page: Goals
# =============================================================================


def page_goals():
    st.markdown("#### :material/flag: Goals")

    df = get_workouts_df()
    this_week = get_this_week_workouts(df)
    week_workouts = len(this_week)
    week_calories = int(this_week["calories"].sum()) if not this_week.empty else 0

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("**Weekly workout goal**")
            new_workout_goal = st.number_input(
                "Workouts per week",
                min_value=1,
                max_value=14,
                value=st.session_state.weekly_workout_goal,
                key="goal_workout_input",
            )
            if new_workout_goal != st.session_state.weekly_workout_goal:
                st.session_state.weekly_workout_goal = new_workout_goal

            pct = min(week_workouts / max(new_workout_goal, 1), 1.0)
            st.progress(pct)
            if pct >= 1.0:
                st.badge("Goal reached!", icon=":material/check:", color="green")
            else:
                st.caption(f"{week_workouts}/{new_workout_goal} workouts completed")

    with col2:
        with st.container(border=True):
            st.markdown("**Weekly calorie goal**")
            new_cal_goal = st.number_input(
                "Calories per week",
                min_value=500,
                max_value=20000,
                value=st.session_state.weekly_calorie_goal,
                step=500,
                key="goal_calorie_input",
            )
            if new_cal_goal != st.session_state.weekly_calorie_goal:
                st.session_state.weekly_calorie_goal = new_cal_goal

            pct = min(week_calories / max(new_cal_goal, 1), 1.0)
            st.progress(pct)
            if pct >= 1.0:
                st.badge("Goal reached!", icon=":material/check:", color="green")
            else:
                st.caption(f"{week_calories:,}/{new_cal_goal:,} calories burned")

    # Weekly summary over past 4 weeks
    st.markdown("**Past 4 weeks at a glance**")
    week_data = []
    for w in range(3, -1, -1):
        start = date.today() - timedelta(days=date.today().weekday() + 7 * w)
        end = start + timedelta(days=6)
        mask = (df["date"].dt.date >= start) & (df["date"].dt.date <= end) if not df.empty else pd.Series(dtype=bool)
        wk = df[mask] if not df.empty else pd.DataFrame()
        week_data.append({
            "Week": f"{start.strftime('%b %d')} – {end.strftime('%b %d')}",
            "Workouts": len(wk),
            "Calories": int(wk["calories"].sum()) if not wk.empty else 0,
            "Avg intensity": round(wk["intensity"].mean(), 1) if not wk.empty else 0,
            "Avg duration": f"{wk['duration'].mean():.0f} min" if not wk.empty else "—",
        })

    week_summary = pd.DataFrame(week_data)
    st.dataframe(week_summary, use_container_width=True, hide_index=True)


# =============================================================================
# Page: Progress
# =============================================================================


def page_progress():
    st.markdown("#### :material/analytics: Progress")

    df = get_workouts_df()
    if df.empty:
        st.info("Log some workouts to see your progress charts!", icon=":material/show_chart:")
        return

    time_range = st.segmented_control(
        "Time range",
        ["1W", "2W", "1M", "All"],
        default="1M",
        key="progress_time",
    )

    # Filter by time range
    if time_range == "1W":
        cutoff = date.today() - timedelta(days=7)
    elif time_range == "2W":
        cutoff = date.today() - timedelta(days=14)
    elif time_range == "1M":
        cutoff = date.today() - timedelta(days=30)
    else:
        cutoff = df["date"].dt.date.min()

    filtered = df[df["date"].dt.date >= cutoff].copy()
    if filtered.empty:
        st.info("No workouts in selected time range.", icon=":material/info:")
        return

    # Row 1: Calories trend and workout frequency
    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("**Calories burned per day**")
            daily_cals = filtered.groupby(filtered["date"].dt.date)["calories"].sum().reset_index()
            daily_cals.columns = ["date", "calories"]
            daily_cals["date"] = pd.to_datetime(daily_cals["date"])
            daily_cals = daily_cals.sort_values("date")
            daily_cals["7_day_ma"] = daily_cals["calories"].rolling(7, min_periods=1).mean()

            base = alt.Chart(daily_cals).encode(
                x=alt.X("date:T", title=None),
            )
            bars = base.mark_bar(opacity=0.4, color="#00E676").encode(
                y=alt.Y("calories:Q", title="Calories"),
                tooltip=[
                    alt.Tooltip("date:T", title="Date", format="%b %d"),
                    alt.Tooltip("calories:Q", title="Calories", format=","),
                ],
            )
            line = base.mark_line(color="#00E5FF", strokeWidth=2.5).encode(
                y=alt.Y("7_day_ma:Q"),
                tooltip=[
                    alt.Tooltip("date:T", title="Date", format="%b %d"),
                    alt.Tooltip("7_day_ma:Q", title="7-day avg", format=",.0f"),
                ],
            )
            st.altair_chart((bars + line).properties(height=CHART_HEIGHT), use_container_width=True)

    with col2:
        with st.container(border=True):
            st.markdown("**Workout frequency**")
            daily_count = filtered.groupby(filtered["date"].dt.date).size().reset_index(name="workouts")
            daily_count["date"] = pd.to_datetime(daily_count["date"])
            chart = (
                alt.Chart(daily_count)
                .mark_bar(color="#00E676", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("date:T", title=None),
                    y=alt.Y("workouts:Q", title="Workouts", axis=alt.Axis(tickMinStep=1)),
                    tooltip=[
                        alt.Tooltip("date:T", title="Date", format="%b %d"),
                        alt.Tooltip("workouts:Q", title="Workouts"),
                    ],
                )
                .properties(height=CHART_HEIGHT)
            )
            st.altair_chart(chart, use_container_width=True)

    # Row 2: Exercise distribution and intensity trend
    col3, col4 = st.columns(2)

    with col3:
        with st.container(border=True):
            st.markdown("**Exercise distribution**")
            dist = filtered["exercise"].value_counts().reset_index()
            dist.columns = ["exercise", "count"]
            chart = (
                alt.Chart(dist)
                .mark_arc(innerRadius=60, outerRadius=110)
                .encode(
                    theta=alt.Theta("count:Q"),
                    color=alt.Color("exercise:N", title=None, legend=alt.Legend(orient="bottom")),
                    tooltip=[
                        alt.Tooltip("exercise:N", title="Exercise"),
                        alt.Tooltip("count:Q", title="Sessions"),
                    ],
                )
                .properties(height=CHART_HEIGHT)
            )
            st.altair_chart(chart, use_container_width=True)

    with col4:
        with st.container(border=True):
            st.markdown("**Intensity over time**")
            intensity_data = filtered[["date", "intensity"]].copy()
            intensity_data["date"] = intensity_data["date"].dt.date
            daily_intensity = intensity_data.groupby("date")["intensity"].mean().reset_index()
            daily_intensity["date"] = pd.to_datetime(daily_intensity["date"])
            chart = (
                alt.Chart(daily_intensity)
                .mark_area(
                    opacity=0.4,
                    line={"color": "#FF6D00", "strokeWidth": 2},
                    color=alt.Gradient(
                        gradient="linear",
                        stops=[
                            alt.GradientStop(color="#FF6D00", offset=1),
                            alt.GradientStop(color="transparent", offset=0),
                        ],
                        x1=0, y1=1, x2=0, y2=0,
                    ),
                )
                .encode(
                    x=alt.X("date:T", title=None),
                    y=alt.Y("intensity:Q", title="Avg intensity", scale=alt.Scale(domain=[0, 5])),
                    tooltip=[
                        alt.Tooltip("date:T", title="Date", format="%b %d"),
                        alt.Tooltip("intensity:Q", title="Avg intensity", format=".1f"),
                    ],
                )
                .properties(height=CHART_HEIGHT)
            )
            st.altair_chart(chart, use_container_width=True)

    # Duration stats
    with st.container(border=True):
        st.markdown("**Duration by exercise type**")
        dur_data = filtered.groupby("exercise")["duration"].agg(["mean", "sum", "count"]).reset_index()
        dur_data.columns = ["Exercise", "Avg duration (min)", "Total duration (min)", "Sessions"]
        dur_data["Avg duration (min)"] = dur_data["Avg duration (min)"].round(0).astype(int)
        st.dataframe(dur_data, use_container_width=True, hide_index=True)


# =============================================================================
# Page: Suggestions
# =============================================================================


def page_suggestions():
    st.markdown("#### :material/lightbulb: Adaptive suggestions")
    st.caption("Personalized tips based on your recent workout patterns")

    df = get_workouts_df()
    suggestions = get_adaptive_suggestions(df)

    for s in suggestions:
        color_map = {"green": "green", "orange": "orange", "red": "red", "blue": "blue"}
        border_colors = {"green": "#00E676", "orange": "#FF6D00", "red": "#FF4081", "blue": "#00E5FF"}
        with st.container(border=True):
            st.markdown(f"{s['icon']} **{s['title']}**")
            st.markdown(s["text"])
            st.badge(s["color"].capitalize(), color=color_map.get(s["color"], "blue"))

    # Weekly summary stats for context
    if not df.empty:
        st.markdown("**Your recent stats at a glance**")
        recent = df[df["date"].dt.date >= date.today() - timedelta(days=7)]
        if not recent.empty:
            stats_cols = st.columns(4)
            with stats_cols[0]:
                st.metric("Sessions", len(recent), border=True)
            with stats_cols[1]:
                st.metric("Avg duration", f"{recent['duration'].mean():.0f} min", border=True)
            with stats_cols[2]:
                st.metric("Avg intensity", f"{recent['intensity'].mean():.1f}/5", border=True)
            with stats_cols[3]:
                st.metric("Types tried", f"{recent['exercise'].nunique()}", border=True)


# =============================================================================
# Navigation & sidebar
# =============================================================================


# Sidebar
with st.sidebar:
    st.markdown("## :material/fitness_center: Fitness tracker")

    # Streak badge
    df_sidebar = get_workouts_df()
    streak = calculate_streak(df_sidebar)
    if streak >= 1:
        st.badge(f"{streak}-day streak", icon=":material/local_fire_department:", color="green")

    # Achievement count
    total_ach = len(st.session_state.unlocked_achievements)
    total_possible = len(ACHIEVEMENTS)
    st.caption(f"{total_ach}/{total_possible} achievements unlocked")

    st.space("medium")

    if st.button(":material/restart_alt: Reset all data", type="tertiary", use_container_width=True):
        st.session_state.clear()
        st.rerun()


# Page navigation
pages = {
    "Dashboard": page_dashboard,
    "Log workout": page_log_workout,
    "Goals": page_goals,
    "Progress": page_progress,
    "Suggestions": page_suggestions,
}

page_icons = {
    "Dashboard": ":material/dashboard:",
    "Log workout": ":material/edit_note:",
    "Goals": ":material/flag:",
    "Progress": ":material/analytics:",
    "Suggestions": ":material/lightbulb:",
}

page = st.navigation([
    st.Page(pages[name], title=name, icon=page_icons[name])
    for name in pages
])

page.run()
