class_name RosterModel
extends RefCounted

static func populate(parent: Node3D, entry: Dictionary) -> AnimationPlayer:
	match entry.get("kind","portable"):
		"giant":
			var giant: GiantModel=load("res://scenes/player/giant_model.tscn").instantiate()
			parent.add_child(giant)
			giant.rotation.y = PI
			var record=GameData.get_record(entry.preset).appearance
			if DisplayServer.get_name() != "headless":
				GiantLook.build_materials(giant, giant.index, "auto")
			GiantLook.apply(giant,giant.index,Appearance.to_look(record))
			giant.scale=Vector3.ONE*float(entry.height)/3.6576
			giant.play_idle()
			return giant.get_node("IdlePlayer")
		"person":
			var actor := GameData.get_record(entry.id)
			var height: float = 1.8 if entry.get("mounted",false) else float(entry.height)
			var look:=PersonLook.spec(entry.body,entry.id,actor.get("faction","default"),height,{})
			var person:=PersonModel.acquire(look.role,look.variant)
			parent.add_child(person)
			PersonLook.apply(person.material,look)
			person.scale=Vector3.ONE*float(look.height_scale)
			var player:=person.player()
			player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE
			for piece in look.gear:
				var attach:=BoneAttachment3D.new()
				person.skeleton().add_child(attach)
				attach.bone_name="lowerarm_l" if piece=="shield" else "spine_02" if piece=="quiver" else "hand_r"
				var gear:=MeshInstance3D.new()
				gear.mesh=PersonModel.gear_mesh(piece)
				gear.material_override=PersonModel.gear_material()
				PersonLook.apply(gear.material_override,look)
				attach.add_child(gear)
			if entry.get("mounted",false):
				var mount:=creature(parent,{"family":"horse","variant":"horse_tacked","height":2.12})
				mount.name="MountAnimation"
				person.position.y=1.35
			return player
		"creature":
			return creature(parent,entry)
	var model: Node3D=load(entry.model).instantiate()
	parent.add_child(model)
	return model.find_child("AnimationPlayer",true,false)

static var creature_index:Dictionary
static func creature(parent: Node3D, entry: Dictionary) -> AnimationPlayer:
	if creature_index.is_empty():
		creature_index=JSON.parse_string(FileAccess.get_file_as_string("res://assets/creatures/manifest.json")).index
	var family:String=entry.family
	var info:Dictionary=creature_index[family]
	var variant:String=entry.variant
	var source:Node3D=load("res://assets/creatures/"+family+".glb").instantiate()
	parent.add_child(source)
	var sk:Skeleton3D=source.find_children("*","Skeleton3D",true,false)[0]
	var base:=StandardMaterial3D.new()
	base.albedo_texture=load(info.albedo)
	base.normal_enabled=true
	base.normal_texture=load(info.normal)
	base.roughness_texture=load(info.orm)
	base.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	base.albedo_color=Color(entry.get("palette",{}).get("skin","#ffffff"))
	var family_base:=float(info.get("variants",{}).get(variant,{}).get("game_height_m",2.12 if family=="horse" else .975 if family=="wolf" else entry.height))
	var family_scale:=float(info.get("variants",{}).get(variant,{}).get("game_scale",1.0))
	source.scale=Vector3.ONE*float(entry.height)*family_scale/family_base
	for mi:MeshInstance3D in source.find_children("*","MeshInstance3D",true,false):
		var id:=str(mi.name)
		mi.visible=id==variant or (family=="wolf" and id=="wolf")
		if family in ["stoneback","ogre_king","rootwarden"]:
			mi.visible=not id.ends_with("_far") and not id.begins_with("sap_") and id not in ["boulder","tree","roots"]
		if entry.get("outfit","")!="" and id==str(entry.outfit)+"_gear":mi.visible=true
		mi.material_override=base
		if id.begins_with("plate_") or id.begins_with("bark_") or id in ["club","ram","antlers"]:
			var surface:StandardMaterial3D=base.duplicate()
			var texture_tag:="stone" if id.begins_with("plate_") else "wood" if family=="ogre_king" else "bark"
			var path:="res://assets/creatures/"+family+"_"+texture_tag
			if ResourceLoader.exists(path+"_albedo.png"):
				surface.albedo_texture=load(path+"_albedo.png")
				surface.normal_texture=load(path+"_normal.png")
			mi.material_override=surface
	var animations:AnimationLibrary=load(info.get("clips",info.get("poses","")))
	var library:AnimationLibrary=animations.duplicate(true)
	var player:=AnimationPlayer.new()
	source.add_child(player)
	player.root_node=player.get_path_to(source)
	for clip in library.get_animation_list():
		var animation:=library.get_animation(clip)
		for track in animation.get_track_count():
			var bone:=animation.track_get_path(track).get_concatenated_subnames()
			if bone!="":animation.track_set_path(track,NodePath(str(source.get_path_to(sk))+":"+bone))
	if library.has_animation("stand"):
		library.add_animation("idle",library.get_animation("stand"))
		add_gait(library,"walk","trot_reach_left","trot_reach_right",.85)
		add_gait(library,"run","gallop_extended","gallop_gathered",.55)
	player.add_animation_library("",library)
	return player

static func add_gait(library:AnimationLibrary,id:String,a:String,b:String,period:float)->void:
	var first:=library.get_animation(a)
	var second:=library.get_animation(b)
	var gait:=Animation.new()
	gait.length=period
	gait.loop_mode=Animation.LOOP_LINEAR
	for i in first.get_track_count():
		var path:=first.track_get_path(i)
		var j:=second.find_track(path,first.track_get_type(i))
		if j<0 or first.track_get_key_count(i)==0 or second.track_get_key_count(j)==0:continue
		var t:=gait.add_track(first.track_get_type(i))
		gait.track_set_path(t,path)
		gait.track_insert_key(t,0,first.track_get_key_value(i,0))
		gait.track_insert_key(t,period*.5,second.track_get_key_value(j,0))
		gait.track_insert_key(t,period,first.track_get_key_value(i,0))
	library.add_animation(id,gait)
