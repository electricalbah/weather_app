#!/usr/bin/env python3
"""
Kawasaki Weather Tracker
Tracks cloud cover for Kawasaki, Japan between 9:00 and 17:00
using the JMA (Japan Meteorological Agency) API via Open-Meteo.

Alerts when cloud cover  exceeds a defined threshold (default 50%).
"""

import argparse
import sys
import requests
from datetime import datetime, date


# --- Configuration ---
LATITUDE = 35.6386078
LONGITUDE = 139.5290725
LOCATION_NAME = "Suge, Tama Ward, Kawasaki"
TIMEZONE = "Asia/Tokyo"

CLOUD_COVER_THRESHOLD = 70 #70   # percent

START_HOUR = 9   # 09:00
END_HOUR = 17    # 17:00 (inclusive)

API_URL = "https://api.open-meteo.com/v1/jma"


def parse_date(date_str: str) -> date:
    """Parse a date string in YYYY/M/D format."""
    try:
        return datetime.strptime(date_str, "%Y/%m/%d").date()
    except ValueError:
        # Also handle single-digit month/day without leading zero
        try:
            parts = date_str.split("/")
            if len(parts) != 3:
                raise ValueError
            return date(int(parts[0]), int(parts[1]), int(parts[2]))
        except (ValueError, TypeError):
            print(f"Error: Invalid date '{date_str}'. Expected format: YYYY/M/D (e.g. 2026/4/15)")
            sys.exit(1)


def fetch_weather(target_date: date) -> dict:
    """Fetch hourly weather data from the JMA Open-Meteo API for a specific date."""
    date_str = target_date.strftime("%Y-%m-%d")
    params = {
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "hourly": "cloud_cover", #,rain,precipitation",
        "timezone": TIMEZONE,
        "start_date": date_str,
        "end_date": date_str,
    }

    response = requests.get(API_URL, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def filter_daytime_hours(data: dict) -> list[dict]:
    """
    Filter hourly data to only include hours between START_HOUR and END_HOUR.
    Returns a list of dicts with time, cloud_cover.
    """
    hourly = data.get("hourly", {})
    times = hourly.get("time", [])
    cloud_covers = hourly.get("cloud_cover", [])

    daytime_records = []
    for i, time_str in enumerate(times):
        dt = datetime.fromisoformat(time_str)
        if START_HOUR <= dt.hour <= END_HOUR:
            daytime_records.append({
                "datetime": dt,
                "cloud_cover": cloud_covers[i] if i < len(cloud_covers) else None,
            })

    return daytime_records


def evaluate_thresholds(records: list[dict]) -> list[dict]:
    """Flag records that exceed the defined thresholds."""
    flagged = []
    for r in records:
        alerts = []
        cloud = r["cloud_cover"]

        if cloud is not None and cloud >= CLOUD_COVER_THRESHOLD:
            alerts.append(f"Cloud cover {cloud}% >= {CLOUD_COVER_THRESHOLD}%")

        if alerts:
            flagged.append({**r, "alerts": alerts})

    return flagged


def compute_averages(records: list[dict]) -> dict:
    """Compute average cloud cover for the period."""
    valid_cloud = [r["cloud_cover"] for r in records if r["cloud_cover"] is not None]

    return {
        "avg_cloud_cover": round(sum(valid_cloud) / len(valid_cloud), 1) if valid_cloud else None,
    }


def print_report(records: list[dict], flagged: list[dict], averages: dict, target_date: date):
    """Print a formatted report to the terminal."""
    print("=" * 60)
    print(f"  Weather Tracker: {LOCATION_NAME}")
    print(f"  Date       : {target_date.strftime('%Y-%m-%d (%A)')}")
    print(f"  Window     : {START_HOUR:02d}:00 - {END_HOUR:02d}:00 JST")
    print(f"  Thresholds : Cloud >= {CLOUD_COVER_THRESHOLD}% ")
    print("=" * 60)

    print(f"\n{'Time':<10} {'Cloud Cover':>12} Status")
    print("-" * 50)
    flagged_times = {r["datetime"] for r in flagged}
    for r in records:
        cloud_str = f"{r['cloud_cover']}%" if r["cloud_cover"] is not None else "N/A"
        status = "ALERT" if r["datetime"] in flagged_times else "OK"
        marker = " <--" if status == "ALERT" else ""
        print(f"{r['datetime'].strftime('%H:%M'):<10} {cloud_str:>12} {status}{marker}")

    print("-" * 50)
    print(f"\nSummary ({START_HOUR:02d}:00-{END_HOUR:02d}:00):")
    avg_cloud = averages["avg_cloud_cover"]

    print(f"  Avg Cloud Cover : {avg_cloud}%" if avg_cloud is not None else "  Avg Cloud Cover : N/A")

    if flagged:
        print(f"\n  {len(flagged)} hour(s) exceeded threshold:")
        for r in flagged:
            for alert in r["alerts"]:
                print(f"    {r['datetime'].strftime('%H:%M')} - {alert}")
    else:
        print("\n  No thresholds exceeded during this window.")

    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="Track cloud cover for Kawasaki between 09:00-17:00 JST.",
        epilog="Example: python3 kawasaki_weather_tracker.py 2026/4/15",
    )
    parser.add_argument(
        "date",
        nargs="?",
        default=date.today().strftime("%Y/%m/%d"),
        help="Date to check in YYYY/M/D format (default: today)",
    )
    args = parser.parse_args()

    target_date = parse_date(args.date)
    
    # CLI tool that allows you to pass a specific date to the script when you run it, or it defaults to the current day.
    # rgparse.ArgumentParser(...): Creates the tool's description. 
    # If you run the script with the --help flag, it will display that text explaining that the script tracks cloud cover in Kawasaki.
    # add_argument("date", ...): This defines a single input called date.
    # nargs="?": Makes the date optional. You can run the script with a date (e.g., python3 script.py 2026/04/16) or without one.
    # default=...: If you don't provide a date, it automatically uses today's date formatted as Year/Month/Day.
    
    
    

    print(f"\nFetching weather data for {LOCATION_NAME} on {target_date.strftime('%Y-%m-%d')}...")
    try:
        data = fetch_weather(target_date)
    except requests.RequestException as e:
        print(f"Error fetching data: {e}")
        return

    records = filter_daytime_hours(data)
    if not records:
        print("No data found for the specified time window.")
        return

    # Filter to the requested date only
    day_records = [r for r in records if r["datetime"].date() == target_date]
    if not day_records:
        print(f"No data returned for {target_date}. The date may be too far in the past or future.")
        return

    flagged = evaluate_thresholds(day_records)
    averages = compute_averages(day_records)
    
    # Basco ----------
    avg_cloud = averages["avg_cloud_cover"]
    if avg_cloud is not None and avg_cloud >= CLOUD_COVER_THRESHOLD:
        response = requests.post("http://192.168.0.185:8123/api/webhook/-SX7JmhD_zHmceSYlrvHR1GeG", json={})
        print(response.status_code)
    #-----------------
    
    print_report(day_records, flagged, averages, target_date)


if __name__ == "__main__":
    main()
