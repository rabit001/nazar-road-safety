import subprocess

FFMPEG = r"C:\Users\rabit.mansuri\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin\ffmpeg.exe"

FACECAM_EXACT = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\video-tools\work\facecam_cfr_exact.mp4"
TRAFFIC_RAW = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\demo\openfilm_project\media\video95.MOV"
TRAFFIC_AI = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\demo\openfilm_project\media\video95_annotated.mp4"
UI_VIDEO = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\video-tools\work\ui_video\page@79c8d4b268aa7d41d415f947da97bd98.webm"
OV_DIR = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\video-tools\work\overlays"
SUBTITLES = r"c:/Users/rabit.mansuri/NAZAR/ai-engine/demo/subtitles.ass"
VIDEO_ONLY = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\video-tools\work\video_only.mp4"
OUTPUT_VIDEO = r"c:\Users\rabit.mansuri\NAZAR\ai-engine\demo\NAZAR_CINEMATIC_FINAL_DEMO.mp4"

def main():
    sub_escaped = SUBTITLES.replace(":", "\\:")

    # Continuous base layer [0:v] from facecam_cfr_exact.mp4 (NEVER trimmed or concatenated!)
    # Overlays are timestamped cleanly onto [0:v] in video-only Pass 1 (no audio filter stalling!)
    filter_v = (
        "[0:v]split=2[base][pip_src];"
        "[pip_src]scale=352:198,pad=360:206:4:4:color=0x1E3A8A[pip];"

        # S2 (14.50 -> 37.00, 22.50s): Real Indian traffic
        "[1:v]fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=start=0:end=22.50,setpts=PTS-STARTPTS+14.50/TB[s2_raw];"
        "[s2_raw][4:v]overlay=0:0[s2];"

        # S3 (37.00 -> 74.00, 37.00s): Real NAZAR AI processed traffic
        "[2:v]fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=start=0:end=37.00,setpts=PTS-STARTPTS+37.00/TB[s3_raw];"
        "[s3_raw][5:v]overlay=0:0[s3];"

        # S4 (74.00 -> 101.50, 27.50s): Live White & Simple NAZAR Web Dashboard
        "[3:v]setpts=0.4978*PTS,fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,"
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=start=0:end=27.50,setpts=PTS-STARTPTS+74.00/TB[s4_raw];"
        "[s4_raw][6:v]overlay=0:0[s4];"

        # Composite onto continuous [base]
        "[base][s2]overlay=0:0:enable='between(t,14.50,37.00)':eof_action=pass[bg2];"
        "[bg2][s3]overlay=0:0:enable='between(t,37.00,74.00)':eof_action=pass[bg3];"
        "[bg3][s4]overlay=0:0:enable='between(t,74.00,101.50)':eof_action=pass[bg4];"
        "[bg4][pip]overlay=x=W-w-36:y=H-h-115:enable='between(t,14.50,101.50)'[with_pip];"
        "[with_pip][7:v]overlay=0:0:enable='between(t,101.80,138.80)',"
        "fade=t=in:st=0:d=0.35,"
        "drawbox=x=0:y=1075:w=1920:h=5:color=0x1E3A8A@0.85:t=fill,"
        f"subtitles='{sub_escaped}',"
        "fade=t=out:st=138.80:d=1.30[vout]"
    )

    cmd_v = [
        FFMPEG, "-y",
        "-i", FACECAM_EXACT,
        "-stream_loop", "-1", "-i", TRAFFIC_RAW,
        "-stream_loop", "-1", "-i", TRAFFIC_AI,
        "-i", UI_VIDEO,
        "-i", f"{OV_DIR}\\ov_s2.png",
        "-i", f"{OV_DIR}\\ov_s3.png",
        "-i", f"{OV_DIR}\\ov_s4.png",
        "-i", f"{OV_DIR}\\ov_s5.png",
        "-filter_complex", filter_v,
        "-map", "[vout]",
        "-an",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        VIDEO_ONLY,
    ]
    print("Pass 1: Rendering drift-free video_only.mp4...")
    subprocess.run(cmd_v, check=True)

    # Pass 2: Mux video_only.mp4 with facecam_cfr_exact.mp4's EXACT locked audio + subtle BGM (NO itsoffset!)
    filter_a = (
        "aevalsrc=0.12*sin(2*PI*130.81*t)+0.09*sin(2*PI*196.00*t)+0.07*sin(2*PI*329.63*t):s=48000:d=140.12,"
        "lowpass=f=380,afade=t=in:st=0:d=2.0,afade=t=out:st=137.0:d=3.12,volume=0.07[bgm];"
        "[1:a]volume=1.0[voice];"
        "[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2,aresample=48000[aout]"
    )
    cmd_mux = [
        FFMPEG, "-y",
        "-i", VIDEO_ONLY,
        "-i", FACECAM_EXACT,
        "-filter_complex", filter_a,
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        OUTPUT_VIDEO,
    ]
    print("Pass 2: Muxing exact video + locked audio...")
    subprocess.run(cmd_mux, check=True)
    print("Done:", OUTPUT_VIDEO)

if __name__ == "__main__":
    main()
