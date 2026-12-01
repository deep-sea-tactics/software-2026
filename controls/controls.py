import pygame
import keyboard
import numpy as np
try:
    from config import ACTION_TO_DOF, config
except ImportError:
    print("Default config could not be found")


class Controller:
    def __init__(self, joystick: int, config_file=None) -> None:

        self.config_file = config_file
        # Initialize pygame and joystick
        pygame.init()
        pygame.joystick.init()

        self.action_function_map = {}  # Map actions to their corresponding functions

        # Establishes joystick details if available
        joystick_count = pygame.joystick.get_count()
        if joystick_count > 0:
            self.controller = pygame.joystick.Joystick(joystick)
            self.controller.init()
            num_hats = self.controller.get_numhats()
            num_axis = self.controller.get_numaxes()
            num_buttons = self.controller.get_numbuttons()
            print(
                f"Joystick Name: {self.controller.get_name()}, Number of hats: {num_hats}, Number of axes: {num_axis}, Number of buttons: {num_buttons}")
        else:
            print("No joysticks connected. Using keyboard controls.")
            print("Keyboard controls enabled.")
            self.controller = None  # Set controller to None to indicate we're using keyboard controls

    def search(self, config_file, input_key) -> str:
        # Search through the config for the given input type then input key to find the corresponding action
        for action, bindings in config_file.items():
            if input_key in bindings:
                return action
        return None

    def bind(self, action, func) -> None:
        # Binds a function to a specific action
        self.action_function_map.get(action) == func

    def handle_events(self) -> None:

        if keyboard.is_pressed("esc"):
            pygame.quit()
            exit()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()

    # polls for inputs and check if it's connected to a movement action, if yes, change zero to 1 or -1 with respect to its index

    def read_gamepad(self, vec) -> None:
        InvertedAxis = []
        for axis in range(self.controller.get_numaxes()):
            raw = float(self.controller.get_axis(axis))
            if axis in InvertedAxis:
                raw *= -1
            if abs(raw) > 0.1:  # deadzone
                direction = 1 if raw > 0 else -1
                input_key = (axis, direction)
                action = self.search("Controller", input_key)
                if action != None and action in ACTION_TO_DOF:
                    idx, scale = ACTION_TO_DOF.get(action)
                    vec[idx] += raw

        for btn in range(self.controller.get_numbuttons()):
            if self.controller.get_button(btn):
                action = self.search("Controller", btn)
                if action != None and action in ACTION_TO_DOF:
                    idx, scale = ACTION_TO_DOF.get(action)
                    vec[idx] += scale

        for hat in range(self.controller.get_numhats()):
            value = self.controller.get_hat(hat)
            for direction in [(0, 1), (0, -1), (1, 0), (-1, 0)]:  # up, down, right, left
                if value == (0, 0):
                    continue
                elif value == direction:
                    input_key = (hat, direction)
                    action = self.search("Controller", input_key)
                    if action != None and action in ACTION_TO_DOF:
                        idx, scale = ACTION_TO_DOF.get(action)
                        vec[idx] += scale

    def read_keyboard(self, vec: list) -> None:
        for action, bindings in self.config_file["Keyboard"].items():
            for key_name in bindings:
                if key_name and keyboard.is_pressed(key_name):
                    if action in ACTION_TO_DOF:
                        idx, scale = ACTION_TO_DOF[action]
                        vec[idx] += scale

    # this should be the data that gets sent to the rov
    #! SHOULD BE A 1x6 ARRAY TO MULTIPLY WITH THE THRUSTER MATRIX

    def vector(self) -> np.ndarray:
        vec = np.zeros(6)
        if self.controller:
            self.read_gamepad(vec)
        else:
            self.read_keyboard(vec)
        return np.clip(vec, -1.0, 1.0)    # Ensure values are between -1 and 1


if __name__ == "__main__":
    ctrls = Controller(0, config)
    running = True
    clock = pygame.time.Clock()  # Create a clock object to manage the frame rate

    while running:
        ctrls.handle_events()
        vec = ctrls.vector()
        # For testing, print the input vector to see the values being generated when keys are pressed.
        # should show a 6 element 1x6 array
        print(vec)
        clock.tick(10)  # Limit to 30 frames per second
