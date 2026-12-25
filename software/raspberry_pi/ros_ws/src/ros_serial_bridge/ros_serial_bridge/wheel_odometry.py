import math

PACKET_PERIOD_S = 0.02
MAX_PLAUSIBLE_TICKS_PER_PACKET = 250


class WheelOdometry:

    def __init__(self, wheel_separation, wheel_diameter, ticks_per_rev):
        self.wheel_separation = wheel_separation
        self.meters_per_tick = math.pi * wheel_diameter / ticks_per_rev
        self.previous_totals = None
        self.x = 0.0
        self.y = 0.0
        self.heading = 0.0
        self.linear_vel = 0.0
        self.angular_vel = 0.0

    def update(self, tick_totals):
        distance_sum = 0.0
        turn_sum = 0.0
        for totals in tick_totals:
            distance, turn = self.motion_since_previous(totals)
            self.move(distance, turn)
            distance_sum += distance
            turn_sum += turn

        elapsed = len(tick_totals) * PACKET_PERIOD_S
        self.linear_vel = distance_sum / elapsed
        self.angular_vel = turn_sum / elapsed

    def motion_since_previous(self, totals):
        previous = self.previous_totals or totals
        self.previous_totals = totals
        ticks = [new - old for new, old in zip(totals, previous)]
        uno_restarted = max(map(abs, ticks)) > MAX_PLAUSIBLE_TICKS_PER_PACKET
        if uno_restarted:
            return 0.0, 0.0

        front_left, rear_left, front_right, rear_right = ticks
        left = (front_left + rear_left) / 2 * self.meters_per_tick
        right = (front_right + rear_right) / 2 * self.meters_per_tick
        return (left + right) / 2, (right - left) / self.wheel_separation

    def move(self, distance, turn):
        middle_heading = self.heading + turn / 2
        self.x += distance * math.cos(middle_heading)
        self.y += distance * math.sin(middle_heading)
        self.heading = math.remainder(self.heading + turn, math.tau)
