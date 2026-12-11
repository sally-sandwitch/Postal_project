"""
Campus Delivery Project -- Starter Scaffold
==============================================

This file gives you two things:

  1. load_data()          -- reads the three CSV files
  2. check_solution()     -- an INDEPENDENT checker: tells you whether
                              your delivery plan is legal, and what it
                              costs. Run this constantly while you work.

It does NOT tell you how to solve the problem. That's your team's job.
You've learned linear/binary search, sorting, heaps, BSTs, hash tables,
graph traversal, Dijkstra, MSTs, dynamic programming, and greedy
algorithms this semester -- which of those you use, and how you combine
them, is a design decision your team makes and defends in your report.

Some teams might reach for a hash table plus a priority queue plus
Dijkstra. Others might combine Dijkstra with dynamic programming on a
small subset. Others might do something we haven't listed. All of
these are legitimate starting points -- there is no single intended
answer.


THE PROBLEM
-------------
A delivery agent starts at the depot (see DATASET_GUIDE.txt), carries
out a list of delivery requests, and returns to the depot. Each
request means: go to its pickup building, then go to its dropoff
building. The agent can carry several items at once, up to the weight
limit. Your job is to decide the ORDER in which to do everything, to
keep total travel cost as low as possible.


YOUR SOLUTION FORMAT
-----------------------
Return a plan as a list of stops, like this:

    plan = [
        {"building": "B16", "action": "start"},
        {"building": "B04", "action": "pickup",  "request_id": "R01"},
        {"building": "B05", "action": "dropoff", "request_id": "R01"},
        {"building": "B16", "action": "end"},
    ]

Rules:
  - The plan must start and end at the depot.
  - Every request must be picked up once and dropped off once, dropoff
    after pickup.
  - Total weight carried at once must never exceed capacity.

You don't need to use directly-connected buildings for consecutive
stops -- check_solution() assumes you walk the shortest path between
whatever stops you choose, and computes that cost for you. You are
choosing the ORDER of stops, not the individual footpaths.
"""

import csv
import heapq


# ---------------------------------------------------------------------
# Loading the data
# ---------------------------------------------------------------------

def load_data(building_file="buildings.csv", pathway_file="pathways.csv",
              delivery_file="deliveries.csv"):
    """Read the three CSV files. Returns (buildings, pathways, deliveries),
    each a list of dicts."""
    with open(building_file, newline="") as f:
        buildings = list(csv.DictReader(f))
    with open(pathway_file, newline="") as f:
        pathways = list(csv.DictReader(f))
        for p in pathways:
            p["distance_m"] = float(p["distance_m"])
            p["time_s"] = float(p["time_s"])
    with open(delivery_file, newline="") as f:
        deliveries = list(csv.DictReader(f))
        for d in deliveries:
            d["size_kg"] = float(d["size_kg"])
    return buildings, pathways, deliveries


# ---------------------------------------------------------------------
# Independent cost model, used by check_solution().
# You'll likely want your own faster version inside your solver --
# this one favors clarity.
# ---------------------------------------------------------------------

def _shortest_costs(pathways, buildings):
    graph = {b["building_id"]: [] for b in buildings}
    for p in pathways:
        graph[p["building_a"]].append((p["building_b"], p["distance_m"]))
        graph[p["building_b"]].append((p["building_a"], p["distance_m"]))

    costs = {}
    for source in graph:
        dist = {source: 0}
        queue = [(0, source)]
        seen = set()
        while queue:
            d, node = heapq.heappop(queue)
            if node in seen:
                continue
            seen.add(node)
            for neighbour, w in graph[node]:
                nd = d + w
                if neighbour not in dist or nd < dist[neighbour]:
                    dist[neighbour] = nd
                    heapq.heappush(queue, (nd, neighbour))
        costs[source] = dist
    return costs


# ---------------------------------------------------------------------
# check_solution -- do not modify. This is what we use for grading and
# for comparing results across teams, so use the SAME function you're
# handed rather than a lookalike you wrote yourself.
# ---------------------------------------------------------------------

