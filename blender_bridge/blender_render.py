"""CINE AI: consistent flat 2D space-cartoon renderer with narration audio."""
import bpy, json, math, os, sys, shutil, subprocess, random, textwrap

def get_args():
    a=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if len(a)<2: raise RuntimeError("Need storyboard.json and output.mp4 after --")
    return a[0],a[1]

def mat(name,color,emission=True):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    nodes=m.node_tree.nodes; nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial"); shader=nodes.new("ShaderNodeEmission")
    shader.inputs["Color"].default_value=(*color,1); shader.inputs["Strength"].default_value=1
    m.node_tree.links.new(shader.outputs[0],out.inputs["Surface"])
    return m

def sphere(name,loc,scale,ma):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(ma)
    for p in o.data.polygons:p.use_smooth=True
    return o

def rounded_box(name,loc,scale,ma,bevel=.18):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object
    o.name=name; o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(ma)
    if bevel:
        b=o.modifiers.new("Soft cartoon corners","BEVEL"); b.width=bevel; b.segments=4
        o.modifiers.new("Clean normals","WEIGHTED_NORMAL")
    return o

def clear():
    bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)

def camera(ratio):
    bpy.ops.object.camera_add(location=(0,-24,4.4)); c=bpy.context.object
    c.data.type="ORTHO"; c.data.ortho_scale=12
    c.rotation_euler=(math.radians(90),0,0); bpy.context.scene.camera=c
    if ratio=="9:16": x,y=540,960
    elif ratio=="1:1": x,y=720,720
    else: x,y=960,540
    s=bpy.context.scene; s.render.resolution_x=x; s.render.resolution_y=y

def ffmpeg_path():
    exe=shutil.which("ffmpeg")
    if not exe: raise RuntimeError("FFmpeg was not found in PATH.")
    return exe

def space_background(item,index):
    words=(" ".join(str(item.get(k,"")) for k in ("title","action","visual_prompt","background"))).lower()
    space=any(w in words for w in ("space","universe","planet","solar system","galaxy","star","cosmos","moon","mars","earth","black hole","nebula"))
    if space:
        bg=mat("Deep space navy",(.018,.035,.13)); rounded_box("Infinite space",(0,3,3),(22,.3,13),bg,0)
        star=mat("Star white",(.9,.94,1)); blue=mat("Star blue",(.3,.62,1)); gold=mat("Star gold",(1,.77,.34))
        random.seed(index+88)
        for n in range(75):
            x=random.uniform(-8,8); z=random.uniform(-1.5,9)
            sphere("Tiny star",(x,1.8,z),(random.uniform(.018,.045),.025,random.uniform(.018,.045)),random.choice((star,blue,gold)))
        # A softly coloured nebula cloud in the distance.
        nebula=mat("Nebula violet",(.12,.08,.30))
        for n in range(7):
            sphere("Nebula haze",(-5+n*1.45,2.2,6.8+(n%3)*.35),(1.6,.06,.65),nebula)
        # Planets vary by scene topic, but the recurring mascot remains unchanged.
        planet_specs=[
          ("Earth",(.10,.36,.88),(.95,.95,.95)),
          ("Mars",(.82,.22,.12),(.68,.29,.18)),
          ("Saturn",(.91,.68,.35),(.72,.55,.32)),
          ("Jupiter",(.78,.54,.35),(.56,.32,.22)),
          ("Moon",(.68,.72,.78),(.45,.49,.55)),
          ("Neptune",(.10,.24,.72),(.12,.24,.62))]
        chosen=0
        for key,val in (("mars",1),("saturn",2),("jupiter",3),("moon",4),("neptune",5)):
            if key in words: chosen=val; break
        name,col,band=planet_specs[chosen]
        planetmat=mat(name+" surface",col)
        planet=sphere(name+" planet",(4.3,0,4.2),(1.55,1.55,1.55),planetmat)
        if name=="Saturn":
            ringmat=mat("Saturn rings",(.92,.72,.45))
            bpy.ops.mesh.primitive_torus_add(major_radius=2.25,minor_radius=.10,major_segments=64,minor_segments=8,location=(4.3,-.05,4.2),rotation=(math.radians(78),0,0))
            bpy.context.object.name="Saturn rings"; bpy.context.object.data.materials.append(ringmat)
        # Orbital path and small moons.
        orbitmat=mat("Orbit line",(.22,.36,.62))
        bpy.ops.mesh.primitive_torus_add(major_radius=2.65,minor_radius=.018,major_segments=80,minor_segments=6,location=(4.3,.25,4.2),rotation=(math.radians(78),0,0))
        bpy.context.object.name="Planet orbit"; bpy.context.object.data.materials.append(orbitmat)
        return "space"
    # Non-space stories retain a simple colourful illustrated backdrop.
    bg=mat("Story background",(.20,.48,.72)); ground=mat("Story ground",(.18,.55,.34))
    rounded_box("Illustrated sky",(0,3,3),(22,.3,13),bg,0)
    rounded_box("Ground",(0,1,-1.4),(22,2,.55),ground,0)
    sun=mat("Sun", (1,.78,.28)); sphere("Sun",(4,1,7),(.7,.2,.7),sun)
    return "story"

