import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

WORK_DIR = Path(r"c:\Users\rabit.mansuri\NAZAR\ai-engine\video-tools\work")
VIDEO_DIR = WORK_DIR / "ui_video"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
TEST_VIDEO = Path(r"c:\Users\rabit.mansuri\NAZAR\ai-engine\demo\openfilm_project\media\video95.MOV")

def smooth_scroll(page, y_target, steps=20, delay=0.04):
    current = page.evaluate("window.scrollY")
    for i in range(1, steps + 1):
        y = current + (y_target - current) * (i / steps)
        page.evaluate(f"window.scrollTo(0, {y})")
        time.sleep(delay)

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1920, "height": 1080},
        )
        page = context.new_page()

        # 1. Dashboard overview (~9s)
        page.goto("http://localhost:5173/", wait_until="networkidle")
        time.sleep(3.5)
        smooth_scroll(page, 350, steps=25, delay=0.04)
        time.sleep(2.5)
        smooth_scroll(page, 0, steps=20, delay=0.04)
        time.sleep(1.5)

        # 2. Video Monitoring + Detector Selection + Actual Video Processing (~20s)
        page.click('a[href="/monitoring"]')
        page.wait_for_load_state("networkidle")
        time.sleep(3.0)

        # Select detector (try combined or vehicle, fallback to first select)
        select = page.locator("select").first
        if select.count() > 0:
            options = [o.get_attribute("value") for o in select.locator("option").all()]
            print("Detector options:", options)
            if "combined" in options:
                select.select_option("combined")
            elif "vehicle" in options:
                select.select_option("vehicle")
            time.sleep(2.0)

        # Upload real traffic video video95.MOV
        file_input = page.locator('input[type="file"]').first
        if file_input.count() > 0 and TEST_VIDEO.exists():
            file_input.set_input_files(str(TEST_VIDEO))
            print("Uploaded video95.MOV for live processing")
            # Wait up to 16 seconds while showing live progress/results
            for _ in range(16):
                time.sleep(1.0)
            smooth_scroll(page, 400, steps=20, delay=0.04)
            time.sleep(3.0)

        # 3. Risk Events (~9s)
        page.click('a[href="/events"]')
        page.wait_for_load_state("networkidle")
        time.sleep(3.5)
        smooth_scroll(page, 350, steps=25, delay=0.04)
        time.sleep(3.0)
        smooth_scroll(page, 0, steps=15, delay=0.03)
        time.sleep(1.5)

        # 4. Analytics (~9s)
        page.click('a[href="/analytics"]')
        page.wait_for_load_state("networkidle")
        time.sleep(3.5)
        smooth_scroll(page, 350, steps=25, delay=0.04)
        time.sleep(3.5)
        smooth_scroll(page, 0, steps=15, delay=0.03)
        time.sleep(1.5)

        video_path = page.video.path()
        context.close()
        browser.close()
        print("CAPTURED_VIDEO=", video_path)

if __name__ == "__main__":
    main()