def check_solution(buildings, pathways, deliveries, plan,
                    depot="B16", capacity=15.0):
    """
    Check whether `plan` is a legal delivery plan, and score it.

    Returns a dict:
        {
          "valid": bool,
          "errors": [str, ...],
          "total_distance_m": number,
          "requests_delivered": int,
          "requests_total": int,
        }
    """
    errors = []
    costs = _shortest_costs(pathways, buildings)
    valid_buildings = set(costs)
    requests = {d["request_id"]: d for d in deliveries}

    if not plan or plan[0].get("building") != depot or plan[0].get("action") != "start":
        errors.append("plan must start at the depot with action 'start'")
    if not plan or plan[-1].get("building") != depot or plan[-1].get("action") != "end":
        errors.append("plan must end at the depot with action 'end'")

    picked_up, dropped_off = set(), set()
    onboard = 0.0
    total_distance = 0.0

    for i, stop in enumerate(plan):
        building = stop.get("building")
        action = stop.get("action")

        if building not in valid_buildings:
            errors.append(f"stop {i}: unknown building {building!r}")
            continue

        if i > 0:
            prev = plan[i - 1]["building"]
            if prev in valid_buildings:
                leg = costs[prev].get(building)
                if leg is None:
                    errors.append(f"stop {i}: no route from {prev} to {building}")
                else:
                    total_distance += leg

        request_id = stop.get("request_id")

        if action == "pickup":
            if request_id not in requests:
                errors.append(f"stop {i}: unknown request {request_id!r}")
                continue
            if request_id in picked_up:
                errors.append(f"request {request_id} picked up more than once")
            if requests[request_id]["pickup"] != building:
                errors.append(f"request {request_id} picked up at the wrong building")
            picked_up.add(request_id)
            onboard += requests[request_id]["size_kg"]
            if onboard > capacity + 1e-9:
                errors.append(f"stop {i}: over capacity ({onboard:.1f} kg > {capacity} kg)")

        elif action == "dropoff":
            if request_id not in requests:
                errors.append(f"stop {i}: unknown request {request_id!r}")
                continue
            if request_id not in picked_up:
                errors.append(f"request {request_id} dropped off before pickup")
            if request_id in dropped_off:
                errors.append(f"request {request_id} dropped off more than once")
            if requests[request_id]["dropoff"] != building:
                errors.append(f"request {request_id} dropped off at the wrong building")
            dropped_off.add(request_id)
            onboard -= requests[request_id]["size_kg"]

        elif action not in ("start", "end"):
            errors.append(f"stop {i}: unknown action {action!r}")

    missing = set(requests) - dropped_off
    if missing:
        errors.append(f"{len(missing)} request(s) never delivered: {sorted(missing)[:5]}")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "total_distance_m": round(total_distance, 1),
        "requests_delivered": len(dropped_off),
        "requests_total": len(requests),
    }


def print_report(result, label=""):
    """Pretty-print a check_solution() result. Put this in your report."""
    print(f"--- {label} ---" if label else "---")
    print(f"valid:               {result['valid']}")
    if not result["valid"]:
        for e in result["errors"][:6]:
            print(f"    - {e}")
    print(f"total distance:      {result['total_distance_m']} m")
    print(f"requests delivered:  {result['requests_delivered']} / {result['requests_total']}")


# ---------------------------------------------------------------------
# YOUR WORK STARTS HERE
# ---------------------------------------------------------------------

class Delivery:
    def __init__(self, dropoff, pickup, priority, request_id, size_kg, window_end_min, window_start_min):
        self.dropoff = dropoff
        self.pickup = pickup
        self.priority = priority
        self.request_id = request_id
        self.size_kg = size_kg
        self.window_end_min = window_end_min
        self.window_start_min = window_start_min
    def __repr__(self):
        return "{"+str(self.dropoff)+"->"+str(self.pickup)+" priority:"+str(self.priority)+" id:"+str(self.request_id)+" size:"+str(self.size_kg)+" end:"+str(self.window_end_min)+" start:"+str(self.window_start_min)+"}"


class Path:
    def __init__(self, a, b, distance_m, time_s):
        self.a = a
        self.b = b
        self.distance_m = distance_m
        self.time_s = time_s
    def __repr__(self):
        return "{"+str(self.a)+"->"+str(self.b)+" "+str(self.distance_m)+"m "+str(self.time_s)+"s"+"}"

class Building:
    def __init__(self, bldg_id, name, bldg_type, x_m, y_m, packages: list[Delivery] = [],
                 pathways: list[Path] = []):
        self.bldg_id = bldg_id
        self.name = name
        self.bldg_type = bldg_type
        self.x_m = x_m
        self.y_m = y_m
        if packages:
            self.packages = packages
        else:
            self.packages = []
        if pathways:
            self.pathways = pathways
        else:
            self.pathways = []

