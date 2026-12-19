import imageio_ffmpeg
import subprocess

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

filter_complex = (
    "[0:v]scale=1920:1080,setsar=1,fps=30,fade=t=in:st=0:d=0.5[b0];"
    "[1:v]scale=1920:1080,setsar=1,fps=30,trim=0:20,setpts=PTS-STARTPTS[b1];"
    "[2:v]scale=1920:1080,setsar=1,fps=30[b2];"
    "[3:v]scale=1920:1080,setsar=1,fps=30,trim=0:10,setpts=PTS-STARTPTS[b3];"
    "[4:v]scale=1920:1080,setsar=1,fps=30[b4];"
    "[5:v]scale=1920:1080,setsar=1,fps=30[b5];"
    "[6:v]scale=1920:1080,setsar=1,fps=30[b6];"
    "[7:v]scale=1920:1080,setsar=1,fps=30[b7];"
    "[8:v]scale=1920:1080,setsar=1,fps=30[b8];"
    "[9:v]scale=1920:1080,setsar=1,fps=30[b9];"
    "[10:v]scale=1920:1080,setsar=1,fps=30,fade=t=out:st=18.5:d=0.6[b10];"
    "[b0][b1][b2][b3][b4][b5][b6][b7][b8][b9][b10]concat=n=11:v=1:a=0[base];"
    "[11:v]scale=220:124,setsar=1,fps=30,pad=224:128:2:2:color=0x2563EB[pip];"
    "[base][pip]overlay=x=W-w-28:y=H-h-92:enable='between(t,0,15)+between(t,35,57)+between(t,79,140.12)'[o1];"
    "[o1][pip]overlay=x=28:y=H-h-92:enable='between(t,15,35)'[o2];"
    "[o2][pip]overlay=x=W-w-28:y=28:enable='between(t,57,79)'[o3];"
    "[o3]ass=demo/subtitles.ass[vout]"
)

cmd = [
    ffmpeg, "-y",
    "-loop", "1", "-t", "15", "-i", r"demo\captures\dashboard.png",
    "-stream_loop", "-1", "-t", "20", "-i", r"D:\NAZAR-DATA\videos\video95.MOV",
    "-loop", "1", "-t", "12", "-i", r"demo\captures\monitoring.png",
    "-stream_loop", "-1", "-t", "10", "-i", r"D:\NAZAR-DATA\eval_video_samples\m108_combined_validation\video95_combined_annotated.mp4",
    "-loop", "1", "-t", "22", "-i", r"demo\captures\events.png",
    "-loop", "1", "-t", "5", "-i", r"demo\captures\dashboard.png",
    "-loop", "1", "-t", "5", "-i", r"demo\captures\monitoring.png",
    "-loop", "1", "-t", "6", "-i", r"demo\captures\events.png",
    "-loop", "1", "-t", "6", "-i", r"demo\captures\analytics.png",
    "-loop", "1", "-t", "20", "-i", r"demo\captures\analytics.png",
    "-loop", "1", "-t", "19.12", "-i", r"demo\captures\dashboard.png",
    "-i", r"demo\20261219_165100.mp4",
    "-filter_complex", filter_complex,
    "-map", "[vout]",
    "-map", "11:a",
    "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k",
    "-shortest",
    r"demo\NAZAR_FINAL_HACKATHON_DEMO.mp4",
]
subprocess.run(cmd, check=True)
print("rendered_compact_pip_only")
