"""CINE AI procedural 2.5D cartoon renderer for Blender."""
import bpy, json, math, os, sys, shutil, subprocess
def get_args():
    a=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if len(a)<2: raise RuntimeError("Need storyboard.json and output.mp4 after --")
    return a[0],a[1]
def material(name,color):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    if bs: bs.inputs["Base Color"].default_value=(*color,1); bs.inputs["Roughness"].default_value=1
    return m
def ball(name,loc,scale,ma):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(ma)
    for p in o.data.polygons:p.use_smooth=True
    return o
def box(name,loc,scale,ma):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); o.data.materials.append(ma)
    b=o.modifiers.new("Rounded cartoon edges","BEVEL"); b.width=.12; b.segments=3
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL"); return o
def clear():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
def camera(ratio):
    bpy.ops.object.camera_add(location=(0,-17,4.8)); c=bpy.context.object
    c.data.type="ORTHO"; c.data.ortho_scale=12; c.rotation_euler=(math.radians(78),0,0); bpy.context.scene.camera=c
    if ratio=="9:16": x,y=480,854
    elif ratio=="1:1": x,y=640,640
    else:x,y=854,480
    bpy.context.scene.render.resolution_x=x; bpy.context.scene.render.resolution_y=y
def lights():
    bpy.ops.object.light_add(type="AREA",location=(-4,-7,9)); bpy.context.object.data.energy=1300; bpy.context.object.data.size=8
    bpy.ops.object.light_add(type="AREA",location=(5,-4,5)); bpy.context.object.data.energy=450; bpy.context.object.data.size=7
def environment(item,i):
    words=(item.get("title","")+" "+item.get("action","")+" "+item.get("visual_prompt","")).lower()
    bg=(.08,.15,.22); ground=(.15,.34,.35); accent=(.98,.68,.24)
    if any(w in words for w in ("forest","tree","jungle")): bg,ground=(.07,.19,.16),(.15,.39,.22)
    if any(w in words for w in ("night","dark","moon")): bg,ground=(.035,.06,.13),(.10,.13,.23)
    if any(w in words for w in ("desert","sand")): bg,ground=(.88,.60,.32),(.68,.39,.20)
    if any(w in words for w in ("snow","ice","winter")): bg,ground=(.55,.75,.86),(.78,.88,.91)
    if any(w in words for w in ("ocean","sea","beach")): bg,ground=(.12,.40,.62),(.83,.68,.43)
    box("Background",(0,2,3),(18,.25,11),material("Backdrop "+str(i),bg))
    box("Ground",(0,0,-1.45),(18,5,.45),material("Ground "+str(i),ground))
    for j,x in enumerate((-6,-3,0,3,6)):
        ball("Soft illustrated hill",(x,1,-.2+(j%2)*.35),(2.4,.22,1.2),material("Hill %d %d"%(i,j),tuple(min(1,c*1.15) for c in ground)))
    ball("Sun or moon",(4,1,5.2),(.72,.18,.72),material("Accent "+str(i),accent))
    for j,x in enumerate((-5,-1,3)):ball("Cloud",(x,1,4.1+(j%2)*.5),(1.1,.18,.35),material("Cloud %d %d"%(i,j),(.95,.96,.92)))
    return accent
def character(accent):
    skin=material("Warm skin",(.62,.32,.22)); hair=material("Dark hair",(.12,.075,.055)); shirt=material("Bright clothing",accent)
    white=material("Eye white",(.99,.99,.95)); pupil=material("Pupils",(.025,.03,.04))
    body=box("Character body",(0,-.35,.25),(1.5,.55,1.65),shirt)
    head=ball("Character face",(0,-.42,2.0),(.92,.48,1.0),skin)
    ball("Hair",(0,-.40,2.68),(.94,.5,.45),hair)
    for x in (-.32,.32):
        ball("Large expressive eye",(x,-.865,2.12),(.20,.09,.28),white)
        ball("Eye pupil",(x+.035,-.95,2.11),(.085,.045,.15),pupil)
    ball("Smile",(0,-.91,1.72),(.25,.055,.09),pupil)
    arms=[]
    for side in (-1,1):
        a=ball("Animated arm",(side*.95,-.35,.55),(.27,.32,.78),skin); a.rotation_euler[1]=side*-.45; arms.append(a)
    ball("Hair accessory",(-.48,-.43,2.72),(.24,.12,.13),material("Golden accessory",(.99,.72,.12)))
    return body,head,arms
