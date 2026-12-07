# Package Priority and Selection
# Alex Woods


def get_available_packages(deliveries, current_time_s,
                           carried_packages, completed_packages):

    available_packages = []

    for package in deliveries:

        request_id = package["request_id"]

        # Ignore packages already picked up or delivered.
        if request_id in carried_packages or request_id in completed_packages:
            continue

        start = package["window_start_min"]
        end = package["window_end_min"]

        # Packages without time windows are always available.
        if start == "" and end == "":
            available_packages.append(package)

        # Check whether the delivery window is currently open.
        elif float(start) * 60 <= current_time_s <= float(end) * 60:
            available_packages.append(package)

    return available_packages

def get_priority_rank(package):

    priority_ranks = {
        "HIGH": 1,
        "NORMAL": 2,
        "LOW": 3
    }

    rank = priority_ranks[package["priority"]]

    # Packages without time windows rank below timed packages.
    if package["window_start_min"] == "":
        rank += 3

    return rank

def calculate_slack(package, current_time_s, estimated_travel_time_s):

    # Packages without deadlines have unlimited slack.
    if package["window_end_min"] == "":
        return float("inf")

    deadline_s = float(package["window_end_min"]) * 60

    slack = deadline_s - current_time_s - estimated_travel_time_s

    return slack

def calculate_delivery_cost(package, current_building,
                            distances, travel_times,
                            already_carried=False):

    pickup = package["pickup"]
    dropoff = package["dropoff"]

    if already_carried:
        return (
            distances[current_building][dropoff],
            travel_times[current_building][dropoff]
        )

    distance = (
        distances[current_building][pickup]
        + distances[pickup][dropoff]
    )

    travel_time = (
        travel_times[current_building][pickup]
        + travel_times[pickup][dropoff]
    )

    return distance, travel_time

def select_primary_package(available_packages, current_building,
                           current_time_s, distances, travel_times,
                           capacity=15.0, already_carried=False):

    candidates = []

    for package in available_packages:

        distance, travel_time = calculate_delivery_cost(
            package, current_building, distances, travel_times, already_carried=already_carried
        )

        slack = calculate_slack(
            package, current_time_s, travel_time
        )

        if package["size_kg"] <= capacity + 1e-9 and slack >= 0:
            candidates.append((package, distance, travel_time, slack))

    # Sort by priority, remaining slack, and distance.
    candidates.sort(
        key=lambda c: (get_priority_rank(c[0]), c[3], c[1])
    )

    # Check whether completing a package would make another late.
    for package, distance, travel_time, slack in candidates:

        safe = True

        for other, _, _, _ in candidates:

            if other["request_id"] == package["request_id"]:
                continue

            _, next_time = calculate_delivery_cost(
                other, package["dropoff"], distances, travel_times, already_carried=already_carried
            )

            next_slack = calculate_slack(
                other, current_time_s + travel_time, next_time
            )

            if next_slack < 0:
                safe = False
                break

        if safe:
            return package

    # If no choice protects every deadline, select the most urgent.
    if candidates:
        return min(
            candidates,
            key=lambda c: (c[3], get_priority_rank(c[0]), c[1])
        )[0]

    return None

def select_carried_package(package_log, current_building,
                           current_time_s, distances, travel_times,
                           capacity=15.0):

    return select_primary_package(
        list(package_log.values()),
        current_building,
        current_time_s,
        distances,
        travel_times,
        capacity,
        already_carried=True
    )

def evaluate_trip(stops, current_building, current_time_s,
                  distances, travel_times, capacity=15.0):

    from weight_management import process_package

    weight = 0.0
    carried = set()
    completed = set()

    total_distance = 0.0
    elapsed_time = 0.0

    for action, package in stops:

        if action not in ("pickup", "dropoff"):
            return None

        building = package[action]

        # Calculate distance and travel time.
        total_distance += distances[current_building][building]
        elapsed_time += travel_times[current_building][building]

        arrival_time = current_time_s + elapsed_time

        # Prevent pickups before the delivery window opens.
        start = package["window_start_min"]

        if action == "pickup" and start != "":
            if arrival_time < float(start) * 60:
                return None

        # Prevent late pickups and deliveries.
        end = package["window_end_min"]

        if end != "":
            if arrival_time > float(end) * 60:
                return None

        # Check weight and package status.
        weight, success = process_package(
            package, action, weight,
            carried, completed, capacity
        )

        if not success:
            return None

        current_building = building

    # Every collected package must be delivered.
    if carried:
        return None

    return total_distance, elapsed_time

def protects_deadlines(trip, available_packages,
                       current_building, current_time_s,
                       travel_time, distances, travel_times):

    included = {p["request_id"] for _, p in trip}
    final_building = trip[-1][1]["dropoff"]

    for other in available_packages:

        if other["request_id"] in included:
            continue

        if other["window_end_min"] == "":
            continue

        _, before_time = calculate_delivery_cost(
            other, current_building, distances, travel_times
        )

        _, after_time = calculate_delivery_cost(
            other, final_building, distances, travel_times
        )

        before_slack = calculate_slack(
            other, current_time_s, before_time
        )

        after_slack = calculate_slack(
            other, current_time_s + travel_time, after_time
        )

        if before_slack >= 0 and after_slack < 0:
            return False

    return True

def select_additional_package(primary, available_packages,
                              current_building, current_time_s,
                              distances, travel_times,
                              capacity=15.0):

    pa = ("pickup", primary)
    da = ("dropoff", primary)

    best_trip = [pa, da]

    if evaluate_trip(best_trip, current_building, current_time_s,
                     distances, travel_times, capacity) is None:
        return None

    best_key = (float("inf"), 0, 0)

    for extra in available_packages:

        if extra["request_id"] == primary["request_id"]:
            continue

        pb = ("pickup", extra)
        db = ("dropoff", extra)

        options = [
            [pa, pb, da, db],
            [pa, pb, db, da],
            [pb, pa, da, db],
            [pb, pa, db, da]
        ]

        best_extra = None

        for trip in options:

            result = evaluate_trip(
                trip, current_building, current_time_s,
                distances, travel_times, capacity
            )

            if result is None:
                continue

            combined_distance, travel_time = result

            # Compare separate deliveries ending at the same building.
            if trip[-1] == db:
                first, second = primary, extra
            else:
                first, second = extra, primary

            first_distance, _ = calculate_delivery_cost(
                first, current_building, distances, travel_times
            )

            second_distance, _ = calculate_delivery_cost(
                second, first["dropoff"], distances, travel_times
            )

            savings = first_distance + second_distance - combined_distance

            if savings <= 0:
                continue

            if not protects_deadlines(
                trip, available_packages, current_building,
                current_time_s, travel_time, distances, travel_times
            ):
                continue

            # Find the shortest feasible route for this package.
            option_key = (combined_distance, -savings)

            if best_extra is None or option_key < best_extra[0]:
                best_extra = (
                    option_key, trip, savings, combined_distance
                )

        # Compare against other additional packages.
        if best_extra is not None:

            _, trip, savings, combined_distance = best_extra

            key = (
                get_priority_rank(extra),
                -savings,
                combined_distance
            )

            if key < best_key:
                best_key = key
                best_trip = trip

    return best_trip
