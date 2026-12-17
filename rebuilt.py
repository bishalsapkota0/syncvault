#!/usr/bin/env pybricks-micropython
"""EV3 known-course navigation; also runs on desktop Python for planning."""
import math

# Course dimensions and coordinates, in meters.
TILE = 0.305
W, H = 4.88, 3.05
obstacle = [
    (0.915, 0.305), (0.915, 0.610), (0.915, 0.915),
    (0.915, 1.220), (0.915, 1.525), (0.915, 1.833),
    (1.830, 1.220), (1.830, 1.525), (1.830, 1.830),
    (1.830, 2.135), (1.830, 2.440), (1.830, 2.745),
    (2.745, 1.525), (2.745, 1.830),
    (3.355, 0.915), (3.355, 1.220),
    (3.660, 0.915), (3.660, 1.220),
]
start = (0.305, 0.610)
goal = (3.660, 1.830)
START_HEADING_DEG = 0.0   # Robot must physically point along +X at start.

# Robot geometry: measure from the center of drive axle to the farthest edge.
ROBOT_RADIUS = 0.16
SAFETY_MARGIN = 0.04
GOAL_REACH = 0.20
WHEEL_DIAMETER_MM = 68.8
AXLE_TRACK_MM = 102.0
LEFT_PORT = 'B'
RIGHT_PORT = 'A'
# Change to COUNTERCLOCKWISE if the left or right wheel drives backward.
LEFT_MOTOR_DIRECTION = 'CLOCKWISE'
RIGHT_MOTOR_DIRECTION = 'CLOCKWISE'
GYRO_PORT = 'S2'
# Clockwise hand turn produced negative gyro readings: gyro angle is CCW-positive.
GYRO_CCW_SIGN = 1
STRAIGHT_SPEED = 85
STRAIGHT_ACCEL = 80
TURN_SPEED = 35
TURN_ACCEL = 40
DRIVE_CHUNK_MM = 70

STEP = TILE / 2.0
NX = int(round(W / STEP))
NY = int(round(H / STEP))
MOVES = ((1, 0), (-1, 0), (0, 1), (0, -1),
         (1, 1), (1, -1), (-1, 1), (-1, -1))
OBSTACLES = [p for p in obstacle if p[0] >= 0 and p[1] >= 0]


def distance(a, b):
    return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2)


def node_pos(node):
    return (node[0]*STEP, node[1]*STEP)


def obstacle_distance(p, o):
    dx = max(abs(p[0]-o[0]) - TILE/2, 0)
    dy = max(abs(p[1]-o[1]) - TILE/2, 0)
    return math.sqrt(dx*dx + dy*dy)


def is_free(p, clear):
    x, y = p
    if x < clear or x > W-clear or y < clear or y > H-clear:
        return False
    for o in OBSTACLES:
        if obstacle_distance(p, o) < clear:
            return False
    return True


