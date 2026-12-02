from typing import List

from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    CaloriesResponse,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    NoticeRecord,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)
from models.enums import ActivityLevel, Gender, Period


def burned_calories(calories_per_60_min, minutes):
    return int(round(calories_per_60_min * minutes / 60))


def create_log_request(activity_type, minutes):
    return LogRequest(type=activity_type, minutes=minutes)


def create_activity_request(name, calories_per_60_min):
    return ActivityRequest(name=name, calories_per_60_min=calories_per_60_min)


def create_period_request(period):
    return PeriodRequest(period=Period(period))


def create_user_request(age, gender, weight_kg, height_cm, goal):
    return UserRequest(
        age=age,
        gender=Gender(gender),
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_log_row(activity_type, minutes, logged_at):
    return LogRow(type=activity_type, minutes=minutes, logged_at=logged_at)


def create_log_records(rows):
    return [create_log_row(row["type"], row["minutes"], row["logged_at"]) for row in rows]


def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(rows):
    return [create_activity_record(row["name"], row["calories_per_60_min"]) for row in rows]


def create_notice_records(rows):
    records: List[NoticeRecord] = []
    for row in rows:
        if row.get("event") == "weekly_goal_reached":
            records.append(
                WeeklyGoalReached(
                    event=row["event"],
                    calories=row["calories"],
                    goal=row["goal"],
                    at=row["at"],
                )
            )
        else:
            records.append(
                ActivityLogged(
                    event=row["event"],
                    type=row["type"],
                    minutes=row["minutes"],
                    calories=row["calories"],
                    at=row["at"],
                )
            )
    return records


def create_user_records(row):
    return [
        UserRecord(
            age=row["age"],
            gender=Gender(row["gender"]),
            weight_kg=row["weight_kg"],
            height_cm=row["height_cm"],
            goal=row["goal"],
        )
    ]


def create_activity_logged(activity_type, minutes, calories, at):
    return ActivityLogged(
        event="activity_logged", type=activity_type, minutes=minutes, calories=calories, at=at
    )


def create_weekly_goal_reached(calories, at):
    return WeeklyGoalReached(
        event="weekly_goal_reached", calories=calories, goal=500, at=at
    )


def create_log_response(entry, calories, weekly_calories, goal_reached):
    return LogResponse(
        type=entry.type,
        minutes=entry.minutes,
        calories=calories,
        logged_at=entry.logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=500,
        goal_reached=goal_reached,
    )


def create_activity_response(activity):
    return ActivityResponse(
        name=activity.name, calories_per_60_min=activity.calories_per_60_min
    )


def create_calories_log(entry, calories):
    return CaloriesLog(
        type=entry.type, minutes=entry.minutes, logged_at=entry.logged_at, calories=calories
    )


def create_calories_response(period, window_from, to, total_calories, logs):
    return CaloriesResponse(
        period=period,
        window_from=window_from,
        to=to,
        total_calories=total_calories,
        count=len(logs),
        logs=logs,
    )


def create_user_profile_response(user):
    return UserProfileResponse(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        goal=user.goal,
    )


def create_targets_response(
    period, calories_burned, weekly_calories, activity_level, activity, payload
):
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level,
        activity=activity,
        daily_targets=payload.get("daily_targets"),
        bmr=payload.get("bmr"),
        tdee=payload.get("tdee"),
    )


def create_request_stats_response(count, last_path, last_seconds):
    return RequestStatsResponse(
        count=count, last_path=last_path, last_seconds=last_seconds
    )


def create_error(message):
    return ErrorResponse(error=message)


def create_macros_query(user, activity):
    return MacrosQuery(
        age=user.age,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=activity,
        goal=user.goal,
    )
