# Weight Management Functions


# Check whether a package can be picked up without exceeding capacity.
def can_pickup(current_weight, package_weight, capacity=15.0):
    return current_weight + package_weight <= capacity + 1e-9


# Add package weight if capacity allows.
def pickup_package(current_weight, package_weight, capacity=15.0):
    if can_pickup(current_weight, package_weight, capacity):
        return current_weight + package_weight
    return current_weight


# Remove package weight after delivery.
def dropoff_package(current_weight, package_weight):
    return current_weight - package_weight


# Process a pickup or dropoff and update package tracking.
def process_package(request, action, current_weight,
                    carried_packages, completed_packages,
                    capacity=15.0):

    request_id = request["request_id"]
    package_weight = request["size_kg"]

    if action == "pickup":
        if request_id in carried_packages or request_id in completed_packages:
            return current_weight, False

        if not can_pickup(current_weight, package_weight, capacity):
            return current_weight, False

        carried_packages.add(request_id)

        current_weight = pickup_package(
            current_weight, package_weight, capacity
        )

    elif action == "dropoff":
        if request_id not in carried_packages:
            return current_weight, False

        carried_packages.remove(request_id)
        completed_packages.add(request_id)

        current_weight = dropoff_package(
            current_weight, package_weight
        )

    else:
        return current_weight, False

    return current_weight, True