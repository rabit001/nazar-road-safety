import os
import glob
import subprocess
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RAW_CFR = r"C:\Users\rabit.mansuri\.gemini\antigravity\brain\d18d7181-4feb-4dfe-b1e0-906cc0133acc\scratch\render_work\raw_cfr_fixed.mp4"
TRAFFIC_VIDEO = r"C:\Users\rabit.mansuri\NAZAR\ai-engine\data\uploads\job_d63b3045fab3.mov"
DETECTED_RAW = r"C:\Users\rabit.mansuri\.gemini\antigravity\brain\d18d7181-4feb-4dfe-b1e0-906cc0133acc\scratch\render_work\nazar_detected_raw.mp4"
UI_RECORDINGS_DIR = r"C:\Users\rabit.mansuri\.gemini\antigravity\brain\d18d7181-4feb-4dfe-b1e0-906cc0133acc\scratch\ui_recordings"
WORK_DIR = r"C:\Users\rabit.mansuri\.gemini\antigravity\brain\d18d7181-4feb-4dfe-b1e0-906cc0133acc\scratch\render_work"
OUTPUT_MP4 = r"C:\Users\rabit.mansuri\NAZAR\ai-engine\demo\NAZAR_CLAUDE_FINAL_DEMO.mp4"

os.makedirs(WORK_DIR, exist_ok=True)
os.makedirs(os.path.dirname(OUTPUT_MP4), exist_ok=True)

NAVY = (15, 23, 42)
BLUE = (37, 99, 235)
WHITE = (255, 255, 255)
LIGHT_GREY = (241, 245, 249)
SLATE = (71, 85, 105)


def get_font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf" if not bold else r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arial.ttf" if not bold else r"C:\Windows\Fonts\arialbd.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def create_title_card(filename, title, subtitle, tag):
    img = Image.new("RGB", (1920, 1080), WHITE)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1920, 12], fill=BLUE)
    draw.rectangle([0, 1068, 1920, 1080], fill=NAVY)

    f_tag = get_font(28, bold=True)
    f_title = get_font(96, bold=True)
    f_sub = get_font(40, bold=False)

    tw = draw.textlength(tag, font=f_tag)
    px, py = (1920 - tw) / 2, 360
    draw.rounded_rectangle([px - 28, py - 12, px + tw + 28, py + 44], radius=24, fill=LIGHT_GREY, outline=BLUE, width=2)
    draw.text((px, py), tag, font=f_tag, fill=BLUE)

    ttw = draw.textlength(title, font=f_title)
    draw.text(((1920 - ttw) / 2, 440), title, font=f_title, fill=NAVY)

    stw = draw.textlength(subtitle, font=f_sub)
    draw.text(((1920 - stw) / 2, 575), subtitle, font=f_sub, fill=SLATE)

    path = os.path.join(WORK_DIR, filename)
    img.save(path)
    return path


def create_lower_third(filename, name, role):
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_name = get_font(34, bold=True)
    f_role = get_font(24, bold=False)

    box_x, box_y, box_w, box_h = 80, 845, 580, 104
    draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h], radius=12, fill=(255, 255, 255, 240), outline=BLUE, width=3)
    draw.rectangle([box_x, box_y, box_x + 10, box_y + box_h], fill=BLUE)
    draw.text((box_x + 28, box_y + 16), name, font=f_name, fill=NAVY)
    draw.text((box_x + 28, box_y + 58), role, font=f_role, fill=SLATE)

    path = os.path.join(WORK_DIR, filename)
    img.save(path)
    return path


def create_section_badge(filename, step_tag, title):
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_step = get_font(20, bold=True)
    f_title = get_font(24, bold=True)

    sw = draw.textlength(step_tag, font=f_step)
    tw = draw.textlength(title, font=f_title)
    total_w = int(sw + tw + 74)
    x, y, h = 44, 36, 54

    draw.rounded_rectangle([x, y, x + total_w, y + h], radius=10, fill=(255, 255, 255, 242), outline=BLUE, width=2)
    draw.rounded_rectangle([x + 6, y + 6, x + int(sw) + 28, y + h - 6], radius=6, fill=BLUE)
    draw.text((x + 17, y + 13), step_tag, font=f_step, fill=WHITE)
    draw.text((x + int(sw) + 42, y + 12), title, font=f_title, fill=NAVY)

    path = os.path.join(WORK_DIR, filename)
    img.save(path)
    return path


