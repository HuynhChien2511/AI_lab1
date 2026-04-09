import os
from collections import deque

from lab1.vacuum import *

DEBUG_OPT_DENSEWORLDMAP = False

AGENT_STATE_UNKNOWN = 0
AGENT_STATE_WALL = 1
AGENT_STATE_CLEAR = 2
AGENT_STATE_DIRT = 3
AGENT_STATE_HOME = 4

AGENT_DIRECTION_NORTH = 0
AGENT_DIRECTION_EAST = 1
AGENT_DIRECTION_SOUTH = 2
AGENT_DIRECTION_WEST = 3

def direction_to_string(cdr):
    cdr %= 4
    return "NORTH" if cdr == AGENT_DIRECTION_NORTH else \
        "EAST" if cdr == AGENT_DIRECTION_EAST else \
        "SOUTH" if cdr == AGENT_DIRECTION_SOUTH else \
        "WEST"


"""
Internal state of a vacuum agent
"""
class MyAgentState:

    def __init__(self, width, height):

        # Initialize perceived world state
        self.world = [[AGENT_STATE_UNKNOWN for _ in range(height)] for _ in range(width)]
        self.world[1][1] = AGENT_STATE_HOME

        # Agent internal state
        self.last_action = ACTION_NOP
        self.direction = AGENT_DIRECTION_EAST
        self.pos_x = 1
        self.pos_y = 1

        # Metadata
        self.world_width = width
        self.world_height = height
        print(width, height)

    """
    Update perceived agent location
    """
    def update_position(self, bump):
        if not bump and self.last_action == ACTION_FORWARD:
            if self.direction == AGENT_DIRECTION_EAST:
                self.pos_x += 1
            elif self.direction == AGENT_DIRECTION_SOUTH:
                self.pos_y += 1
            elif self.direction == AGENT_DIRECTION_WEST:
                self.pos_x -= 1
            elif self.direction == AGENT_DIRECTION_NORTH:
                self.pos_y -= 1

    """
    Update perceived or inferred information about a part of the world
    """
    def update_world(self, x, y, info):
        self.world[x][y] = info

    """
    Dumps a map of the world as the agent knows it
    """
    def print_world_debug(self):
        for y in range(self.world_height):
            for x in range(self.world_width):
                if self.world[x][y] == AGENT_STATE_UNKNOWN:
                    print("?" if DEBUG_OPT_DENSEWORLDMAP else " ? ", end="")
                elif self.world[x][y] == AGENT_STATE_WALL:
                    print("#" if DEBUG_OPT_DENSEWORLDMAP else " # ", end="")
                elif self.world[x][y] == AGENT_STATE_CLEAR:
                    print("." if DEBUG_OPT_DENSEWORLDMAP else " . ", end="")
                elif self.world[x][y] == AGENT_STATE_DIRT:
                    print("D" if DEBUG_OPT_DENSEWORLDMAP else " D ", end="")
                elif self.world[x][y] == AGENT_STATE_HOME:
                    print("H" if DEBUG_OPT_DENSEWORLDMAP else " H ", end="")

            print()
        print()


