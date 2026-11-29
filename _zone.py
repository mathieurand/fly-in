class Zone():
    def __init__(self, name, x: int, y: int):
        self.name = name
        self.x = x
        self.y = y
        self.metadata = {
            'zone': 'normal',
            'color': None,
            'max_drones': 1
            }
