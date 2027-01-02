import math


def get_player_pos() -> tuple[float, float, float]:
    while True:
        try:
            raw = input("Enter new coordinates as floats in format 'x,y,z': ")
            x, y, z = raw.split(",")
        except ValueError:
            print("Invalid syntax")
            continue
        except (EOFError, KeyboardInterrupt):
            raise SystemExit("\nNo more input")
        coords = []
        valid = True
        for part in (x, y, z):
            cleaned = part.strip()
            try:
                coords.append(float(cleaned))
            except ValueError as e:
                print(f"Error on parameter '{cleaned}': {e}")
                valid = False
                break
        if valid:
            return (coords[0], coords[1], coords[2])


print("=== Game Coordinate System ===")
print("\nGet a first set of coordinates")
pos1 = get_player_pos()
x1, y1, z1 = pos1
print(f"Got a first tuple: {pos1}")
print(f"It includes: X={x1}, Y={y1}, Z={z1}")

dist_center = math.sqrt(x1**2 + y1**2 + z1**2)
print(f"Distance to center: {round(dist_center, 4)}")

print("\nGet a second set of coordinates")
pos2 = get_player_pos()
x2, y2, z2 = pos2
dist_points = math.sqrt((x2 - x1)**2 + (y2 - y1)**2 + (z2 - z1)**2)
print(f"Distance between the 2 sets of coordinates: {round(dist_points, 4)}")
