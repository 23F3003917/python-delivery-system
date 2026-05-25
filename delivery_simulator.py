"""Delivery system simulator for the Python assignment.

The simulator reads delivery data, assigns packages to the nearest available
agent, simulates pickup and drop-off routes, and writes a JSON report. Bonus
features include random delivery delays, ASCII route visualization, dynamic
agent joining, and CSV export for the top performer.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


Point = tuple[float, float]


@dataclass
class Agent:
    id: str
    start_location: Point
    location: Point
    packages_delivered: list[str] = field(default_factory=list)
    total_distance: float = 0.0
    total_delay: int = 0
    route: list[Point] = field(default_factory=list)
    joined_after_packages: int = 0


@dataclass(frozen=True)
class Package:
    id: str
    warehouse_id: str
    destination: Point


def read_json_file(path: str | Path) -> dict[str, Any]:
    """Read and parse a JSON file."""
    with Path(path).open("r", encoding="utf-8") as file:
        return json.load(file)


def normalize_point(value: Any) -> Point:
    if not isinstance(value, list | tuple) or len(value) != 2:
        raise ValueError(f"Invalid coordinate: {value!r}")
    return (float(value[0]), float(value[1]))


def normalize_input(data: dict[str, Any]) -> tuple[dict[str, Point], dict[str, Agent], list[Package]]:
    """Support both the PDF/base_case format and the provided test-case format."""
    warehouses_raw = data.get("warehouses", {})
    agents_raw = data.get("agents", {})
    packages_raw = data.get("packages", [])

    warehouses: dict[str, Point] = {}
    if isinstance(warehouses_raw, dict):
        warehouses = {
            str(warehouse_id): normalize_point(location)
            for warehouse_id, location in warehouses_raw.items()
        }
    else:
        for warehouse in warehouses_raw:
            warehouses[str(warehouse["id"])] = normalize_point(warehouse["location"])

    agents: dict[str, Agent] = {}
    if isinstance(agents_raw, dict):
        for agent_id, location in agents_raw.items():
            point = normalize_point(location)
            agents[str(agent_id)] = Agent(str(agent_id), point, point, route=[point])
    else:
        for agent in agents_raw:
            point = normalize_point(agent["location"])
            agent_id = str(agent["id"])
            agents[agent_id] = Agent(agent_id, point, point, route=[point])

    packages = [
        Package(
            id=str(package["id"]),
            warehouse_id=str(package.get("warehouse") or package.get("warehouse_id")),
            destination=normalize_point(package["destination"]),
        )
        for package in packages_raw
    ]

    missing = sorted({package.warehouse_id for package in packages} - set(warehouses))
    if missing:
        raise ValueError(f"Packages reference unknown warehouses: {', '.join(missing)}")

    return warehouses, agents, packages


def euclidean_distance(first: Point, second: Point) -> float:
    return math.hypot(first[0] - second[0], first[1] - second[1])


def format_distance(distance: float) -> float:
    return round(distance, 2)


def choose_nearest_agent(agents: dict[str, Agent], warehouse_location: Point) -> Agent:
    return min(
        agents.values(),
        key=lambda agent: (
            euclidean_distance(agent.location, warehouse_location),
            agent.total_distance,
            agent.id,
        ),
    )


def add_dynamic_agent(
    agents: dict[str, Agent],
    warehouses: dict[str, Point],
    after_packages: int,
) -> None:
    """Add a new mid-day agent near the average warehouse location."""
    if not warehouses:
        return

    x_total = sum(point[0] for point in warehouses.values())
    y_total = sum(point[1] for point in warehouses.values())
    location = (x_total / len(warehouses), y_total / len(warehouses))
    base_id = "A_NEW"
    agent_id = base_id
    suffix = 1
    while agent_id in agents:
        suffix += 1
        agent_id = f"{base_id}_{suffix}"

    agents[agent_id] = Agent(
        id=agent_id,
        start_location=location,
        location=location,
        route=[location],
        joined_after_packages=after_packages,
    )


def simulate_deliveries(
    data: dict[str, Any],
    *,
    random_delays: bool = False,
    seed: int | None = 42,
    max_delay_minutes: int = 15,
    dynamic_agent_after: int | None = None,
) -> dict[str, Any]:
    warehouses, agents, packages = normalize_input(data)
    rng = random.Random(seed)
    dynamic_agent_added = False

    for index, package in enumerate(packages):
        if (
            dynamic_agent_after is not None
            and not dynamic_agent_added
            and index == dynamic_agent_after
        ):
            add_dynamic_agent(agents, warehouses, dynamic_agent_after)
            dynamic_agent_added = True

        warehouse_location = warehouses[package.warehouse_id]
        agent = choose_nearest_agent(agents, warehouse_location)

        pickup_distance = euclidean_distance(agent.location, warehouse_location)
        delivery_distance = euclidean_distance(warehouse_location, package.destination)
        agent.total_distance += pickup_distance + delivery_distance
        agent.location = package.destination
        agent.packages_delivered.append(package.id)
        agent.route.extend([warehouse_location, package.destination])

        if random_delays:
            agent.total_delay += rng.randint(0, max_delay_minutes)

    report = build_report(agents, random_delays=random_delays)
    report["summary"] = {
        "total_packages": len(packages),
        "total_delivered": sum(len(agent.packages_delivered) for agent in agents.values()),
        "random_delays_enabled": random_delays,
        "dynamic_agent_joining_enabled": dynamic_agent_after is not None,
    }
    return report


def build_report(agents: dict[str, Agent], *, random_delays: bool) -> dict[str, Any]:
    report: dict[str, Any] = {}

    for agent_id in sorted(agents):
        agent = agents[agent_id]
        delivered_count = len(agent.packages_delivered)
        efficiency = agent.total_distance / delivered_count if delivered_count else float("inf")
        agent_report: dict[str, Any] = {
            "packages_delivered": delivered_count,
            "package_ids": agent.packages_delivered,
            "total_distance": format_distance(agent.total_distance),
            "efficiency": None if delivered_count == 0 else format_distance(efficiency),
            "route": [[format_distance(point[0]), format_distance(point[1])] for point in agent.route],
        }
        if random_delays:
            agent_report["total_delay_minutes"] = agent.total_delay
        if agent.joined_after_packages:
            agent_report["joined_after_packages"] = agent.joined_after_packages
        report[agent_id] = agent_report

    eligible = [
        (agent_id, details["efficiency"])
        for agent_id, details in report.items()
        if isinstance(details, dict) and details["efficiency"] is not None
    ]
    report["best_agent"] = min(eligible, key=lambda item: (item[1], item[0]))[0] if eligible else None
    return report


def build_ascii_route_map(data: dict[str, Any], report: dict[str, Any]) -> str:
    """Create a compact ASCII visualization of warehouses, destinations, and routes."""
    warehouses, agents, packages = normalize_input(data)
    route_points: list[tuple[str, Point]] = []

    for warehouse_id, point in warehouses.items():
        route_points.append((warehouse_id, point))
    for package in packages:
        route_points.append((package.id, package.destination))
    for agent in agents.values():
        route_points.append((agent.id, agent.start_location))

    if not route_points:
        return "No route data available.\n"

    min_x = min(point[0] for _, point in route_points)
    max_x = max(point[0] for _, point in route_points)
    min_y = min(point[1] for _, point in route_points)
    max_y = max(point[1] for _, point in route_points)
    width, height = 60, 20

    def scale(point: Point) -> tuple[int, int]:
        x_range = max(max_x - min_x, 1)
        y_range = max(max_y - min_y, 1)
        x = round((point[0] - min_x) / x_range * (width - 1))
        y = round((point[1] - min_y) / y_range * (height - 1))
        return x, height - 1 - y

    grid = [["." for _ in range(width)] for _ in range(height)]
    legend: list[str] = []

    def draw_line(start: Point, end: Point) -> None:
        start_x, start_y = scale(start)
        end_x, end_y = scale(end)
        steps = max(abs(end_x - start_x), abs(end_y - start_y), 1)
        for step in range(steps + 1):
            x = round(start_x + (end_x - start_x) * step / steps)
            y = round(start_y + (end_y - start_y) * step / steps)
            if grid[y][x] == ".":
                grid[y][x] = "*"

    for package in packages:
        x, y = scale(package.destination)
        grid[y][x] = "P"

    for agent_id, details in sorted(report.items()):
        if not isinstance(details, dict) or not agent_id.startswith("A"):
            continue
        route = [normalize_point(point) for point in details.get("route", [])]
        for start, end in zip(route, route[1:]):
            draw_line(start, end)
        packages_text = ",".join(details.get("package_ids", [])) or "none"
        legend.append(f"{agent_id}: delivered {packages_text}")

    for warehouse_id, point in warehouses.items():
        x, y = scale(point)
        grid[y][x] = "W"
        legend.append(f"W = warehouse {warehouse_id} at {format_distance(point[0])},{format_distance(point[1])}")

    for package in packages:
        x, y = scale(package.destination)
        grid[y][x] = "P"

    return "\n".join("".join(row) for row in grid) + "\n\n" + "\n".join(legend) + "\n"


def write_json_report(report: dict[str, Any], path: str | Path) -> None:
    with Path(path).open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
        file.write("\n")


def write_csv_top_performer(report: dict[str, Any], path: str | Path) -> None:
    best_agent = report.get("best_agent")
    if not best_agent or best_agent not in report:
        return

    details = report[best_agent]
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "agent_id",
                "packages_delivered",
                "package_ids",
                "total_distance",
                "efficiency",
                "total_delay_minutes",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "agent_id": best_agent,
                "packages_delivered": details["packages_delivered"],
                "package_ids": ",".join(details["package_ids"]),
                "total_distance": details["total_distance"],
                "efficiency": details["efficiency"],
                "total_delay_minutes": details.get("total_delay_minutes", 0),
            }
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulate FastBox delivery operations.")
    parser.add_argument("input", nargs="?", default="base_case.json", help="Path to the input JSON file.")
    parser.add_argument("--report", default="report.json", help="Where to write the JSON report.")
    parser.add_argument("--random-delays", action="store_true", help="Enable random delivery delays.")
    parser.add_argument("--seed", type=int, default=42, help="Seed for repeatable random delays.")
    parser.add_argument(
        "--dynamic-agent-after",
        type=int,
        default=None,
        help="Add a new agent after this many packages have been processed.",
    )
    parser.add_argument("--ascii-map", default=None, help="Optional path for ASCII route visualization.")
    parser.add_argument("--csv", default=None, help="Optional path for top performer CSV export.")
    parser.add_argument("--all-bonus", action="store_true", help="Enable every bonus task.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    data = read_json_file(input_path)

    use_all_bonus = args.all_bonus
    random_delays = args.random_delays or use_all_bonus
    dynamic_agent_after = args.dynamic_agent_after
    if use_all_bonus and dynamic_agent_after is None:
        dynamic_agent_after = 2

    report = simulate_deliveries(
        data,
        random_delays=random_delays,
        seed=args.seed,
        dynamic_agent_after=dynamic_agent_after,
    )
    write_json_report(report, args.report)

    if args.ascii_map or use_all_bonus:
        ascii_path = args.ascii_map or "routes.txt"
        Path(ascii_path).write_text(build_ascii_route_map(data, report), encoding="utf-8")

    if args.csv or use_all_bonus:
        csv_path = args.csv or "top_performer.csv"
        write_csv_top_performer(report, csv_path)

    print(f"Report saved to {args.report}")
    if args.ascii_map or use_all_bonus:
        print(f"ASCII route map saved to {args.ascii_map or 'routes.txt'}")
    if args.csv or use_all_bonus:
        print(f"Top performer CSV saved to {args.csv or 'top_performer.csv'}")


if __name__ == "__main__":
    main()
