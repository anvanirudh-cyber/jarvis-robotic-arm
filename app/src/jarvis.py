class Jarvis:
    def __init__(self, brain):
        self.name = "JARVIS"
        self.version = "0.1"
        self.brain = brain

    def greet(self):
        print(f"Hello! I am {self.name}.")
        print(f"Version {self.version}")
        print("I'm ready to help you.")

    def respond(self, message):
        return self.brain.think(message)