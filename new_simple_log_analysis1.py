#!/usr/bin/env python3

import os
import re
import sys
import pandas as pd
from datetime import datetime
from tabulate import tabulate

# ==========================================
# AIOPS CONFIGURATION
# ==========================================

LOG_FILE = "system_logs.txt"
THRESHOLD = 3
TIME_WINDOW = "30s"

REPORT_DIR = "reports"

# Terminal Colors
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def banner():
    print(f"""
{CYAN}========================================================
             AIOPS LOG MONITORING SYSTEM
            Intelligent Anomaly Detection
========================================================{RESET}
""")


def load_logs():

    if not os.path.isfile(LOG_FILE):
        print(f"{RED}ERROR: {LOG_FILE} not found!{RESET}")
        sys.exit(1)

    entries = []

    pattern = (
        r"(\d{4}-\d{2}-\d{2} "
        r"\d{2}:\d{2}:\d{2}) "
        r"(\w+) (.+)"
    )

    with open(LOG_FILE, "r", encoding="utf-8") as file:

        for line in file:

            match = re.match(pattern, line.strip())

            if match:
                timestamp, level, message = match.groups()

                entries.append([
                    timestamp,
                    level.upper(),
                    message
                ])

    df = pd.DataFrame(
        entries,
        columns=["timestamp", "level", "message"]
    )

    if df.empty:
        print(f"{YELLOW}No valid logs found.{RESET}")
        sys.exit(0)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    df.dropna(subset=["timestamp"], inplace=True)

    if df.empty:
        print(f"{YELLOW}No valid timestamps found.{RESET}")
        sys.exit(0)

    df.sort_values("timestamp", inplace=True)

    df.set_index("timestamp", inplace=True)

    return df


def display_statistics(df):

    total = len(df)

    info = (df["level"] == "INFO").sum()
    warning = (df["level"] == "WARNING").sum()
    error = (df["level"] == "ERROR").sum()
    critical = (df["level"] == "CRITICAL").sum()

    print(f"\n{BLUE}{BOLD}SYSTEM LOG STATISTICS{RESET}")

    statistics = [
        ["Total Logs", total],
        ["INFO", info],
        ["WARNING", warning],
        ["ERROR", error],
        ["CRITICAL", critical]
    ]

    print(tabulate(
        statistics,
        headers=["Log Type", "Count"],
        tablefmt="fancy_grid"
    ))

    return error, critical


def detect_anomalies(df):

    print(
        f"\n{CYAN}Running anomaly detection..."
        f"{RESET}"
    )

    error_df = df[
        df["level"].isin(["ERROR", "CRITICAL"])
    ]

    if error_df.empty:
        return error_df

    error_counts = error_df.resample(
        TIME_WINDOW
    ).size()

    anomaly_windows = error_counts[
        error_counts > THRESHOLD
    ].index

    anomalies = error_df[
        error_df.index.floor(
            TIME_WINDOW
        ).isin(anomaly_windows)
    ]

    return anomalies


def display_anomalies(anomalies):

    if anomalies.empty:

        print(
            f"\n{GREEN}"
            "No error spikes detected."
            f"{RESET}"
        )

    else:

        print(
            f"\n{RED}{BOLD}"
            "ANOMALIES DETECTED!"
            f"{RESET}"
        )

        print(tabulate(
            anomalies.reset_index(),
            headers="keys",
            tablefmt="fancy_grid",
            showindex=False
        ))

        print(
            f"{RED}Total anomalous log entries: "
            f"{len(anomalies)}{RESET}"
        )


def system_health(error, critical, anomalies):

    print(f"\n{BOLD}SYSTEM HEALTH STATUS{RESET}")

    if critical > 0 or not anomalies.empty:
        print(f"{RED}STATUS: CRITICAL{RESET}")

    elif error > 0:
        print(f"{YELLOW}STATUS: WARNING{RESET}")

    else:
        print(f"{GREEN}STATUS: HEALTHY{RESET}")


def generate_reports(df, anomalies):

    os.makedirs(REPORT_DIR, exist_ok=True)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    full_report = (
        f"{REPORT_DIR}/full_logs_{timestamp}.csv"
    )

    anomaly_report = (
        f"{REPORT_DIR}/anomalies_{timestamp}.csv"
    )

    df.to_csv(full_report)
    anomalies.to_csv(anomaly_report)

    print(f"\n{BLUE}REPORTS GENERATED{RESET}")

    print(f"Full Logs: {full_report}")
    print(f"Anomalies: {anomaly_report}")


def main():

    banner()

    print(f"{CYAN}Loading system logs...{RESET}")

    df = load_logs()

    print(
        f"{GREEN}Successfully loaded "
        f"{len(df)} log entries.{RESET}"
    )

    error, critical = display_statistics(df)

    anomalies = detect_anomalies(df)

    display_anomalies(anomalies)

    system_health(error, critical, anomalies)

    generate_reports(df, anomalies)

    print(f"""
{CYAN}========================================================
           AIOPS ANALYSIS COMPLETED
========================================================{RESET}
""")


if __name__ == "__main__":
    main()
