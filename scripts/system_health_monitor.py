#!/usr/bin/env python3
"""Report Linux CPU, memory, disk, and process-count health."""

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Optional

import shutil


def bounded_percent(value: str) -> float:
    number = float(value)
    if not 0 <= number <= 100:
        raise argparse.ArgumentTypeError("must be between 0 and 100")
    return number


def non_negative_int(value: str) -> int:
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must be zero or greater")
    return number


def positive_float(value: str) -> float:
    number = float(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def read_cpu_counters() -> tuple[int, int]:
    with open("/proc/stat", encoding="ascii") as stat_file:
        fields = stat_file.readline().split()
    if not fields or fields[0] != "cpu" or len(fields) < 5:
        raise RuntimeError("Could not read aggregate CPU counters from /proc/stat")

    counters = [int(value) for value in fields[1:]]
    idle = counters[3] + (counters[4] if len(counters) > 4 else 0)
    return sum(counters[:8]), idle


def cpu_usage(interval: float) -> float:
    total_before, idle_before = read_cpu_counters()
    time.sleep(interval)
    total_after, idle_after = read_cpu_counters()
    total_delta = total_after - total_before
    if total_delta <= 0:
        raise RuntimeError("CPU counters did not advance during the sample interval")
    idle_delta = idle_after - idle_before
    return max(0.0, min(100.0, (total_delta - idle_delta) * 100.0 / total_delta))


def memory_usage() -> float:
    values: dict[str, int] = {}
    with open("/proc/meminfo", encoding="ascii") as meminfo:
        for line in meminfo:
            key, _, remainder = line.partition(":")
            if key in {"MemTotal", "MemAvailable"}:
                values[key] = int(remainder.split()[0])

    if "MemTotal" not in values or "MemAvailable" not in values:
        raise RuntimeError("MemTotal or MemAvailable is missing from /proc/meminfo")
    if values["MemTotal"] <= 0:
        raise RuntimeError("Invalid total memory reported by /proc/meminfo")
    return (values["MemTotal"] - values["MemAvailable"]) * 100.0 / values["MemTotal"]


def process_count() -> int:
    return sum(entry.name.isdigit() for entry in Path("/proc").iterdir())


def configure_logging(log_file: Optional[str]) -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=handlers,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu-threshold", type=bounded_percent, default=80.0)
    parser.add_argument("--memory-threshold", type=bounded_percent, default=80.0)
    parser.add_argument("--disk-threshold", type=bounded_percent, default=80.0)
    parser.add_argument("--max-processes", type=non_negative_int, default=500)
    parser.add_argument("--interval", type=positive_float, default=1.0)
    parser.add_argument("--path", default="/", help="filesystem path to check (default: /)")
    parser.add_argument("--log-file", help="also append output to this log file")
    args = parser.parse_args()
    configure_logging(args.log_file)

    try:
        cpu = cpu_usage(args.interval)
        memory = memory_usage()
        disk = shutil.disk_usage(args.path)
        if disk.total <= 0:
            raise RuntimeError(f"Filesystem at {args.path} has no available capacity")
        disk_percent = disk.used * 100.0 / disk.total
        processes = process_count()
    except (OSError, RuntimeError, ValueError) as error:
        logging.error("Unable to collect system metrics: %s", error)
        return 2

    logging.info("CPU usage: %.1f%% (threshold: %.1f%%)", cpu, args.cpu_threshold)
    logging.info("Memory usage: %.1f%% (threshold: %.1f%%)", memory, args.memory_threshold)
    logging.info("Disk usage on %s: %.1f%% (threshold: %.1f%%)", args.path, disk_percent, args.disk_threshold)
    logging.info("Process count: %d (maximum: %d)", processes, args.max_processes)

    alerts = []
    if cpu > args.cpu_threshold:
        alerts.append(f"CPU usage {cpu:.1f}% exceeds {args.cpu_threshold:.1f}%")
    if memory > args.memory_threshold:
        alerts.append(f"Memory usage {memory:.1f}% exceeds {args.memory_threshold:.1f}%")
    if disk_percent > args.disk_threshold:
        alerts.append(f"Disk usage {disk_percent:.1f}% exceeds {args.disk_threshold:.1f}%")
    if processes > args.max_processes:
        alerts.append(f"Process count {processes} exceeds {args.max_processes}")

    if alerts:
        for alert in alerts:
            logging.warning("ALERT: %s", alert)
        return 1

    logging.info("System health: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