def key_bob(obj,start,end,amount):
    base=obj.location.copy()
    for f,z in ((start,0),(max(start+1,(start+end)//2),amount),(end,0)):
        obj.location=(base.x,base.y,base.z+z); obj.keyframe_insert(data_path="location",frame=f)
def animate(parts,start,end,action):
    body,head,arms=parts; key_bob(body,start,end,.10); key_bob(head,start,end,.08)
    wave=any(w in (action or "").lower() for w in ("wave","hello","goodbye","talk","speak","celebrate","help","rescue","sing"))
    for arm in arms:
        base=arm.rotation_euler.copy()
        for f,a in ((start,base.y),(max(start+1,(start+end)//2),base.y+(1.0 if arm.location.x>0 else -.3) if wave else base.y+.18),(end,base.y)):
            arm.rotation_euler[1]=a; arm.keyframe_insert(data_path="rotation_euler",frame=f)
def add_prop(item):
    words=(item.get("title","")+" "+item.get("action","")).lower()
    if any(w in words for w in ("microphone","microphone","podcast","singer","singing","speech","interview")):
        box("Warm desk",(0,-.1,-.65),(8,1,.25),material("Desk gold",(.95,.68,.35)))
        dark=material("Microphone charcoal",(.045,.06,.075)); silver=material("Microphone silver",(.48,.58,.61))
        ball("Microphone head",(.95,-.8,.75),(.38,.3,.55),dark)
        bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.09,depth=1,location=(.95,-.8,.05)); bpy.context.object.data.materials.append(dark)
        ball("Microphone ring",(.95,-.82,.55),(.40,.32,.09),silver)
def ffmpeg_path():
    exe=shutil.which("ffmpeg")
    if not exe: raise RuntimeError("FFmpeg was not found in PATH. Install FFmpeg and reopen the bridge terminal.")
    return exe
def encode_frames(prefix,frames,path):
    cmd=[ffmpeg_path(),"-y","-framerate","12","-start_number","1","-i",prefix+"%04d.png","-frames:v",str(frames),"-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-movflags","+faststart",path]
    subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
def render_scene(item,index,ratio,path):
    clear(); scene=bpy.context.scene; scene.render.engine="BLENDER_EEVEE"; scene.render.fps=12
    scene.render.resolution_percentage=65; camera(ratio); accent=environment(item,index)
    parts=character(accent); duration=max(2,min(20,int(item.get("duration_seconds",5)))); end=duration*12
    animate(parts,1,end,item.get("action","")); add_prop(item); lights()
    scene.frame_start=1; scene.frame_end=end; scene.frame_set(1)
    scene.render.image_settings.file_format="PNG"
    prefix=os.path.splitext(path)[0]+"_"
    scene.render.filepath=prefix
    bpy.ops.render.render(animation=True)
    encode_frames(prefix,end,path)
    return end
def main():
    inp,out=get_args(); data=json.load(open(inp,encoding="utf-8")); items=data["scenes"]; ratio=data.get("aspect_ratio","16:9")
    folder=os.path.dirname(out); clips=[]; total=len(items)
    for i,item in enumerate(items):
        path=os.path.join(folder,"scene_%02d.mp4"%i); frames=render_scene(item,i,ratio,path); clips.append((path,frames))
        print("CINE_PROGRESS %d"%int((i+1)/total*85),flush=True)
    # Join encoded scene clips using system FFmpeg.
    concat=os.path.join(folder,"clips.txt")
    with open(concat,"w",encoding="utf-8") as f:
        for path,frames in clips:
            f.write("file '%s'\n" % os.path.abspath(path).replace("\\", "/").replace("'", "'\\''"))
    subprocess.run([ffmpeg_path(),"-y","-f","concat","-safe","0","-i",concat,"-c","copy","-movflags","+faststart",out],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    print("CINE_PROGRESS 100",flush=True)
if __name__=="__main__": main()
