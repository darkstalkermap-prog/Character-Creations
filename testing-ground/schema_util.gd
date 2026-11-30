class_name SchemaUtil
extends RefCounted
static func is_number(value: Variant) -> bool:
	return value is int or value is float