def run(cmd):
    print("RUN:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def write_subtitles(ass_path, intro_offset=2.5):
    raw_lines = [
        (0.50, 8.50, "Hello everyone, my name is Rabit Mansuri, CSE student specializing in AI & Machine Learning."),
        (8.50, 14.80, "Today I am presenting NAZAR, developed for Road Safety Hackathon 2027."),
        (14.80, 24.50, "Road safety is a major challenge in India—pedestrians, buses, cars, and other vehicles share the same roads."),
        (24.50, 34.50, "Bus stops and busy crossings become risky when many people and vehicles move together."),
        (34.50, 40.00, "To help address this, I developed NAZAR, an AI road-safety monitoring system."),
        (40.00, 49.00, "NAZAR uses traffic video to detect road users such as cars, buses, bikes, and pedestrians."),
        (49.00, 57.50, "It includes three detection modes: COCO, custom Vehicle Detector, and Combined Detector."),
        (57.50, 64.50, "After detection, NAZAR tracks movement across frames and checks object proximity."),
        (64.50, 74.00, "It uses available motion history to identify potential risky situations."),
        (74.00, 79.00, "These risk events are saved in MongoDB and displayed on the dashboard."),
        (79.00, 87.50, "The platform has four main sections: Dashboard, Video Monitoring, Risk Events, and Analytics."),
        (87.50, 101.00, "Users can upload traffic videos, view detection results, inspect risk events, and explore charts."),
        (101.00, 111.00, "My aim is to help traffic authorities understand risky road situations and make better safety decisions."),
        (111.00, 119.00, "Currently NAZAR is a working prototype; more real-world testing is needed to improve accuracy."),
        (119.00, 132.00, "I developed this project independently—from the initial idea to the AI engine and web dashboard."),
        (132.00, 139.50, "I believe NAZAR can be a useful step toward making Indian roads safer. Thank you."),
    ]

    def fmt(t):
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = t % 60
        return f"{h}:{m:02d}:{s:05.2f}"

    header = """[Script Info]
Title: NAZAR Hackathon Demo
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,38,&H00FFFFFF,&H000000FF,&H000F172A,&HC80F172A,-1,0,0,0,100,100,0,0,3,2,0,2,100,100,44,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(header)
        for st, en, txt in raw_lines:
            f.write(f"Dialogue: 0,{fmt(intro_offset + st)},{fmt(intro_offset + en)},Default,,0,0,0,,{txt}\n")


def main():
    ui_videos = glob.glob(os.path.join(UI_RECORDINGS_DIR, "*.webm"))
    if not ui_videos:
        raise RuntimeError(f"No UI recording found in {UI_RECORDINGS_DIR}")
    ui_webm = max(ui_videos, key=os.path.getmtime)
    print("Using dynamic UI recording:", ui_webm)

    intro_png = create_title_card("intro_card.png", "NAZAR", "AI-Powered Road Safety Intelligence System", "ROAD SAFETY HACKATHON 2027")
    outro_png = create_title_card("outro_card.png", "NAZAR", "Making Indian Roads Safer  •  Rabit Mansuri (Solo Developer)", "THANK YOU FOR WATCHING")
    lower_third_png = create_lower_third("lower_third.png", "Rabit Mansuri", "CSE (AI & ML)  •  Solo Developer")

    badge_problem = create_section_badge("badge_problem.png", "01  PROBLEM", "Mixed & Unstructured Indian Traffic")
    badge_coco = create_section_badge("badge_coco.png", "02  NAZAR AI", "COCO Detection & ByteTrack Output")
    badge_ui = create_section_badge("badge_ui.png", "03  PLATFORM", "Live Dashboard • Monitoring • Risk Events • Analytics")

    INTRO_DUR = 2.5
    OUTRO_DUR = 2.5
    MAIN_DUR = 140.12

    # Prepare clips at 1920x1080 30fps
    traffic_mp4 = os.path.join(WORK_DIR, "traffic_clean.mp4")
    run([
        FFMPEG, "-y", "-stream_loop", "-1", "-i", TRAFFIC_VIDEO,
        "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-t", "22", traffic_mp4
    ])

    detected_mp4 = os.path.join(WORK_DIR, "detected_clean.mp4")
    run([
        FFMPEG, "-y", "-stream_loop", "-1", "-i", DETECTED_RAW,
        "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-t", "42", detected_mp4
    ])

    ui_mp4 = os.path.join(WORK_DIR, "ui_clean.mp4")
    run([
        FFMPEG, "-y", "-stream_loop", "-1", "-i", ui_webm,
        "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-t", "55", ui_mp4
    ])

    intro_mp4 = os.path.join(WORK_DIR, "intro.mp4")
    run([
        FFMPEG, "-y", "-loop", "1", "-i", intro_png,
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-vf", "fps=30,fade=t=in:st=0:d=0.4,fade=t=out:st=2.1:d=0.4",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-t", str(INTRO_DUR), intro_mp4
    ])

    outro_mp4 = os.path.join(WORK_DIR, "outro.mp4")
    run([
        FFMPEG, "-y", "-loop", "1", "-i", outro_png,
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-vf", "fps=30,fade=t=in:st=0:d=0.4,fade=t=out:st=2.1:d=0.4",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-c:a", "aac", "-t", str(OUTRO_DUR), outro_mp4
    ])

    # Speech-aligned timeline (1.0x normal speed, synced A/V from RAW_CFR):
    # 0.00 - 14.80s: Full-screen facecam + lower-third (0.8 - 8.5s)
    # 14.80 - 34.50s (19.70s): Raw Traffic Video + badge_problem + facecam PiP
    # 34.50 - 74.00s (39.50s): NAZAR COCO Detection & ByteTrack Output + badge_coco + facecam PiP
    # 74.00 - 111.00s (37.00s): Live NAZAR Dynamic UI Tour + badge_ui + facecam PiP
    # 111.00 - 140.12s (29.12s): Full-screen facecam (Conclusion & Solo Dev)
    main_mp4 = os.path.join(WORK_DIR, "main_composited.mp4")
    filter_complex = (
        "[0:v]split=5[fc1][fc_pip1][fc_pip2][fc_pip3][fc_end];"
        "[fc1]trim=0:14.80,setpts=PTS-STARTPTS[v_fc1];"
        "[4:v]format=rgba[lt];"
        "[v_fc1][lt]overlay=0:0:enable='between(t,0.8,8.5)',fade=t=in:st=0:d=0.35,fade=t=out:st=14.45:d=0.35[seg1];"

        "[1:v]trim=0:19.70,setpts=PTS-STARTPTS[tr_bg];"
        "[5:v]format=rgba[b_prob];"
        "[tr_bg][b_prob]overlay=0:0[tr_badged];"
        "[fc_pip1]trim=14.80:34.50,setpts=PTS-STARTPTS,scale=420:236,pad=428:244:4:4:color=#2563EB[pip1];"
        "[tr_badged][pip1]overlay=W-w-36:H-h-106,fade=t=in:st=0:d=0.35,fade=t=out:st=19.35:d=0.35[seg2];"

        "[2:v]trim=0:39.50,setpts=PTS-STARTPTS[det_bg];"
        "[6:v]format=rgba[b_coco];"
        "[det_bg][b_coco]overlay=0:0[det_badged];"
        "[fc_pip2]trim=34.50:74.00,setpts=PTS-STARTPTS,scale=420:236,pad=428:244:4:4:color=#2563EB[pip2];"
        "[det_badged][pip2]overlay=W-w-36:H-h-106,fade=t=in:st=0:d=0.35,fade=t=out:st=39.15:d=0.35[seg3];"

        "[3:v]trim=0:37.00,setpts=PTS-STARTPTS[ui_bg];"
        "[7:v]format=rgba[b_ui];"
        "[ui_bg][b_ui]overlay=0:0[ui_badged];"
        "[fc_pip3]trim=74.00:111.00,setpts=PTS-STARTPTS,scale=420:236,pad=428:244:4:4:color=#2563EB[pip3];"
        "[ui_badged][pip3]overlay=W-w-36:H-h-106,fade=t=in:st=0:d=0.35,fade=t=out:st=36.65:d=0.35[seg4];"

        "[fc_end]trim=111.00:140.12,setpts=PTS-STARTPTS,fade=t=in:st=0:d=0.35,fade=t=out:st=28.77:d=0.35[seg5];"
        "[seg1][seg2][seg3][seg4][seg5]concat=n=5:v=1:a=0[vout]"
    )

    run([
        FFMPEG, "-y",
        "-i", RAW_CFR,
        "-i", traffic_mp4,
        "-i", detected_mp4,
        "-i", ui_mp4,
        "-i", lower_third_png,
        "-i", badge_problem,
        "-i", badge_coco,
        "-i", badge_ui,
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k", "-t", str(MAIN_DUR),
        main_mp4
    ])

    ass_path = os.path.join(WORK_DIR, "subtitles_final.ass")
    write_subtitles(ass_path, intro_offset=INTRO_DUR)
    ass_escaped = ass_path.replace("\\", "/").replace(":", "\\:")

    concat_list = os.path.join(WORK_DIR, "concat.txt")
    with open(concat_list, "w") as f:
        f.write(f"file '{intro_mp4}'\n")
        f.write(f"file '{main_mp4}'\n")
        f.write(f"file '{outro_mp4}'\n")

    concat_raw = os.path.join(WORK_DIR, "concat_raw.mp4")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", concat_raw])

    run([
        FFMPEG, "-y", "-i", concat_raw,
        "-vf", f"ass='{ass_escaped}'",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-r", "30", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        OUTPUT_MP4
    ])
    print("DONE! Output:", OUTPUT_MP4)


if __name__ == "__main__":
    main()
