from _recovery_parser import Parse, ParseError
from pprint import pprint

if __name__ == "__main__":    
    try:
        p = Parse("maps/easy/01_linear_path.txt")
        p.main_parsing()
        # for key in p.valid_config["hub"]:
        #     print(key, p.valid_config["hub"][key]["metadata"])
        pprint(p.valid_config)
    except ParseError as e:
        print(e)