def line_free(a, b, clear):
    # Sample at most 10 mm apart; conservative geometric collision check.
    n = max(1, int(math.ceil(distance(a, b)/0.01)))
    for k in range(n+1):
        t = float(k)/n
        p = (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
        if not is_free(p, clear):
            return False
    return True


def dijkstra(clear):
    if not is_free(start, clear):
        print('START is unsafe; check dimensions/coordinates')
        return None
    if not is_free(goal, clear):
        print('Goal center is unsafe; seek a reachable point in goal circle')

    free = {}
    for i in range(NX+1):
        for j in range(NY+1):
            node = (i, j)
            free[node] = is_free(node_pos(node), clear)

    # Connect the exact start position to nearby visible grid nodes.
    distances = {}
    previous = {}
    frontier = set()
    for node in free:
        if free[node] and distance(start, node_pos(node)) <= 2.1*STEP:
            if line_free(start, node_pos(node), clear):
                distances[node] = distance(start, node_pos(node))
                previous[node] = None
                frontier.add(node)

    if not frontier:
        print('No safe connection from start to grid')
        return None

    visited = set()
    finish = None
    while frontier:
        u = min(frontier, key=lambda n: distances[n])
        frontier.remove(u)
        if line_free(node_pos(u), goal, clear):
            finish = u
            break
        # Also accept a point within the goal circle when center is blocked.
        if distance(node_pos(u), goal) <= GOAL_REACH:
            finish = u
            break
        visited.add(u)
        for di, dj in MOVES:
            v = (u[0]+di, u[1]+dj)
            if v in visited or not free.get(v, False):
                continue
            if not line_free(node_pos(u), node_pos(v), clear):
                continue
            nd = distances[u] + distance(node_pos(u), node_pos(v))
            if nd < distances.get(v, 1e99):
                distances[v] = nd
                previous[v] = u
                frontier.add(v)

    if finish is None:
        print('No safe path found')
        return None
    path = []
    n = finish
    while n is not None:
        path.append(node_pos(n))
        n = previous[n]
    path.reverse()
    path.insert(0, start)
    if line_free(path[-1], goal, clear):
        path.append(goal)
    return path


def smooth(path, clear):
    result = [path[0]]
    i = 0
    while i < len(path)-1:
        j = len(path)-1
        while j > i+1 and not line_free(path[i], path[j], clear):
            j -= 1
        result.append(path[j])
        i = j
    return result


def norm(degrees):
    while degrees > 180:
        degrees -= 360
    while degrees <= -180:
        degrees += 360
    return degrees


def run():
    clear = ROBOT_RADIUS + SAFETY_MARGIN
    raw = dijkstra(clear)
    if not raw:
        return
    waypoints = smooth(raw, clear)
    print('Clearance: %.3f m' % clear)
    print('Waypoints:')
    for p in waypoints:
        print('(%.3f, %.3f)' % p)

    try:
        from pybricks.hubs import EV3Brick
        from pybricks.ev3devices import Motor, GyroSensor
        from pybricks.parameters import Port, Direction
        from pybricks.robotics import DriveBase
        from pybricks.tools import wait
    except ImportError:
        print('Desktop mode: plan only, no motors')
        return

    ev3 = EV3Brick()
    left = Motor(getattr(Port, LEFT_PORT),
                 positive_direction=getattr(Direction, LEFT_MOTOR_DIRECTION))
    right = Motor(getattr(Port, RIGHT_PORT),
                  positive_direction=getattr(Direction, RIGHT_MOTOR_DIRECTION))
    drive = DriveBase(left, right, WHEEL_DIAMETER_MM, AXLE_TRACK_MM)
    drive.settings(STRAIGHT_SPEED, STRAIGHT_ACCEL, TURN_SPEED, TURN_ACCEL)
    gyro = GyroSensor(getattr(Port, GYRO_PORT))
    # Do not move robot during gyro initialization.
    wait(2000)
    gyro.reset_angle(0)

    def actual_heading():
        return START_HEADING_DEG + GYRO_CCW_SIGN * gyro.angle()

    def turn_to(target):
        # DriveBase positive turn = clockwise; mathematical heading CCW-positive.
        # Measure again after each turn instead of assuming the turn succeeded.
        for attempt in range(5):
            error = norm(target - actual_heading())
            if abs(error) <= 2.0:
                return True
            drive.turn(-error)
            wait(120)
        error = norm(target - actual_heading())
        if abs(error) > 8.0:
            print('Unsafe turn error: %.1f deg' % error)
            return False
        return True

    here = waypoints[0]
    ev3.speaker.beep()
    for destination in waypoints[1:]:
        dx = destination[0]-here[0]
        dy = destination[1]-here[1]
        length = distance(here, destination)
        if length < 0.005:
            here = destination
            continue
        target = math.atan2(dy, dx)*180/math.pi
        if not turn_to(target):
            drive.stop()
            ev3.screen.print('TURN ERROR')
            return
        remaining = length*1000
        while remaining > 0:
            # Short straight segments allow correction of accumulated heading drift.
            chunk = min(DRIVE_CHUNK_MM, remaining)
            drive.straight(chunk)
            remaining -= chunk
            if remaining > 1 and not turn_to(target):
                drive.stop()
                ev3.screen.print('HEADING ERROR')
                return
        here = destination
        print('Reached planned waypoint:', here)
    drive.stop()
    print('Finished. Last planned location:', here)
    ev3.screen.print('FINISHED')
    ev3.speaker.beep(1000, 400)


run()
