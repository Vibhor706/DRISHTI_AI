set -e
mkdir -p /tmp/drclips
cd /tmp/drclips
ffmpeg -loglevel error -y -f lavfi -i testsrc2=s=480x270:r=12:d=3 -c:v libx264 -threads 2 -pix_fmt yuv420p 'रास्ता 1.mp4'
ffmpeg -loglevel error -y -f lavfi -i color=black:s=180x320:r=5:d=0.4 -c:v libx264 -threads 1 portrait.mov
ffmpeg -loglevel error -y -i 'रास्ता 1.mp4' -vf "select='lt(n,12)+not(mod(n,3))'" -fps_mode vfr -c:v libx265 -x265-params pools=2:log-level=error phone.mkv
"$(python -c 'import imageio_ffmpeg as a;print(a.get_ffmpeg_exe())')" -loglevel error -y -display_rotation 90 -i 'रास्ता 1.mp4' -c copy rotated.mp4
ffmpeg -loglevel error -y -i 'रास्ता 1.mp4' -c:v mpeg4 odd.avi
echo broken >bad.mp4
touch empty.mp4