"""
Vacuum agent
"""
class MyVacuumAgent(Agent):

    def __init__(self, world_width, world_height, log, search_mode=None):
        super().__init__(self.execute)
        self.initial_random_actions = 10
        self.state = MyAgentState(world_width, world_height)
        self.log = log
        self.visited_locations = set()
        self.search_nodes_expanded = 0
        self.task_complete = False
        self.current_path = []
        self.path_index = 0
        self.search_mode = search_mode or os.environ.get("LAB1_SEARCH_MODE", "BFS")
        self.search_mode = self.search_mode.strip().upper()
        if self.search_mode not in {"BFS", "DFS"}:
            self.search_mode = "BFS"

    def move_to_random_start_position(self, bump):
        action = random()

        self.initial_random_actions -= 1
        self.state.update_position(bump)

        if action < 0.1666666:
            self.state.direction = (self.state.direction + 3) % 4
            self.state.last_action = ACTION_TURN_LEFT
            return ACTION_TURN_LEFT
        elif action < 0.3333333:
            self.state.direction = (self.state.direction + 1) % 4
            self.state.last_action = ACTION_TURN_RIGHT
            return ACTION_TURN_RIGHT
        else:
            self.state.last_action = ACTION_FORWARD
            return ACTION_FORWARD

    def execute(self, percept):

        ###########################
        # DO NOT MODIFY THIS CODE #
        ###########################

        bump = percept.attributes["bump"]
        dirt = percept.attributes["dirt"]
        home = percept.attributes["home"]

        # Move agent to a randomly chosen initial position
        if self.initial_random_actions > 0:
            self.log("Moving to random start position ({} steps left)".format(self.initial_random_actions))
            return self.move_to_random_start_position(bump)

        # Finalize randomization by properly updating position (without subsequently changing it)
        elif self.initial_random_actions == 0:
            self.initial_random_actions -= 1
            self.state.update_position(bump)
            self.state.last_action = ACTION_SUCK
            self.log("Processing percepts after position randomization")
            return ACTION_SUCK

        ########################
        # START MODIFYING HERE #
        ########################

        self.state.update_position(bump)
        current_pos = (self.state.pos_x, self.state.pos_y)

        if bump:
            wall_x, wall_y = self.get_position_in_direction(self.state.pos_x, self.state.pos_y, self.state.direction)
            if 0 <= wall_x < self.state.world_width and 0 <= wall_y < self.state.world_height:
                self.state.update_world(wall_x, wall_y, AGENT_STATE_WALL)
            self.current_path = []
            self.path_index = 0

        if dirt:
            self.state.update_world(self.state.pos_x, self.state.pos_y, AGENT_STATE_DIRT)
        elif home:
            self.state.update_world(self.state.pos_x, self.state.pos_y, AGENT_STATE_HOME)
        else:
            self.state.update_world(self.state.pos_x, self.state.pos_y, AGENT_STATE_CLEAR)

        self.visited_locations.add(current_pos)

        if dirt:
            self.log("DIRT -> choosing SUCK action!")
            self.current_path = []
            self.path_index = 0
            self.state.last_action = ACTION_SUCK
            return ACTION_SUCK

        if self.current_path and self.path_index < len(self.current_path):
            next_pos = self.current_path[self.path_index]
            if self.is_traversable(next_pos[0], next_pos[1]):
                self.log(f"Following {self.search_mode} path to {next_pos}")
                return self.navigate_toward(next_pos[0], next_pos[1])
            self.current_path = []
            self.path_index = 0

        if not self.task_complete:
            path_to_frontier = self.find_path_to_frontier(current_pos)
            if path_to_frontier and len(path_to_frontier) > 1:
                self.current_path = path_to_frontier[1:]
                self.path_index = 0
                next_pos = self.current_path[self.path_index]
                self.log(f"{self.search_mode} path found to frontier {path_to_frontier[-1]}, path length: {len(path_to_frontier)}")
                return self.navigate_toward(next_pos[0], next_pos[1])

            self.log("All reachable areas explored! Returning home...")
            self.task_complete = True

        if self.task_complete:
            if home:
                self.log("HOME and task complete -> Shutting down!")
                self.log("Search nodes expanded: {}".format(self.search_nodes_expanded))
                self.log("Explored locations: {}".format(len(self.visited_locations)))
                self.log("Performance: {}".format(self.performance))
                self.alive = False
                self.state.last_action = ACTION_NOP
                return ACTION_NOP

            path_home = self.search_path(current_pos, lambda cell: cell == (1, 1), strategy="BFS")
            if path_home and len(path_home) > 1:
                self.current_path = path_home[1:]
                self.path_index = 0
                next_pos = self.current_path[self.path_index]
                self.log(f"Returning home via BFS, path length: {len(path_home)}")
                return self.navigate_toward(next_pos[0], next_pos[1])

            self.log("No path home found -> shutting down!")
            self.log("Search nodes expanded: {}".format(self.search_nodes_expanded))
            self.log("Explored locations: {}".format(len(self.visited_locations)))
            self.log("Performance: {}".format(self.performance))
            self.alive = False
            self.state.last_action = ACTION_NOP
            return ACTION_NOP

        self.log("No unvisited areas found nearby, moving forward")
        self.state.last_action = ACTION_FORWARD
        return ACTION_FORWARD

    def get_position_in_direction(self, x, y, direction):
        """Calculate position one step ahead in given direction"""
        if direction == AGENT_DIRECTION_EAST:
            return x + 1, y
        elif direction == AGENT_DIRECTION_SOUTH:
            return x, y + 1
        elif direction == AGENT_DIRECTION_WEST:
            return x - 1, y
        elif direction == AGENT_DIRECTION_NORTH:
            return x, y - 1
        return x, y

    def is_traversable(self, x, y):
        return 0 <= x < self.state.world_width and 0 <= y < self.state.world_height and self.state.world[x][y] != AGENT_STATE_WALL

    def find_path_to_frontier(self, start_pos):
        """Find a path to the nearest unvisited, non-wall cell using BFS or DFS."""
        return self.search_path(
            start_pos,
            lambda cell: cell not in self.visited_locations and self.state.world[cell[0]][cell[1]] != AGENT_STATE_WALL,
            strategy=self.search_mode,
        )

    def search_path(self, start_pos, goal_predicate, strategy="BFS"):
        """Search for a path using BFS or DFS over the known traversable map."""
        if goal_predicate(start_pos):
            return [start_pos]

        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        visited_search = {start_pos}

        if strategy == "DFS":
            frontier = [(start_pos, [start_pos])]
            while frontier:
                (x, y), path = frontier.pop()
                self.search_nodes_expanded += 1

                for dx, dy in reversed(directions):
                    nx, ny = x + dx, y + dy
                    next_pos = (nx, ny)

                    if not self.is_traversable(nx, ny):
                        continue

                    if next_pos in visited_search:
                        continue

                    next_path = path + [next_pos]
                    if goal_predicate(next_pos):
                        return next_path

                    visited_search.add(next_pos)
                    frontier.append((next_pos, next_path))
        else:
            frontier = deque([(start_pos, [start_pos])])
            while frontier:
                (x, y), path = frontier.popleft()
                self.search_nodes_expanded += 1

                for dx, dy in directions:
                    nx, ny = x + dx, y + dy
                    next_pos = (nx, ny)

                    if not self.is_traversable(nx, ny):
                        continue

                    if next_pos in visited_search:
                        continue

                    next_path = path + [next_pos]
                    if goal_predicate(next_pos):
                        return next_path

                    visited_search.add(next_pos)
                    frontier.append((next_pos, next_path))

        return None

    def navigate_toward(self, target_x, target_y):
        """Navigate one step toward a target position"""
        dx = target_x - self.state.pos_x
        dy = target_y - self.state.pos_y

        desired_direction = None
        if abs(dx) > abs(dy):
            desired_direction = AGENT_DIRECTION_EAST if dx > 0 else AGENT_DIRECTION_WEST
        elif abs(dy) > abs(dx):
            desired_direction = AGENT_DIRECTION_SOUTH if dy > 0 else AGENT_DIRECTION_NORTH
        elif dx != 0:
            desired_direction = AGENT_DIRECTION_EAST if dx > 0 else AGENT_DIRECTION_WEST
        elif dy != 0:
            desired_direction = AGENT_DIRECTION_SOUTH if dy > 0 else AGENT_DIRECTION_NORTH

        if desired_direction is not None and self.state.direction != desired_direction:
            diff = (desired_direction - self.state.direction) % 4
            if diff == 1:
                self.state.direction = (self.state.direction + 1) % 4
                self.state.last_action = ACTION_TURN_RIGHT
                return ACTION_TURN_RIGHT

            self.state.direction = (self.state.direction + 3) % 4
            self.state.last_action = ACTION_TURN_LEFT
            return ACTION_TURN_LEFT

        if desired_direction is not None and self.path_index < len(self.current_path):
            self.path_index += 1
        self.state.last_action = ACTION_FORWARD
        return ACTION_FORWARD