def create_mascot():
    # One original mascot: same teal hoodie, warm face, dark swept hair and large eyes in every scene.
    skin=mat("Mascot warm peach skin",(.98,.66,.48)); hair=mat("Mascot dark brown hair",(.12,.065,.045))
    hoodie=mat("Mascot signature teal hoodie",(.12,.72,.68)); hoodshadow=mat("Hoodie shadow",(.06,.42,.43))
    white=mat("Eye whites",(1,.99,.94)); iris=mat("Deep brown eyes",(.12,.07,.05))
    mouth=mat("Mouth",(.32,.08,.08)); shoe=mat("Shoes",(.12,.15,.23)); accent=mat("Hoodie badge",(1,.78,.24))
    parts={}
    parts["torso"]=rounded_box("Mascot teal hoodie",(0,-.25,1.55),(1.15,.48,1.45),hoodie,.32)
    parts["hood"]=sphere("Hood behind head",(0,-.02,2.45),(.84,.36,.78),hoodshadow)
    parts["head"]=sphere("Mascot face",(0,-.43,2.52),(.77,.40,.82),skin)
    parts["hair"]=sphere("Swept dark hair",(-.12,-.47,3.08),(.78,.34,.38),hair)
    # Fringe locks
    for i,x in enumerate((-.48,-.18,.12,.4)):
        sphere("Hair fringe "+str(i),(x,-.73,2.98-(i%2)*.08),(.22,.08,.25),hair)
    for x in (-.27,.27):
        sphere("Eye white",(x,-.81,2.60),(.17,.075,.22),white)
        sphere("Eye pupil",(x+.025,-.88,2.58),(.075,.045,.12),iris)
        sphere("Eye sparkle",(x+.05,-.925,2.64),(.027,.018,.035),white)
    # smile as a small curved-looking dark oval
    parts["mouth"]=sphere("Animated speaking mouth",(0,-.835,2.25),(.19,.035,.065),mouth)
    sphere("Hoodie badge",(-.34,-.51,1.75),(.12,.04,.12),accent)
    parts["left_arm"]=sphere("Mascot left sleeve",(-.78,-.25,1.68),(.25,.27,.68),hoodie)
    parts["right_arm"]=sphere("Mascot right sleeve",(.78,-.25,1.68),(.25,.27,.68),hoodie)
    parts["left_hand"]=sphere("Mascot left hand",(-.83,-.42,1.05),(.19,.17,.19),skin)
    parts["right_hand"]=sphere("Mascot right hand",(.83,-.42,1.05),(.19,.17,.19),skin)
    parts["left_leg"]=rounded_box("Mascot left leg",(-.30,-.18,.55),(.31,.35,.75),hoodie,.14)
    parts["right_leg"]=rounded_box("Mascot right leg",(.30,-.18,.55),(.31,.35,.75),hoodie,.14)
    parts["left_shoe"]=sphere("Mascot left sneaker",(-.34,-.40,.16),(.34,.40,.17),shoe)
    parts["right_shoe"]=sphere("Mascot right sneaker",(.34,-.40,.16),(.34,.40,.17),shoe)
    return parts

