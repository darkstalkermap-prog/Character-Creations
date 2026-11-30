extends Node
var records: Dictionary
func _ready() -> void:
	records=JSON.parse_string(FileAccess.get_file_as_string("res://roster_records.json"))
func get_record(id: String) -> Dictionary:
	return records.get(id,{})
func has_record(id: String) -> bool:
	return records.has(id)
func ids_of_type(kind: String) -> Array:
	return records.keys().filter(func(id): return records[id].get("type")==kind)
