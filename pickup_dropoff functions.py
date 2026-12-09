def delivery_organization(deliveries, organized_deliveries):
    organized_deliveries = {}

    for d in deliveries:
        bldg = d["pickup"]
        req_id = d["request_id"]

        if bldg not in organized_deliveries:
            organized_deliveries[bldg] = {}

        organized_deliveries[bldg][req_id] = d
        # O(n deliveries)


def package_pickup_search(current_building, current_time, weight,
                          organized_deliveries, backpack, plan, ):

    CLD = {} #CLD = Current_Location_Deliveries#

    TCLD = {} #TCLD = Timed_Current_Location_Deliveries#

    OTCLD = {} #OTCLD = Open_Timed_Current_Location_Deliveries#

    NTCLD = {} #NTCLD = Not_Timed_Current_Location_Deliveries#

    # are there packages to pick up?
    if current_building in organized_deliveries:
        CLD = organized_deliveries[current_building].copy()

    else:
        quit()


    # old slower version
    # for p in range len(deliveries):
    #     if current_building == deliveries[p]["pickup"]:
    #         CLD.update(deliveries[p])
    # if CLD == {}: return "No package to pickup" quit

    # are any packages timed?
    for p in CLD:
        if CLD[p]["window_start_min"] != '':
            TCLD.update(CLD[p])
        else:
            NTCLD.update(CLD[p])

    # are any of the timed packages in the right time frame?
    if TCLD != {}:
        for request in TCLD:
            start_time = TCLD[request]["window_start_min"]
            end_time = TCLD[request]["window_end_min"]
            start_time = int(start_time)
            end_time = int(end_time)

            if (start_time <= current_time * 60
                    and current_time * 60 <= end_time):
                    OTCLD.update(TCLD[request])

    # can we pick up any of these timed packages if yes, do it
    if OTCLD != {}:
        for request in OTCLD:

            if OTCLD[request]["size_kg"] + weight <= ( 15 + 1e-9):
                backpack.update(OTCLD[request])

                weight = weight + OTCLD[request]["size_kg"]

                plan.append( {"building": OTCLD[request]["pickup"],
                               "action": "pickup",
                               "request_id": OTCLD[request]["request_id"]} )

                #older slower version
                # for q in len(deliveries):
                #     if deliveries[q]["request_id"] == OTCLD[p]["request_id"]:
                #         deliveries.remove(deliveries[q])

                del organized_deliveries [ [ OTCLD[request]["pickup"] ]
                                           [ OTCLD[request]["request_id"] ] ]

    if OTCLD == {}:
        high = {}
        norm = {}
        low ={}
        for request in NTCLD:
            if NTCLD[request]["priority"] == "HIGH" :
                high.update(NTCLD[request])
            if NTCLD[request]["priority"] == "NORMAL":
                norm.update(NTCLD[request])
            if NTCLD[request]["priority"] == "LOW":
                low.update(NTCLD[request])

        if high != {}:
            for request in high:
                if high[request]["size_kg"] + weight <= ( 15 + 1e-9):
                    backpack.update(high[request])
                    weight = weight + high[request]["size_kg"]

                    plan.append( {"building": high[request]["pickup"],
                                  "action": "pickup",
                                  "request_id": high[request]["request_id"]} )

                    del organized_deliveries[ [ high[request]["pickup"] ]
                                            [ high[request]["request_id"] ] ]

        elif norm != {}:
            for request in norm:
                if norm[request]["size_kg"] + weight <= ( 15 + 1e-9):
                    backpack.update(norm[request])
                    weight = weight + norm[request]["size_kg"]

                    plan.append({"building": norm[request]["pickup"],
                                 "action": "pickup",
                                 "request_id": norm[request]["request_id"]})
                    del organized_deliveries[ [norm[request]["pickup"]]
                                             [norm[request]["request_id"]] ]

        elif low != {}:
            for request in low:
                if low[request]["size_kg"] + weight <= ( 15 + 1e-9):
                    backpack.update(low[request])
                    weight = weight + low[request]["size_kg"]

                    plan.append({"building": low[request]["pickup"],
                                 "action": "pickup",
                                 "request_id": low[request]["request_id"]})
                    del organized_deliveries[[low[request]["pickup"]]
                                             [low[request]["request_id"]]]



            # should be much faster than pick up
def package_dropoff_search(current_building,
                           weight, backpack, plan):# (this might change)
    # I should probably use time somehow in drop off

    for request in backpack:
        if current_building == backpack[request]["dropoff"]:
            weight = weight - backpack[request]["size_kg"]
            plan.append({"building": current_building,
                         "action": "dropoff",
                         "request_id": backpack[request]["request_id"]})
            backpack.remove(backpack[request])
        else:
            quit()