def add_explainer_props(item,index):
    words=(" ".join(str(item.get(k,"")) for k in ("title","action","visual_prompt","narration"))).lower()
    # Floating infographic objects make the explainer actions legible.
    yellow=mat("Infographic yellow",(1,.76,.20)); blue=mat("Infographic blue",(.18,.55,.96))
    white=mat("Infographic white",(.93,.96,1)); coral=mat("Infographic coral",(.98,.34,.25))
    if any(w in words for w in ("sun","solar system","orbit","planet","universe","galaxy","earth","mars","jupiter","saturn","star","cosmos")):
        # A small solar-system diagram appears beside the mascot.
        for i,(x,z,r,c) in enumerate(((-4.4,4.9,.48,yellow),(-3.0,4.9,.27,blue),(-1.9,4.9,.19,coral))):
            sphere("Animated lesson planet "+str(i),(x,.0,z),(r,r,r),c)
        line=mat("Orbit infographic",(.35,.55,.82))
        bpy.ops.mesh.primitive_torus_add(major_radius=1.55,minor_radius=.025,major_segments=64,minor_segments=6,location=(-3.1,.2,4.9),rotation=(math.radians(78),0,0))
        bpy.context.object.name="Solar system orbit diagram"; bpy.context.object.data.materials.append(line)
        # Starburst / sparkle markers
        for x,z in ((-5.1,6.4),(-2.0,6.3),(1.4,6.9)):
            sphere("Sparkle",(x,.0,z),(.10,.07,.10),yellow)
    if any(w in words for w in ("black hole","gravity","gravity")):
        dark=mat("Black hole",(.008,.008,.025)); ring=mat("Accretion ring",(1,.32,.12))
        sphere("Black hole",(3.6,-.1,3.8),(1.0,.4,1.0),dark)
        bpy.ops.mesh.primitive_torus_add(major_radius=1.55,minor_radius=.13,major_segments=64,minor_segments=8,location=(3.6,-.3,3.8),rotation=(math.radians(78),0,0))
        bpy.context.object.name="Black hole glowing ring"; bpy.context.object.data.materials.append(ring)
    if any(w in words for w in ("big bang","expansion","expanding")):
        for i in range(12):
            angle=i*math.tau/12
            sphere("Expansion particle",(3.2+math.cos(angle)*1.5,.1,3.9+math.sin(angle)*1.5),(.10,.08,.10),random.choice((yellow,blue,coral,white)))

