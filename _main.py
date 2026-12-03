from _recovery_parser import Parse, ParseError
# from pprint import pprint
from _model_creator import Graph


def is_connected(graph, source, destination):
    return destination in graph.get(source, {})


def dijkstra(graph: dict, start: str, goal: str):
    # Récupère tous les nœuds : clés + voisins
    nodes = set(graph)
    for neighbors in graph.values():
        nodes.update(neighbors)

    dist = {zone: float("inf") for zone in nodes}
    dist[start] = 0
    prev = {}
    visited: set = set()

    while len(visited) < len(nodes):
        current = None
        min_dist = float("inf")

        for zone in dist:
            if zone not in visited and dist[zone] < min_dist:
                min_dist = dist[zone]
                current = zone

        if current is None or current == goal:
            break

        for neighbor, weight in graph.get(current, {}).items():  # .get() car goal n'est pas une clé
            if neighbor in visited:
                continue
            new_dist = dist[current] + weight
            if new_dist < dist[neighbor]:
                dist[neighbor] = new_dist
                prev[neighbor] = current

        visited.add(current)

    if dist[goal] == float("inf"):
        return None, float("inf")

    path = []
    current = goal
    while current != start:
        path.append(current)
        current = prev[current]
    path.append(start)
    path.reverse()

    return path, dist[goal]


if __name__ == "__main__":
    try:
        p = Parse("maps/easy/01_linear_path.txt")
        p.main_parsing()
        # pprint(p.valid_config["hub"])
        # print("zone:", len(p.valid_config["hub"].keys()))
        # print("connections:", len(p.valid_config["connection"]))
        g = Graph()
        hub_list = g.create_zone(p.valid_config["hub"])
        # print(type(p.valid_config["connection"][0][0]))
        # print(p.valid_config["connection"])
        graph = g.create_connection(p.valid_config["connection"], hub_list)
        # print(graph)
        # neighbor = graph["start"]
        # print(neighbor)
        # for neighbor, weight in graph["start"].items():
        #     print(neighbor, weight)
        # print(is_connected(graph, "waypoint1", "waypoint2"))
        path, dist = dijkstra(graph, "start", "goal")
        print(path, dist)
    except ParseError as e:
        print(e)
