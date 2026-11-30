class_name SkinnedRig
extends RefCounted
const LIBRARY := &"giant"
static func clip_library() -> AnimationLibrary:
	return load("res://assets/giant/giant_clips.glb") as AnimationLibrary
