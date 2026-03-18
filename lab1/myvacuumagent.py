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
    return  "NORTH" if cdr == AGENT_DIRECTION_NORTH else\
            "EAST"  if cdr == AGENT_DIRECTION_EAST else\
            "SOUTH" if cdr == AGENT_DIRECTION_SOUTH else\
            "WEST" #if dir == AGENT_DIRECTION_WEST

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

            print() # Newline
        print() # Delimiter post-print

"""
Vacuum agent
"""
class MyVacuumAgent(Agent):

    def __init__(self, world_width, world_height, log):
        super().__init__(self.execute)
        self.initial_random_actions = 10
        self.iteration_counter = 10
        self.state = MyAgentState(world_width, world_height)
        self.log = log
        self.visited_locations = set()
        self.dirt_found = []
        self.state_after_random = False
        self.task_complete = False
        
        # BFS pathfinding
        self.current_path = []
        self.path_index = 0

    def move_to_random_start_position(self, bump):
        action = random()

        self.initial_random_actions -= 1
        self.state.update_position(bump)

        if action < 0.1666666:   # 1/6 chance
            self.state.direction = (self.state.direction + 3) % 4
            self.state.last_action = ACTION_TURN_LEFT
            return ACTION_TURN_LEFT
        elif action < 0.3333333: # 1/6 chance
            self.state.direction = (self.state.direction + 1) % 4
            self.state.last_action = ACTION_TURN_RIGHT
            return ACTION_TURN_RIGHT
        else:                    # 4/6 chance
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

        # Update position based on last action
        self.state.update_position(bump)
        
        # Update world state at current position
        current_pos = (self.state.pos_x, self.state.pos_y)
        if dirt:
            self.state.update_world(self.state.pos_x, self.state.pos_y, AGENT_STATE_DIRT)
        elif home:
            self.state.update_world(self.state.pos_x, self.state.pos_y, AGENT_STATE_HOME)
        else:
            self.state.update_world(self.state.pos_x, self.state.pos_y, AGENT_STATE_CLEAR)
        
        # Mark current location as visited
        self.visited_locations.add(current_pos)
        
        # If bump occurred, mark wall ahead
        if bump:
            wall_x, wall_y = self.get_position_in_direction(self.state.pos_x, self.state.pos_y, self.state.direction)
            if 0 <= wall_x < self.state.world_width and 0 <= wall_y < self.state.world_height:
                self.state.update_world(wall_x, wall_y, AGENT_STATE_WALL)
            # Reset path if we hit a wall
            self.current_path = []
            self.path_index = 0
        
        # Priority 1: Clean dirt immediately
        if dirt:
            self.log("DIRT -> choosing SUCK action!")
            self.dirt_found.append(current_pos)
            self.state.last_action = ACTION_SUCK
            return ACTION_SUCK
        
        # Priority 2: Return home if all areas explored
        if not self.task_complete:
            unvisited = self.find_nearest_unvisited_bfs()
            if unvisited is None:
                self.log("All areas explored! Returning home...")
                self.task_complete = True
        
        if self.task_complete:
            if home:
                self.log("HOME and task complete -> Shutting down!")
                return ACTION_NOP
            else:
                # Use BFS to navigate home
                target = (1, 1)
                path = self.bfs_shortest_path(current_pos[0], current_pos[1], target[0], target[1])
                if path and len(path) > 1:
                    self.current_path = path[1:]  # Skip current position
                    self.path_index = 0
        
        # Priority 3: Navigate using BFS
        if self.current_path and self.path_index < len(self.current_path):
            next_pos = self.current_path[self.path_index]
            self.log(f"Following BFS path to {next_pos}")
            return self.navigate_toward(next_pos[0], next_pos[1])
        
        # Priority 4: Find nearest unvisited location using BFS
        target = self.find_nearest_unvisited_bfs()
        if target:
            path = self.bfs_shortest_path(current_pos[0], current_pos[1], target[0], target[1])
            if path and len(path) > 1:
                self.current_path = path[1:]  # Skip current position
                self.path_index = 0
                self.log(f"BFS path found to {target}, path length: {len(self.current_path)}")
                
                # Take first step of the path
                next_pos = self.current_path[self.path_index]
                return self.navigate_toward(next_pos[0], next_pos[1])
        
        # Fallback: random movement if no path found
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
    
    def bfs_shortest_path(self, start_x, start_y, goal_x, goal_y):
        """
        BFS pathfinding algorithm to find shortest path from start to goal.
        Returns list of (x, y) tuples representing the path, or None if unreachable.
        """
        from collections import deque
        
        start = (start_x, start_y)
        goal = (goal_x, goal_y)
        
        # If already at goal
        if start == goal:
            return [start]
        
        # BFS queue: stores (x, y, path)
        queue = deque([(start_x, start_y, [start])])
        visited_bfs = {start}
        
        # Directions: East, South, West, North
        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        
        while queue:
            x, y, path = queue.popleft()
            
            # Explore all 4 adjacent cells
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                
                # Check bounds
                if not (0 <= nx < self.state.world_width and 0 <= ny < self.state.world_height):
                    continue
                
                # Skip if already visited in BFS
                if (nx, ny) in visited_bfs:
                    continue
                
                # Skip if it's a known wall
                if self.state.world[nx][ny] == AGENT_STATE_WALL:
                    continue
                
                # Found goal
                if nx == goal_x and ny == goal_y:
                    return path + [(nx, ny)]
                
                # Add to queue
                visited_bfs.add((nx, ny))
                queue.append((nx, ny, path + [(nx, ny)]))
        
        # No path found
        return None
    
    def find_nearest_unvisited_bfs(self):
        """
        Use BFS to find the nearest unvisited location.
        Returns (x, y) of nearest unvisited cell, or None if all visited.
        """
        from collections import deque
        
        start = (self.state.pos_x, self.state.pos_y)
        queue = deque([start])
        visited_bfs = {start}
        
        # Directions: East, South, West, North
        directions = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        
        while queue:
            x, y = queue.popleft()
            
            # Check all 4 adjacent cells
            for dx, dy in directions:
                nx, ny = x + dx, y + dy
                
                # Check bounds
                if not (0 <= nx < self.state.world_width and 0 <= ny < self.state.world_height):
                    continue
                
                # Skip if already visited in BFS
                if (nx, ny) in visited_bfs:
                    continue
                
                # Skip if it's a known wall
                if self.state.world[nx][ny] == AGENT_STATE_WALL:
                    continue
                
                # Found an unvisited cell!
                if (nx, ny) not in self.visited_locations:
                    self.log(f"BFS found unvisited location at ({nx}, {ny})")
                    return (nx, ny)
                
                # Add to BFS queue to continue searching
                visited_bfs.add((nx, ny))
                queue.append((nx, ny))
        
        # All reachable areas have been visited
        return None
    
    def navigate_toward(self, target_x, target_y):
        """Navigate one step toward a target position"""
        # Calculate desired direction
        dx = target_x - self.state.pos_x
        dy = target_y - self.state.pos_y
        
        desired_direction = None
        # Prioritize larger difference
        if abs(dx) > abs(dy):
            desired_direction = AGENT_DIRECTION_EAST if dx > 0 else AGENT_DIRECTION_WEST
        elif abs(dy) > abs(dx):
            desired_direction = AGENT_DIRECTION_SOUTH if dy > 0 else AGENT_DIRECTION_NORTH
        elif dx != 0:
            desired_direction = AGENT_DIRECTION_EAST if dx > 0 else AGENT_DIRECTION_WEST
        elif dy != 0:
            desired_direction = AGENT_DIRECTION_SOUTH if dy > 0 else AGENT_DIRECTION_NORTH
        
        # Turn toward desired direction if needed
        if desired_direction is not None and self.state.direction != desired_direction:
            # Calculate shortest turn
            diff = (desired_direction - self.state.direction) % 4
            if diff == 1 or diff == -3:  # Turn right
                self.state.direction = (self.state.direction + 1) % 4
                self.state.last_action = ACTION_TURN_RIGHT
                return ACTION_TURN_RIGHT
            else:  # Turn left
                self.state.direction = (self.state.direction + 3) % 4
                self.state.last_action = ACTION_TURN_LEFT
                return ACTION_TURN_LEFT
        
        # Move forward
        if desired_direction is not None:
            self.path_index += 1
        self.state.last_action = ACTION_FORWARD
        return ACTION_FORWARD