def animate_mascot(parts,start,end,action,index,has_narration=False):
    action=(action or "").lower()
    # Continuous gentle idle + scene-specific point, walk, jump or discovery gestures.
    for obj in parts.values():
        base=obj.location.copy()
        for frame,offset in ((start,0),(max(start+1,(start+end)//2),.12),(end,0)):
            obj.location=(base.x,base.y,base.z+offset)
            obj.keyframe_insert(data_path="location",frame=frame)
    gesture="point" if any(w in action for w in ("point","show","explain","demonstrat","look at","introduc")) else "wave" if any(w in action for w in ("wave","greet","hello","welcome")) else "jump" if any(w in action for w in ("jump","celebrat","excited","discover","surprise")) else "walk" if any(w in action for w in ("walk","travel","explor","journey","move","fly")) else "talk"
    arm=parts["right_arm"]
    base=arm.rotation_euler.copy()
    target={"point":-.9,"wave":-.65,"jump":-.45,"walk":.55,"talk":-.22}[gesture]
    for frame,angle in ((start,base.y),(max(start+1,(start+end)//2),target),(end,base.y)):
        arm.rotation_euler[1]=angle; arm.keyframe_insert(data_path="rotation_euler",frame=frame)
    if gesture=="walk":
        for key in ("left_leg","right_leg"):
            obj=parts[key]; base=obj.rotation_euler.copy()
            sign=-1 if "left" in key else 1
            for frame,angle in ((start,0),(max(start+1,(start+end)//2),sign*.35),(end,0)):
                obj.rotation_euler[1]=angle; obj.keyframe_insert(data_path="rotation_euler",frame=frame)
    if gesture=="jump":
        obj=parts["torso"]; base=obj.location.copy()
        for frame,z in ((start,0),(max(start+1,(start+end)//2),.65),(end,0)):
            obj.location=(base.x,base.y,base.z+z); obj.keyframe_insert(data_path="location",frame=frame)
    if has_narration and "mouth" in parts:
        mouth=parts["mouth"]; base=mouth.scale.copy()
        for frame in range(start,end+1,6):
            mouth.scale=(base.x,base.y,base.z*(2.0 if (frame//6)%2 else .55))
            mouth.keyframe_insert(data_path="scale",frame=frame)
        mouth.scale=base; mouth.keyframe_insert(data_path="scale",frame=end)

def render_scene(item,index,ratio,path):
    clear(); scene=bpy.context.scene; scene.render.engine="BLENDER_EEVEE"; scene.render.fps=12
    scene.render.resolution_percentage=60; camera(ratio)
    space_background(item,index)
    parts=create_mascot(); add_explainer_props(item,index)
    duration=max(2,min(20,int(item.get("duration_seconds",5)))); end=duration*12
    animate_mascot(parts,1,end,item.get("action",""),index,bool(item.get("narration") or item.get("dialogue")))
    scene.frame_start=1; scene.frame_end=end; scene.frame_set(1)
    scene.render.image_settings.file_format="PNG"; scene.render.image_settings.color_mode="RGB"
    prefix=os.path.splitext(path)[0]+"_"; scene.render.filepath=prefix
    bpy.ops.render.render(animation=True)
    cmd=[ffmpeg_path(),"-y","-framerate","12","-start_number","1","-i",prefix+"%04d.png","-frames:v",str(end),"-vf","pad=ceil(iw/2)*2:ceil(ih/2)*2","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-movflags","+faststart",path]
    subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    return end

def make_narration_wav(items,folder,language):
    lines=[str(s.get("narration") or s.get("dialogue") or "").strip() for s in items]
    lines=[x for x in lines if x]
    if not lines:return None
    script=os.path.join(folder,"make_narration.ps1"); wav=os.path.join(folder,"narration.wav")
    # PowerShell's built-in Windows Speech API: no paid service or cloud request.
    payload=json.dumps(lines,ensure_ascii=False)
    import base64
    encoded=base64.b64encode(payload.encode("utf-8")).decode("ascii")
    lang="hi" if "hindi" in str(language).lower() or "hinglish" in str(language).lower() else "en"
    ps=r'''
Add-Type -AssemblyName System.Speech
$bytes=[Convert]::FromBase64String("__DATA__")
$json=[Text.Encoding]::UTF8.GetString($bytes)
$lines=ConvertFrom-Json -InputObject $json
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  $voices=$s.GetInstalledVoices() | ForEach-Object {$_.VoiceInfo}
  $wanted="__LANG__"
  $match=$voices | Where-Object { $_.Culture.Name -like "$wanted*" } | Select-Object -First 1
  if($match){$s.SelectVoice($match.Name)}
  $s.Rate=0; $s.Volume=100
  $s.SetOutputToWaveFile("__WAV__")
  foreach($line in $lines){ if($line -and $line.Trim()){ $s.Speak($line); Start-Sleep -Milliseconds 350 } }
} finally { $s.Dispose() }
'''
    ps=ps.replace("__DATA__",encoded).replace("__LANG__",lang).replace("__WAV__",wav.replace("\\","/"))
    with open(script,"w",encoding="utf-8-sig") as f:f.write(ps)
    try:
        subprocess.run(["powershell","-NoProfile","-ExecutionPolicy","Bypass","-File",script],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900)
        return wav if os.path.isfile(wav) and os.path.getsize(wav)>1000 else None
    except Exception as e:
        print("CINE_NARRATION_WARNING "+str(e),flush=True); return None

def main():
    inp,out=get_args(); data=json.load(open(inp,encoding="utf-8")); items=data["scenes"]; ratio=data.get("aspect_ratio","16:9")
    folder=os.path.dirname(out); clips=[]; total=len(items)
    for i,item in enumerate(items):
        path=os.path.join(folder,"scene_%02d.mp4"%i); frames=render_scene(item,i,ratio,path); clips.append(path)
        print("CINE_PROGRESS %d"%int((i+1)/total*78),flush=True)
    concat=os.path.join(folder,"clips.txt")
    with open(concat,"w",encoding="utf-8") as f:
        for path in clips:f.write("file '%s'\n"%os.path.abspath(path).replace("\\","/").replace("'","'\\''"))
    silent=os.path.join(folder,"silent.mp4")
    subprocess.run([ffmpeg_path(),"-y","-f","concat","-safe","0","-i",concat,"-c","copy","-movflags","+faststart",silent],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    print("CINE_PROGRESS 84",flush=True)
    wav=make_narration_wav(items,folder,data.get("language","English"))
    if wav:
        subprocess.run([ffmpeg_path(),"-y","-i",silent,"-i",wav,"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","128k","-t",str(sum(max(2,min(20,int(s.get("duration_seconds",5)))) for s in items)),"-movflags","+faststart",out],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        print("CINE_NARRATION_INCLUDED Windows system voice",flush=True)
    else:
        shutil.copyfile(silent,out)
        print("CINE_NARRATION_WARNING No Windows speech voice was available; exported video is silent.",flush=True)
    print("CINE_PROGRESS 100",flush=True)

if __name__=="__main__":main()
