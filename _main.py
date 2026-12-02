from _recovery_parser import Parse, ParseError
from pprint import pprint
from _model_creator import Graph


if __name__ == "__main__":
    try:
        p = Parse("maps/easy/02_simple_fork.txt")
        p.main_parsing()
        # pprint(p.valid_config["hub"])
        # print("zone:", len(p.valid_config["hub"].keys()))
        # print("connections:", len(p.valid_config["connection"]))
        g = Graph()
        hub_list = g.create_zone(p.valid_config["hub"])
        # print(type(p.valid_config["connection"][0][0]))
        # print(p.valid_config["connection"])
        pprint(g.create_connection(p.valid_config["connection"], hub_list))
    except ParseError as e:
        print(e)
