"""blender -b --factory-startup -P encode.py -- first_folder out.mp4 frames : H.264 from numbered PNGs"""
import bpy,sys,os
folder,out,n,W,H,crf,fps=sys.argv[sys.argv.index("--")+1:]; n=int(n)
s=bpy.context.scene; s.sequence_editor_create(); q=s.sequence_editor
strips=q.strips
st=strips.new_image(name="f",filepath=os.path.join(folder,"0000.png"),channel=1,frame_start=1)
for i in range(1,n): st.elements.append(f"{i:04d}.png")
st.frame_final_duration=n
s.frame_start,s.frame_end=1,n; s.render.fps=int(fps); s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=int(W),int(H),100
s.view_settings.view_transform="Standard"; s.render.use_sequencer=True
im=s.render.image_settings
if hasattr(im,"media_type"): im.media_type="VIDEO"
im.file_format="FFMPEG"
f=s.render.ffmpeg; f.format="MPEG4"; f.codec="H264"; f.constant_rate_factor=crf; f.ffmpeg_preset="BEST"; f.gopsize=150; f.audio_codec="NONE"
s.render.filepath=out; s.render.use_file_extension=False
bpy.ops.render.render(animation=True); print("ENCODED",os.path.getsize(out))
