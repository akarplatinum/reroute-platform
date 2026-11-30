"""Render a bounded silent classes preview; never invokes the full-film renderer.

Usage: python3 test_kurzgesagt_render.py
The source scene clock starts at 6s (the YouTube class), preserving its pacing.
"""
import argparse
import json
from functools import lru_cache
import importlib.util
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--duration', type=int, choices=range(5,11), default=8)
    parser.add_argument('--start', type=float, default=6.0)
    parser.add_argument('--output', type=Path, default=ROOT/'kurzgesagt-style-test.mp4')
    args = parser.parse_args()
    if not 0 <= args.start <= 16-args.duration:
        parser.error('preview must stay within the 16-second classes beat')
    spec=importlib.util.spec_from_file_location('founder_preview',ROOT/'render.py')
    film=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    # Long teaching holds share identical SVGs. Cache only the rasterization;
    # copy before frame() adds captions so later frames cannot inherit edits.
    rasterize=lru_cache(maxsize=64)(film.generated_svg)
    film.generated_svg=lambda svg: rasterize(svg).copy()
    command=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264',
             '-preset','veryfast','-crf','18','-threads','2','-pix_fmt','yuv420p',
             '-movflags','+faststart',str(args.output)]
    process=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for k in range(args.duration*film.FPS):
            image=film.frame(3,args.start+k/film.FPS)
            process.stdin.write(image.tobytes())
            if k % 24 == 0: print(f'classes: {k//24}/{args.duration}s',flush=True)
        process.stdin.close()
        if process.wait():raise RuntimeError('classes preview encoding failed')
    except BaseException:
        process.kill();process.wait()
        raise
    subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(args.output),'-f','null','-'],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
        '-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration',
        '-of','json',str(args.output)]))
    video=probe['streams'][0]
    assert len(probe['streams']) == 1, probe
    assert (video['width'],video['height'],video['r_frame_rate'],int(video['nb_read_frames'])) == (1920,1080,'24/1',args.duration*24), video
    assert abs(float(video['duration'])-args.duration) < .05, video
    print(args.output)

if __name__=='__main__':
    main()
