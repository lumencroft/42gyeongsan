import sys

print("=== Inventory System Analysis ===")

inventory: dict[str, int] = {}
for arg in sys.argv[1:]:
    parts = arg.split(":")
    if len(parts) != 2 or not parts[0]:
        print(f"Error - invalid parameter '{arg}'")
        continue
    item, qty_str = parts
    if item in inventory.keys():
        print(f"Redundant item '{item}' - discarding")
        continue
    try:
        qty = int(qty_str)
    except ValueError as e:
        print(f"Quantity error for '{item}': {e}")
        continue
    inventory[item] = qty

print(f"Got inventory: {inventory}")
item_list = list(inventory.keys())
print(f"Item list: {item_list}")

total_qty = sum(inventory.values())
print(f"Total quantity of the {len(item_list)} items: {total_qty}")

for item in item_list:
    if total_qty > 0:
        pct = round((inventory[item] / total_qty) * 100, 1)
    else:
        pct = 0.0
    print(f"Item {item} represents {pct}%")

if len(item_list) > 0:
    most_item = item_list[0]
    least_item = item_list[0]
    for item in item_list:
        if inventory[item] > inventory[most_item]:
            most_item = item
        if inventory[item] < inventory[least_item]:
            least_item = item
    print(
        f"Item most abundant: {most_item} "
        f"with quantity {inventory[most_item]}"
    )
    print(
        f"Item least abundant: {least_item} "
        f"with quantity {inventory[least_item]}"
    )

inventory.update({"magic_item": 1})
print(f"Updated inventory: {inventory}")
