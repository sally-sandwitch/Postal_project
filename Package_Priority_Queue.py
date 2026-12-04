    #TODO:






    def __init__(self):
        # TODO: pick your internal representation, e.g. self.a = []
        self.patient_queue = []

    def add_patient(self, patient_id, esi_level, arrival_time):
        """Add a patient.

        patient_id:  any hashable identifier for the patient (e.g. a string)
        esi_level:   int, 1-5 (1 = most critical)
        arrival_time: non-negative int, the simulated time they arrived
        """

        left = 0
        right = len(self.patient_queue)

        if len(self.patient_queue) >=1:
            inserted=False
            while(right >= left):
                mid = left + (right - left) // 2
                if (self.patient_queue[mid][1] == esi_level):

                    if self.patient_queue[mid][2] >= arrival_time:
                       (self.patient_queue.insert
                        (mid, (patient_id, esi_level, arrival_time)))
                       inserted= True

                    elif(self.patient_queue[mid][2] < arrival_time  ):
                        (self.patient_queue.insert
                         (mid+1, (patient_id, esi_level, arrival_time)))
                        inserted = True
                    break


                elif self.patient_queue[mid][1] > esi_level:
                    left = mid + 1
                    (self.patient_queue.insert
                     (mid, (patient_id, esi_level, arrival_time)))
                    print(len(self.patient_queue))
                    inserted = True
                    break


                else:
                    right = mid - 1

            if(inserted == False):
                (self.patient_queue.append
                 ((patient_id, esi_level, arrival_time)))

        elif len(self.patient_queue) == 0:
           self.patient_queue.append((patient_id, esi_level, arrival_time))



    def next_patient(self):

        if len(self.patient_queue) == 0:
            raise IndexError("patient queue is empty")
        else:
            return self.patient_queue.pop(0)

    def peek_next(self):
        """Same answer as next_patient(), without removing it.

        Raise IndexError if the queue is empty.
        """
        # TODO
        if len(self.patient_queue) == 0:
            raise IndexError("patient queue is empty")
        else:
            return self.patient_queue[0]


    def is_empty(self):
        """Return True if there are no patients waiting."""
        # TODO
        if len(self.patient_queue) == 0:
            return True
        else: return False


    def __len__(self):
        """Return the number of patients currently waiting."""
        # TODO
        return len(self.patient_queue)


def run_simulation(events, queue):

    i = 0
    patient_log = []
    for count in range(len(events)):
        timestamp, event_type, payload = events[count]
        if event_type == "ARRIVE":
            patient_id, esi_level = payload
            queue.add_patient( patient_id, esi_level,timestamp)
        elif event_type == "TREAT" and len(queue.patient_queue) >= 1 :
            output = queue.next_patient()
            patient_id, esi_level, arrival_time = output
            wait_time = timestamp - arrival_time
            patient_log.append((timestamp, patient_id, esi_level, wait_time))

    return patient_log