def make_buildings(buildings: list[dict], pathways: list[dict], deliveries: list[dict]) -> dict:
    """
    Takes the list of building dicts and pathways dicts and returns a dict of building classes.
    Also makes pathways bidirectional.
    O(N) = buildings + pathways + deliveries
    """
    r = dict()
    for bldg in buildings:
        r[bldg['building_id']] = Building(bldg['building_id'], bldg['name'], bldg['type'],
                                          bldg['x_m'], bldg['y_m'])

    for i in pathways:
        path = Path(i['building_a'],i['building_b'],i['distance_m'],i['time_s'])
        r[path.a].pathways.append(path)
        reverse = Path(i['building_b'],i['building_a'],i['distance_m'],i['time_s'])
        r[path.b].pathways.append(reverse)

    for i in deliveries:
        delivery = Delivery(i['dropoff'],i['pickup'],i['priority'],i['request_id'],i['size_kg'],
                            i['window_end_min'],i['window_start_min'])
        bldg = delivery.pickup
        r[bldg].packages.append(delivery)

    return r

def prims(input_buildings: dict, start = 'B16') -> dict:
    """
    Takes a dict of Buildings and returns a new dict with the minimum necessary pathways.
    O(N) = (V+E)log(v), plus copying packages
    """
    buildings = dict()
    pathways = []
    loop = 0  # Each heap entry needs a different tie-break number.
    for p in input_buildings[start].pathways:
        pathways.append((p.distance_m,loop,p))
        loop += 1

    for id,bldg in input_buildings.items(): #copy _buildings to new dict before removing pathways
        buildings[id] = Building(bldg.bldg_id, bldg.name, bldg.bldg_type, bldg.x_m, bldg.y_m)
        for pkg in bldg.packages:
            buildings[id].packages.append(pkg)

    heapq.heapify(pathways)
    edges = set()
    vertices = set()
    vertices.add(start) # Store a building ID, not a Building object.
    #loop adding min path to edges
    while len(buildings) > len(vertices): # Stop when all buildings are visited.
        loop += 1
        min_path = heapq.heappop(pathways)[2] #[2] bc tuple
        nearest_building_id = min_path.b
        if nearest_building_id in vertices:
            continue
        for p in input_buildings[nearest_building_id].pathways:
            # p = input_buildings[nearest_building_id].pathways
            if p not in edges:
                loop += 1
                heapq.heappush(pathways, (p.distance_m, loop, p))

        vertices.add(nearest_building_id)
        edges.add(min_path)
    # add used pathways to new buildings
    for path in edges:
        bldg = buildings[path.a]
        bldg.pathways.append(path)
        bldg = buildings[path.b]
        reverse = Path(path.b, path.a, path.distance_m, path.time_s)
        bldg.pathways.append(reverse)
    return buildings


def dfs(buildings:dict[Building], start: str, goal: str) -> tuple[list, str, str]:
    """
    Run a depth-first search on a dict of Buildings from start until goal.
    Returns a tuple with (list of building IDs on the found path from goal to
    start, distance traveled, and time traveled).
    O(n) = V+E
    """
    if start == goal: # No walking is needed if we are already there.
        return [start], 0.0, 0.0
    visited = set()
    def dfs_r(buildings, v, visited, goal):
        visited.add(v)
        for path in buildings[v].pathways:
            building = path.b
            dist = path.distance_m
            time = path.time_s
            if building not in visited:
                if building == goal:
                    return [building], dist, time
                trip, total_dist, total_time = dfs_r(buildings, building, visited, goal)
                if None != trip:
                    dist += total_dist
                    time += total_time
                    trip.append(building)
                    return trip, dist, time
        # Return failure only after trying all neighbors.
        return None, None, None

    trip, dist, time = dfs_r(buildings, start, visited, goal)
    if trip is not None: # A failed search has no list to append to.
        trip.append(start)
    return trip, dist, time


def delivery_organization(deliveries):
    organized_deliveries = {}

    for d in deliveries:
        bldg = d["pickup"]
        req_id = d["request_id"]

        if bldg not in organized_deliveries:
            organized_deliveries[bldg] = {}

        organized_deliveries[bldg][req_id] = d
        # O(n deliveries)

    return organized_deliveries

