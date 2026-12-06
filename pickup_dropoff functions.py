def delivery_organization(deliveries, deliveries_by_building)
    deliveries_by_building = {}

    for d in deliveries:
        bldg = d["pickup"]
        req_id = d["request_id"]

        if bldg not in  deliveries_by_building:
            deliveries_by_building[bldg] = {}

        deliveries_by_building[bldg][req_id] = d


def Package_pickup_search(current_building, current_time, weight,
                          deliveries_by_building , package_log, plan, ):

    CLD = {} #CLD = Current_Location_Deliveries#

    TCLD = {} #TCLD = Timed_Current_Location_Deliveries#

    OTCLD = {} #OTCLD = Open_Timed_Current_Location_Deliveries#

    NTCLD = {} #NTCLD = Not_Timed_Current_Location_Deliveries#

    # are there packages to pick up?
    if current_building in  deliveries_by_building:
        CLD = deliveries_by_building[current_building].copy()


    # for p in range len(deliveries):
    #     if current_building == deliveries[p]["pickup"]:
    #         CLD.update(deliveries[p])
    # if CLD == {}: return "No package to pickup" quit

    # are any packages timed?
    for p in range len(CLD):
        if CLD[p]["window_start_min"] != '':
            TCLD.update(CLD[p])
        else:
            NTCLD.update(CLD[p])

    # are any of the timed packages in the right time frame?
    if TCLD != {}:
        for p in range len(TCLD):
            if TCLD[p]["window_start_min"] <= (current_time * 60)
                and (current_time * 60) <= TCLD[p]["window_end_min"]:(
                    OTCLD.update(TCLD[p]))

    # can we pick up any of these timed packages if yes, do it
    if OTCLD != {}:
        for p in range len(OTCLD):
            if OTCLD[p]["size_kg"] + weight <= 15:
                package_log.update(OTCLD[p])
                weight = weight + OTCLD[p]["size_kg"]
                plan = plan + {"building": OTCLD[p]["pickup"],
                               "action": "pickup",
                               "request_id": OTCLD[p]["request_id"]}
                for q in len(deliveries):
                    if deliveries[q]["request_id"] == OTCLD[p]["request_id"]:
                        deliveries.remove(deliveries[q])
    else if OTCLD == {}:
        for p in range len(NTCLD):
            if NTCLD[p]["priority"] == "high"



# should be much faster than pick up
def Package_dropoff_search(current_building,current_time,
                           weight,package_log,plan):# (this might change)
    # I should probably use time somehow in drop off

    for p in range len(package_log):
        if current_building == package_log[p]["dropoff"]:
            weight = weight - package_log[p]["size_kg"]
            plan = plan + {"building": package_log[p]["dropoff"],
                           "action": "dropoff",
                           "request_id": package_log[p]["request_id"]}
            package_log.remove(package_log[p])
        else:
            return "No package to dropoff" quit