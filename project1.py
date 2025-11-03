from pathlib import Path
from station import (
    Station,
    Simulation,
    read_file_contents,
    parse_connections,
    parse_stations,
    validate_file_path,
)

#Can't fully obtain 100% coverage without unittest.mock to mock input function. The input cannot be
#automated and tested without mocking.

def _read_input_file_path() -> Path:
    file_path = input().strip()
    return validate_file_path(file_path)

#Can't achieve full coverage without unittest.mock to mock input function as well as track print output.
#Main flow is tested manually but automated testing needs mocking which is prohibited.

def main():
    try:
        input_file_path = _read_input_file_path()

        lines = read_file_contents(input_file_path)
        stations, num_stations, total_length = parse_stations(lines)

        propagate_start_index = num_stations + 1
        sim_start_idx = parse_connections(lines, stations, propagate_start_index)

        sim = Simulation(stations, lines, sim_start_idx, total_length)
        sim.run()

    except FileNotFoundError:
        print('FILE NOT FOUND')
        return

#lines 35-36 can't be tested because "if __name__ == "__main__" only executes when script is run
# directly, not when imported as a module

if __name__ == "__main__":
    main()