def package_pickup(current_building, current_time, weight,
                          organized_deliveries, backpack, plan,
                          selected_id, capacity=15.0):

    CLD = {} #CLD = Current_Location_Deliveries#

    TCLD = {} #TCLD = Timed_Current_Location_Deliveries#

    OTCLD = {} #OTCLD = Open_Timed_Current_Location_Deliveries#

    NTCLD = {} #NTCLD = Not_Timed_Current_Location_Deliveries#

    # are there packages to pick up?
    if current_building in organized_deliveries:
        CLD = organized_deliveries[current_building].copy()

    else:
        return weight # Do not quit the entire program.

    # Alex's selected request must be collected before the other packages.
    # Otherwise the backpack may remain empty or the chosen request may not fit.
    if selected_id not in CLD:
        raise RuntimeError("Selected package is not at this building.")
    selected = CLD[selected_id]
    if selected["size_kg"] + weight > capacity + 1e-9:
        raise RuntimeError("Selected package exceeds carrying capacity.")
    if selected["window_start_min"] != "":
        if current_time < float(selected["window_start_min"]) * 60:
            raise RuntimeError("Selected package's window is not open yet.")
    # Late selected requests are still delivered, and the checker reports lateness.
    backpack[selected_id] = selected
    weight = weight + selected["size_kg"]
    plan.append({"building": current_building, "action": "pickup",
                 "request_id": selected_id, "time_s": current_time})
    del organized_deliveries[current_building][selected_id]
    del CLD[selected_id] # Do not pick the same package up again.

    # are any packages timed?
    for p in CLD:
        if CLD[p]["window_start_min"] != '':
            TCLD[p] = CLD[p] # Keep the request ID as the dictionary key.
        else:
            NTCLD[p] = CLD[p]

    # are any of the timed packages in the right time frame?
    if TCLD != {}:
        for request in TCLD:
            start_time = TCLD[request]["window_start_min"]
            end_time = TCLD[request]["window_end_min"]
            start_time = float(start_time) * 60 # Windows are in minutes; current_time is in seconds.
            end_time = float(end_time) * 60

            if (start_time <= current_time
                    and current_time <= end_time):
                    OTCLD[request] = TCLD[request]

    # can we pick up any of these timed packages if yes, do it
    if OTCLD != {}:
        for request in OTCLD:

            if OTCLD[request]["size_kg"] + weight <= (capacity + 1e-9):
                backpack[request] = OTCLD[request]

                weight = weight + OTCLD[request]["size_kg"]

                plan.append( {"building": OTCLD[request]["pickup"],
                               "action": "pickup",
                               "request_id": OTCLD[request]["request_id"],
                               "time_s": current_time} )

                del organized_deliveries[OTCLD[request]["pickup"]][request]

    if OTCLD == {}:
        high = {}
        norm = {}
        low ={}
        for request in NTCLD:
            if NTCLD[request]["priority"] == "HIGH" :
                high[request] = NTCLD[request]
            if NTCLD[request]["priority"] == "NORMAL":
                norm[request] = NTCLD[request]
            if NTCLD[request]["priority"] == "LOW":
                low[request] = NTCLD[request]

        if high != {}:
            for request in high:
                if high[request]["size_kg"] + weight <= (capacity + 1e-9):
                    backpack[request] = high[request]
                    weight = weight + high[request]["size_kg"]

                    plan.append( {"building": high[request]["pickup"],
                                  "action": "pickup",
                                  "request_id": high[request]["request_id"],
                                  "time_s": current_time} )

                    del organized_deliveries[high[request]["pickup"]][request]

        elif norm != {}:
            for request in norm:
                if norm[request]["size_kg"] + weight <= (capacity + 1e-9):
                    backpack[request] = norm[request]
                    weight = weight + norm[request]["size_kg"]

                    plan.append({"building": norm[request]["pickup"],
                                 "action": "pickup",
                                 "request_id": norm[request]["request_id"],
                                 "time_s": current_time})
                    del organized_deliveries[norm[request]["pickup"]][request]

        elif low != {}:
            for request in low:
                if low[request]["size_kg"] + weight <= (capacity + 1e-9):
                    backpack[request] = low[request]
                    weight = weight + low[request]["size_kg"]

                    plan.append({"building": low[request]["pickup"],
                                 "action": "pickup",
                                 "request_id": low[request]["request_id"],
                                 "time_s": current_time})
                    del organized_deliveries[low[request]["pickup"]][request]

    return weight # Send the updated weight back to solve().


