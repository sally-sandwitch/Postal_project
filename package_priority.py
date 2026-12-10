# Package Priority and Delivery Time Constraints
# Alex Woods

import heapq

def window_is_open(package, current_time_s):
# Determines whether a package is currently within its time window
    start = package["window_start_min"]
    end = package["window_end_min"]

    return start == "" or (
        float(start) * 60 <= current_time_s <= float(end) * 60
    )

def get_priority_rank(package):
#assigns the package's priority rank
    priority_ranks = {
        "HIGH": 1,
        "NORMAL": 2,
        "LOW": 3
    }

    rank = priority_ranks[package["priority"]]

    if package["window_start_min"] == "":
        rank += 3

    return rank

def calculate_slack(package, current_time_s, travel_time_s):
# calculates how much spare time remains before a package would miss its deadline
    end = package["window_end_min"]

    if end == "":
        return float("inf")

    return float(end) * 60 - current_time_s - travel_time_s

def select_carried_package(backpack, current_building,
                           current_time_s, travel_cost):

    if not backpack:
        return None

    candidates = []

    for request_id, package in backpack.items():

        distance, seconds = travel_cost(
            current_building, package["dropoff"]
        )

        slack = calculate_slack(
            package, current_time_s, seconds
        )

        candidates.append((
            get_priority_rank(package),
            slack, distance, request_id, seconds
        ))

    feasible = [c for c in candidates if c[1] >= 0]

    # If every package is already infeasible, still deliver one.
    if not feasible:
        return backpack[min(
            candidates, key=lambda c: (c[1], c[0], c[2], c[3])
        )[3]]

    queue = feasible.copy()
    heapq.heapify(queue)

    while queue:

        _, _, _, request_id, seconds = heapq.heappop(queue)

        destination = backpack[request_id]["dropoff"]
        safe = True

        # Check whether this choice would make another package late.
        for _, _, _, other_id, _ in feasible:

            if other_id == request_id:
                continue

            other = backpack[other_id]

            if other["window_end_min"] == "":
                continue

            _, next_seconds = travel_cost(
                destination, other["dropoff"]
            )

            if calculate_slack(
                other, current_time_s + seconds, next_seconds
            ) < 0:
                safe = False
                break

        if safe:
            return backpack[request_id]

    # If no choice protects every deadline, choose the most urgent.
    return backpack[min(
        feasible, key=lambda c: (c[1], c[0], c[2], c[3])
    )[3]]

def select_pickup(organized_deliveries, current_building,
                  current_time_s, travel_cost):

    available = []
    future = []
    overdue = []

    for packages in organized_deliveries.values():
        for package in packages.values():

            pickup = package["pickup"]
            dropoff = package["dropoff"]

            d1, t1 = travel_cost(current_building, pickup)
            d2, t2 = travel_cost(pickup, dropoff)

            start = package["window_start_min"]

            opens = float(start) * 60 if start != "" else current_time_s

            wait = max(0, opens - current_time_s - t1)

            slack = calculate_slack(
                package, current_time_s, t1 + wait + t2
            )

            key = (
                get_priority_rank(package),
                slack, d1 + d2, package["request_id"]
            )

            candidate = (key, package, wait, t1 + wait + t2)

            if slack < 0:
                overdue.append(candidate)
            elif opens > current_time_s:
                future.append(candidate)
            else:
                available.append(candidate)

    # Protect other currently available deadlines.
    for _, package, wait, duration in sorted(
        available, key=lambda c: c[0]
    ):

        finish = current_time_s + duration
        safe = True

        for _, other, _, _ in available:

            if other["request_id"] == package["request_id"]:
                continue

            if other["window_end_min"] == "":
                continue

            _, t1 = travel_cost(package["dropoff"], other["pickup"])
            _, t2 = travel_cost(other["pickup"], other["dropoff"])

            if calculate_slack(other, finish, t1 + t2) < 0:
                safe = False
                break

        if safe:
            return package, wait

    if available:
        _, package, wait, _ = min(
            available, key=lambda c: (c[0][1], c[0])
        )

    elif future:
        _, package, wait, _ = min(
            future,
            key=lambda c: (float(c[1]["window_start_min"]), c[0])
        )

    elif overdue:
        _, package, wait, _ = min(
            overdue, key=lambda c: (c[0][1], c[0])
        )

    else:
        return None, 0

    return package, wait

def check_time_windows(deliveries, plan, stop_times_s):
#goes through the complete delivery plan and checks whether every package was delivered on time
    if len(plan) != len(stop_times_s):
        raise ValueError("Each stop must have a timestamp.")

    timed = {
        p["request_id"]: p for p in deliveries
        if p["window_start_min"] != ""
    }

    delivered = set()
    failed = set()
    errors = []

    for stop, time_s in zip(plan, stop_times_s):

        request_id = stop.get("request_id")
        action = stop["action"]

        if request_id not in timed or action not in ("pickup", "dropoff"):
            continue

        if not window_is_open(timed[request_id], time_s):
            failed.add(request_id)
            errors.append(
                f"{request_id}: {action} outside delivery window"
            )

        if action == "dropoff":
            delivered.add(request_id)

    for request_id in sorted(timed.keys() - delivered):
        failed.add(request_id)
        errors.append(f"{request_id}: not delivered")

    return {
        "valid": not failed,
        "errors": errors,
        "windows_met": len(timed) - len(failed),
        "windows_total": len(timed),
        "windows_failed": len(failed)
    }
