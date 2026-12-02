import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from builders.calories_response import CaloriesResponseBuilder
from decorators.request_log import request_log
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_macros_query,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import ACTIVITY_FOR_API, CAL_PER_HOUR, LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period
from singleton.requests import Requests

app = Flask(__name__)


def _error(message, status=400):
    return jsonify(asdict(create_error(message))), status


def _read_json(path, default):
    try:
        with open(path, "r") as file:
            return json.load(file)
    except Exception as err:
        print("could not read", path, err)
        return default


def _write_json(path, value):
    with open(path, "w") as file:
        json.dump(value, file, indent=2)


def _activity_calories(activity, minutes):
    return burned_calories(activity.calories_per_60_min, minutes)


def _period_window(period):
    now = datetime.now()
    if period == Period.DAY:
        start = now - timedelta(days=1)
    elif period == Period.WEEK:
        start = now - timedelta(days=7)
    elif period == Period.MONTH:
        start = now - timedelta(days=30)
    else:
        raise ValueError
    return start, now


def _weekly_total(log_records, activity_records, start, now):
    total = 0
    for log in log_records:
        when = datetime.strptime(log.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue
        activity = next((row for row in activity_records if row.name == log.type), None)
        if activity is not None:
            total += _activity_calories(activity, float(log.minutes))
    return total


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object")
    activity_type = body.get("type")
    minutes = body.get("minutes")
    if activity_type is None or minutes is None:
        return _error("type and minutes are required")
    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return _error("minutes must be a number")
    if minutes <= 0:
        return _error("minutes must be greater than 0")
    if minutes == int(minutes):
        minutes = int(minutes)
    incoming = create_log_request(activity_type, minutes)
    activities = create_activity_records(_read_json("data/activities.json", []))
    activity = next((row for row in activities if row.name == incoming.type), None)
    if activity is None:
        return _error("unknown activity")
    logged_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    entry = create_log_row(incoming.type, incoming.minutes, logged_at)
    logs = create_log_records(_read_json("data/logs.json", []))
    logs.append(entry)
    _write_json("data/logs.json", [asdict(row) for row in logs])
    calories = _activity_calories(activity, incoming.minutes)
    now = datetime.now()
    week_total = _weekly_total(logs, activities, now - timedelta(days=7), now)
    notices = create_notice_records(_read_json("data/notices.json", []))
    notices.append(create_activity_logged(entry.type, entry.minutes, calories, entry.logged_at))
    if week_total >= 500:
        notices.append(create_weekly_goal_reached(week_total, entry.logged_at))
        print("weekly goal reached", week_total)
    _write_json("data/notices.json", [asdict(row) for row in notices])
    response = create_log_response(entry, calories, week_total, week_total >= 500)
    return jsonify(asdict(response)), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    logs = create_log_records(_read_json("data/logs.json", []))
    if not logs:
        return _error("nothing to undo")
    removed = logs.pop()
    _write_json("data/logs.json", [asdict(row) for row in logs])
    print("undid", removed)
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    notices = create_notice_records(_read_json("data/notices.json", []))
    return jsonify([asdict(row) for row in notices])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    requests = Requests.get_instance()
    print("got a stats request")
    response = create_request_stats_response(
        requests.count, requests.last_path, requests.last_seconds
    )
    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities = create_activity_records(_read_json("data/activities.json", []))
    return jsonify([asdict(row) for row in activities])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object")
    name = body.get("name")
    calories_per_60_min = body.get(CAL_PER_HOUR)
    if name is None or calories_per_60_min is None:
        return _error("name and calories_per_60_min are required")
    if not isinstance(name, str) or name.strip() == "":
        return _error("name must be a non-empty string")
    name = name.strip()
    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return _error("calories_per_60_min must be a number")
    if calories_per_60_min <= 0:
        return _error("calories_per_60_min must be greater than 0")
    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)
    incoming = create_activity_request(name, calories_per_60_min)
    activities = create_activity_records(_read_json("data/activities.json", []))
    if any(row.name == incoming.name for row in activities):
        return _error("activity already exists")
    entry = create_activity_record(incoming.name, incoming.calories_per_60_min)
    activities.append(entry)
    _write_json("data/activities.json", [asdict(row) for row in activities])
    print("saved activity", entry)
    return jsonify(asdict(create_activity_response(entry))), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    print("got a calories request", request.args)
    raw_period = request.args.get("period")
    try:
        incoming = create_period_request(raw_period)
        start, now = _period_window(incoming.period)
    except (ValueError, TypeError):
        return _error("period must be day, week or month")
    logs = create_log_records(_read_json("data/logs.json", []))
    activities = create_activity_records(_read_json("data/activities.json", []))
    total = 0
    matched = []
    for item in logs:
        when = datetime.strptime(item.logged_at, "%Y-%m-%dT%H:%M:%S")
        if when < start or when > now:
            continue
        activity = next((row for row in activities if row.name == item.type), None)
        if activity is None:
            print("skipping unknown activity", item.type)
            continue
        burned = _activity_calories(activity, float(item.minutes))
        total += burned
        matched.append(create_calories_log(item, burned))
    builder = CaloriesResponseBuilder()
    builder.set_window(incoming.period, start, now)
    builder.add_totals(total, len(matched))
    builder.add_logs(matched)
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    print("got a save user request", request.args)
    raw = {key: request.args.get(key) for key in ("age", "gender", "weight_kg", "height_cm", "goal")}
    if any(value is None for value in raw.values()):
        return _error("age, gender, weight_kg, height_cm and goal are required")
    try:
        age = float(raw["age"])
        weight_kg = float(raw["weight_kg"])
        height_cm = float(raw["height_cm"])
    except (TypeError, ValueError):
        return _error("age, weight_kg and height_cm must be numbers")
    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return _error("age, weight_kg and height_cm must be greater than 0")
    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)
    gender = raw["gender"].strip().lower()
    if gender not in (Gender.MALE.value, Gender.FEMALE.value):
        return _error("gender must be male or female")
    goal = raw["goal"].strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return _error("goal must be lose, maintain or gain")
    saved = create_user_request(age, gender, weight_kg, height_cm, goal)
    _write_json("data/user.json", asdict(saved))
    print("saved user", saved)
    return jsonify(asdict(create_user_profile_response(saved))), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    print("got a targets request", request.args)
    try:
        incoming = create_period_request(request.args.get("period"))
        start, now = _period_window(incoming.period)
    except (ValueError, TypeError):
        return _error("period must be day, week or month")
    try:
        raw_user = _read_user_required()
    except (OSError, ValueError):
        return _error("user is not saved")
    if not isinstance(raw_user, dict) or any(
        key not in raw_user for key in ("age", "gender", "weight_kg", "height_cm", "goal")
    ):
        return _error("saved user is missing details")
    if raw_user["gender"] not in (Gender.MALE, Gender.FEMALE):
        return _error("saved user gender is not supported")
    user_records = create_user_records(raw_user)
    user = user_records[0]
    logs = create_log_records(_read_json("data/logs.json", []))
    activities = create_activity_records(_read_json("data/activities.json", []))
    total = _weekly_total(logs, activities, start, now)
    if incoming.period == Period.DAY:
        weekly_calories = total * 7
    elif incoming.period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))
    level = ActivityLevel.NOT_ACTIVE
    for candidate in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[candidate][user.gender]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            level = candidate
    api_activity = ACTIVITY_FOR_API[level]
    macros = create_macros_query(user, api_activity)
    query = urllib.parse.urlencode({
        "age": macros.age,
        "gender": macros.gender.value,
        "weight_kg": macros.weight_kg,
        "height_cm": macros.height_cm,
        "activity": macros.activity,
        "goal": macros.goal,
    })
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)
    try:
        outgoing = urllib.request.Request(url, headers={"User-Agent": "calorie-lab/1.0"})
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return _error("could not load daily targets", 502)
    response = create_targets_response(
        incoming.period, total, weekly_calories, level, api_activity, payload
    )
    return jsonify(asdict(response))


def _read_user_required():
    with open("data/user.json", "r") as file:
        return json.load(file)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