def package_dropoff(current_building,weight, backpack, plan, current_time):
    # I should probably use time somehow in drop off

    for request in list(backpack): # Copy keys because we remove packages in the loop.
        if current_building == backpack[request]["dropoff"]:
            weight = weight - backpack[request]["size_kg"]
            plan.append({"building": current_building,
                         "action": "dropoff",
                         "request_id": backpack[request]["request_id"],
                         "time_s": current_time})
            del backpack[request] # Dictionaries use del, not remove().
        # Other packages stay in the backpack until their destination.
    return weight # Send the updated weight back to solve().


# Alex's original constant-time helpers: unchanged logic.
def window_is_open(package, current_time_s):
    start = package["window_start_min"]
    end = package["window_end_min"]
    return start == "" or (
        float(start) * 60 <= current_time_s <= float(end) * 60
    )


def get_priority_rank(package):
    priority_ranks = {"HIGH": 1, "NORMAL": 2, "LOW": 3}
    rank = priority_ranks[package["priority"]]
    if package["window_start_min"] == "":
        rank += 3
    return rank


def calculate_slack(package, current_time_s, travel_time_s):
    end = package["window_end_min"]
    if end == "":
        return float("inf")
    return float(end) * 60 - current_time_s - travel_time_s


# Alex's carried-package selector: same ranking and checks, but ordinary
# functions replace the anonymous sorting functions in the original.
def select_carried_package(backpack, current_building,
                           current_time_s, travel_cost):
    if not backpack:
        return None
    candidates = []
    for request_id, package in backpack.items():
        distance, seconds = travel_cost(current_building, package["dropoff"])
        slack = calculate_slack(package, current_time_s, seconds)
        candidates.append((get_priority_rank(package), slack, distance,
                           request_id, seconds))
    feasible = [c for c in candidates if c[1] >= 0]

    def slack_order(candidate):
        return (candidate[1], candidate[0], candidate[2], candidate[3])

    if not feasible:
        return backpack[min(candidates, key=slack_order)[3]]
    queue = feasible.copy()
    heapq.heapify(queue)
    while queue:
        _, _, _, request_id, seconds = heapq.heappop(queue)
        destination = backpack[request_id]["dropoff"]
        safe = True
        for _, _, _, other_id, _ in feasible:
            if other_id == request_id:
                continue
            other = backpack[other_id]
            if other["window_end_min"] == "":
                continue
            _, next_seconds = travel_cost(destination, other["dropoff"])
            if calculate_slack(other, current_time_s + seconds, next_seconds) < 0:
                safe = False
                break
        if safe:
            return backpack[request_id]
    return backpack[min(feasible, key=slack_order)[3]]


# Alex's pickup selector: same priority rules as the GitHub version.
# Ordinary named functions specify the sorting order instead of lambda.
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
            slack = calculate_slack(package, current_time_s, t1 + wait + t2)
            key = (get_priority_rank(package), slack, d1 + d2,
                   package["request_id"])
            candidate = (key, package, wait, t1 + wait + t2)
            if slack < 0:
                overdue.append(candidate)
            elif opens > current_time_s:
                future.append(candidate)
            else:
                available.append(candidate)

    def priority_order(candidate):
        return candidate[0]

    def slack_order(candidate):
        return (candidate[0][1], candidate[0])

    def opening_order(candidate):
        return (float(candidate[1]["window_start_min"]), candidate[0])

    for _, package, wait, duration in sorted(available, key=priority_order):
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
        _, package, wait, _ = min(available, key=slack_order)
    elif future:
        _, package, wait, _ = min(future, key=opening_order)
    elif overdue:
        _, package, wait, _ = min(overdue, key=slack_order)
    else:
        return None, 0
    return package, wait


# Alex's checker: unchanged logic. Both pickup and dropoff must be on time.
def check_time_windows(deliveries, plan, stop_times_s):
    if len(plan) != len(stop_times_s):
        raise ValueError("Each stop must have a timestamp.")
    timed = {p["request_id"]: p for p in deliveries
             if p["window_start_min"] != ""}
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
            errors.append(f"{request_id}: {action} outside delivery window")
        if action == "dropoff":
            delivered.add(request_id)
    for request_id in sorted(timed.keys() - delivered):
        failed.add(request_id)
        errors.append(f"{request_id}: not delivered")
    return {"valid": not failed, "errors": errors,
            "windows_met": len(timed) - len(failed),
            "windows_total": len(timed), "windows_failed": len(failed)}


