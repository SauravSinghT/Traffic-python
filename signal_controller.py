# signal_controller.py
import time
import serial

BASE = 10
WEIGHT = 2
MIN_GREEN = 8
MAX_GREEN = 50
CYCLE = 90
YELLOW_ALLRED = 6
PRIORITY_THRESHOLD = 5 

# New: Weights for different vehicle sizes
VEHICLE_WEIGHTS = {
    'small': 1,
    'medium': 2,
    'large': 4
}

def calculate_priority_score(counts_by_size):
    """Calculates a total weighted score for each lane."""
    scores = {}
    for lane, sizes in counts_by_size.items():
        score = 0
        for size, count in sizes.items():
            score += count * VEHICLE_WEIGHTS.get(size, 0)
        scores[lane] = score
    return scores

def allocate_green_fixed_cycle(scores, base=BASE, weight=WEIGHT, cycle=CYCLE):
    """Allocates green time based on weighted scores."""
    available_time = cycle - YELLOW_ALLRED
    raw = {a: base + weight * scores[a] for a in scores}
    sum_raw = sum(raw.values()) or 1
    alloc = {a: raw[a] / sum_raw * available_time for a in scores}
    final = {a: max(MIN_GREEN, min(MAX_GREEN, round(alloc[a]))) for a in scores}
    
    total = sum(final.values())
    diff = available_time - total
    if diff != 0:
        sorted_apps = sorted(scores, key=lambda x: scores[x], reverse=(diff > 0))
        i = 0
        while diff != 0 and i < len(sorted_apps):
            a = sorted_apps[i % len(sorted_apps)]
            if diff > 0 and final[a] < MAX_GREEN:
                final[a] += 1
                diff -= 1
            elif diff < 0 and final[a] > MIN_GREEN:
                final[a] -= 1
                diff += 1
            i += 1
    return final

def find_highest_priority_lane(scores, current_lane, green_times):
    priority_lane = None
    max_score = 0
    
    for lane, score in scores.items():
        if lane != current_lane and score > max_score and score >= PRIORITY_THRESHOLD:
            max_score = score
            priority_lane = lane
    
    if priority_lane and scores.get(current_lane, 0) < max_score * 0.5:
        return priority_lane
    
    return None

class DynamicSignalController:
    def __init__(self, lanes):
        self.lanes = lanes
        self.lane_cycle = list(lanes.keys())
        self.current_lane_index = 0
        self.current_state = {lane: "RED" for lane in self.lanes}
        self.timer_start = time.time()
        self.current_duration = 0
        self.green_times = {}
        self.counts_by_size = {}

        try:
            self.ser = serial.Serial('COM3', 9600, timeout=1) 
        except serial.SerialException as e:
            print(f"Could not open serial port: {e}")
            self.ser = None

    def send_command(self, lane, color):
        if self.ser:
            command = f"{lane}_{color}\n".encode('utf-8')
            self.ser.write(command)

    def update(self, counts_by_size):
        self.counts_by_size = counts_by_size
        self.scores = calculate_priority_score(self.counts_by_size)
        self.green_times = allocate_green_fixed_cycle(self.scores)
        
    def get_state(self):
        current_time = time.time()
        elapsed = current_time - self.timer_start

        current_lane = self.lane_cycle[self.current_lane_index]
        green_duration = self.green_times.get(current_lane, MIN_GREEN)
        
        if self.current_state[current_lane] == "GREEN":
            priority_lane = find_highest_priority_lane(self.scores, current_lane, self.green_times)
            if elapsed >= MIN_GREEN and priority_lane:
                self.current_state[current_lane] = "YELLOW"
                self.send_command(current_lane, "YELLOW")
                self.timer_start = time.time()
                return self.current_state, self.current_lane_index, 3 - (time.time() - self.timer_start)

            self.current_duration = green_duration
            if elapsed >= self.current_duration:
                self.current_state[current_lane] = "YELLOW"
                self.send_command(current_lane, "YELLOW")
                self.timer_start = time.time()
        
        elif self.current_state[current_lane] == "YELLOW":
            self.current_duration = 3
            if elapsed >= self.current_duration:
                self.current_state[current_lane] = "RED"
                self.send_command(current_lane, "RED")
                
                priority_lane = find_highest_priority_lane(self.scores, current_lane, self.green_times)
                if priority_lane:
                    self.current_lane_index = self.lane_cycle.index(priority_lane)
                else:
                    self.current_lane_index = (self.current_lane_index + 1) % len(self.lane_cycle)

                next_lane = self.lane_cycle[self.current_lane_index]
                self.current_state[next_lane] = "GREEN"
                self.send_command(next_lane, "GREEN")
                self.timer_start = time.time()
        
        else:
            if sum(1 for v in self.current_state.values() if v == "GREEN") == 0:
                 current_lane = self.lane_cycle[self.current_lane_index]
                 self.current_state[current_lane] = "GREEN"
                 self.send_command(current_lane, "GREEN")
                 self.timer_start = time.time()
        
        return self.current_state, self.current_lane_index, self.current_duration - elapsed