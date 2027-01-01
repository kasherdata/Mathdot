extends SceneTree
## Ordered, known-value tiny buffer readback control for actual global RD.
## No solver data, no extra readback within the tested solver.
var mutex:Mutex=Mutex.new()
var buffer:RID
var received:Dictionary={}
var errors:int=0
var queued:bool=false
const COUNT:int=8

func expected(i:int)->PackedByteArray:
	return PackedInt32Array([i,101+i,i*i,0x12345678]).to_byte_array()

func mark_error()->void:
	mutex.lock()
	errors+=1
	mutex.unlock()

func got(bytes:PackedByteArray,i:int)->void:
	mutex.lock()
	if received.has(i) or bytes!=expected(i):
		errors+=1
	received[i]=true
	mutex.unlock()

func submit()->void:
	var rd:RenderingDevice=RenderingServer.get_rendering_device()
	if rd==null:
		mark_error()
	else:
		buffer=rd.storage_buffer_create(16,expected(-1))
		if not buffer.is_valid():
			mark_error()
		else:
			for i in range(COUNT):
				if rd.buffer_update(buffer,0,16,expected(i))!=OK:
					mark_error()
				if rd.buffer_get_data_async(buffer,got.bind(i))!=OK:
					mark_error()
	mutex.lock()
	queued=true
	mutex.unlock()

func release_buffer()->void:
	if buffer.is_valid():
		RenderingServer.get_rendering_device().free_rid(buffer)
		buffer=RID()

func _initialize()->void:
	call_deferred("run_control")

func run_control()->void:
	RenderingServer.call_on_render_thread(submit)
	# Deliberately allow several copies to complete before observing them.
	var done:bool=false
	var n:int=0
	for frame in range(120):
		await process_frame
		await RenderingServer.frame_post_draw
		if frame<7:continue
		mutex.lock()
		n=received.size()
		done=queued and n==COUNT
		var bad:int=errors
		mutex.unlock()
		if done or bad>0:break
	mutex.lock()
	var bad_total:int=errors
	n=received.size()
	mutex.unlock()
	RenderingServer.call_on_render_thread(release_buffer)
	print("TAGGED_COPY_CONTROL received=",n," expected=",COUNT," errors=",bad_total," complete=",done)
	quit(0 if done and bad_total==0 else 2)