# Team integration: one delivery loop, with a choice of graph.
# Each call starts fresh and returns one plan as the professor expects.
# This also lets us time the two approaches independently.
def solve(buildings, pathways, deliveries, depot="B16", capacity=15.0,
          method="full_graph"):
    bldgs = make_buildings(buildings, pathways, deliveries)
    if method == "prim":
        bldgs = prims(bldgs, depot)
    elif method != "full_graph":
        raise ValueError("Unknown graph method.")

    plan = [{"building": depot, "action": "start", "time_s": 0}]
    organized_deliveries = delivery_organization(deliveries)
    weight = 0
    time = 0
    distance = 0
    backpack = {}
    current_building = depot

    def travel_cost(start, end):
        trip, dist, seconds = dfs(bldgs, start, end)
        if trip is None:
            raise RuntimeError(f"No path from {start} to {end}.")
        return dist, seconds

    while any(organized_deliveries.values()) or backpack:
        if not backpack:
            package, wait_s = select_pickup(
                organized_deliveries, current_building, time, travel_cost
            )
            if package is None:
                raise RuntimeError("No pickup selected.")
            destination = package["pickup"]
            dist, seconds = travel_cost(current_building, destination)
            distance += dist
            time += seconds + wait_s
            current_building = destination
            weight = package_pickup(
                current_building, time, weight, organized_deliveries,
                backpack, plan, package["request_id"], capacity
            )

        package = select_carried_package(
            backpack, current_building, time, travel_cost
        )
        if package is None:
            raise RuntimeError("No carried package selected.")
        destination = package["dropoff"]
        dist, seconds = travel_cost(current_building, destination)
        distance += dist
        time += seconds
        current_building = destination
        weight = package_dropoff(current_building, weight, backpack, plan, time)

    dist, seconds = travel_cost(current_building, depot)
    distance += dist
    time += seconds
    plan.append({"building": depot, "action": "end", "time_s": time,
                 "walk_distance_m": distance})
    return plan


# Required SMALL baseline: try each order of the eight requests, one at a time.
# Use the same shortest-distance cost model as the professor's checker.
# This is a distance-only sequential baseline, not a time-window solver.
def sequential_brute_force(buildings, pathways, deliveries, depot="B16"):
    from itertools import permutations
    if len(deliveries) > 8:
        raise ValueError("Only run the exhaustive baseline on SMALL.")
    costs = _shortest_costs(pathways, buildings)
    best_distance = float("inf")
    best_order = None
    for order in permutations(deliveries):
        current = depot
        distance = 0
        for package in order:
            distance += costs[current][package["pickup"]]
            distance += costs[package["pickup"]][package["dropoff"]]
            current = package["dropoff"]
        distance += costs[current][depot]
        if distance < best_distance:
            best_distance = distance
            best_order = order
    plan = [{"building": depot, "action": "start"}]
    for package in best_order:
        plan.append({"building": package["pickup"], "action": "pickup",
                     "request_id": package["request_id"]})
        plan.append({"building": package["dropoff"], "action": "dropoff",
                     "request_id": package["request_id"]})
    plan.append({"building": depot, "action": "end"})
    return plan


# Run and check both approaches separately, and measure real runtime.
if __name__ == "__main__":
    from time import perf_counter
    buildings, pathways, deliveries = load_data()
    for label, n in [("SMALL", 8), ("MEDIUM", 16), ("FULL", 30)]:
        subset = deliveries[:n]
        for method in ["full_graph", "prim"]:
            start = perf_counter()
            plan = solve(buildings, pathways, subset, method=method)
            runtime = perf_counter() - start
            result = check_solution(buildings, pathways, subset, plan)
            print_report(result, label=f"{label} - {method}")
            stop_times = [stop["time_s"] for stop in plan]
            windows = check_time_windows(subset, plan, stop_times)
            print(f"Runtime: {runtime:.6f} seconds")
            print(f"Actual walking distance: {plan[-1]['walk_distance_m']:.1f} m")
            print(f"Elapsed delivery time: {plan[-1]['time_s']/60:.2f} minutes")
            print(f"Time windows met: {windows['windows_met']} / {windows['windows_total']}")
            for error in windows["errors"]:
                print("   -", error)
            print()
        if label == "SMALL":
            start = perf_counter()
            plan = sequential_brute_force(buildings, pathways, subset)
            runtime = perf_counter() - start
            result = check_solution(buildings, pathways, subset, plan)
            print_report(result, label="SMALL - Sequential brute force (distance only)")
            print(f"Runtime: {runtime:.6f} seconds")
            print()
