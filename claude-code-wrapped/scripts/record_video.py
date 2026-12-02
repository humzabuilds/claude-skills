#!/usr/bin/env python3
"""Record the animated share story to story-animated.mp4 (1080x1920). Needs: pip install playwright && playwright install chromium; ffmpeg."""
import sys, os, asyncio, glob, subprocess, shutil
from playwright.async_api import async_playwright
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/claude-code-wrapped'))
async def main():
    tmp = os.path.join(R, '_rec'); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 1080, 'height': 1920}, device_scale_factor=1, record_video_dir=tmp, record_video_size={'width': 1080, 'height': 1920})
        pg = await ctx.new_page(); await pg.goto('file://' + R + '/story.html?rec')
        await pg.wait_for_function('document.querySelectorAll(".s.on").length==1', timeout=15000)
        n = await pg.evaluate('document.querySelectorAll(".s").length')
        await pg.wait_for_timeout(int(5.5 * 1000 * (n - 1) + 3000))
        await ctx.close(); await b.close()
    src = glob.glob(tmp + '/*.webm')[0]
    subprocess.run(['nice', '-n', '10', 'ffmpeg', '-y', '-loglevel', 'error', '-ss', '0.6', '-i', src, '-vf', 'scale=1080:1920,format=yuv420p', '-c:v', 'libx264', '-crf', '18', '-r', '30', os.path.join(R, 'story-animated.mp4')], check=True)
    shutil.rmtree(tmp); print('wrote', os.path.join(R, 'story-animated.mp4'))
asyncio.run(main())
