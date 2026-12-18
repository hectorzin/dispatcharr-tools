# FFmpeg Smart

A Python wrapper that probes input video dimensions, copies configured resolutions and otherwise scales/pads to 1920x1080 using NVIDIA CUDA/NVENC. Audio is encoded as AAC.

Requires Linux, Python 3, FFmpeg with CUDA/NVENC and a compatible NVIDIA driver/GPU. Install as `/usr/local/bin/ffmpeg-smart` and create `/etc/ffmpeg-smart-resolutions.conf` from `ffmpeg-smart-resolutions.conf.example`, one permitted `WIDTHxHEIGHT` per line. Invoke with a stream URL and optional user agent. Set executable permission on the installed script (`chmod 755`). Never store credential-bearing stream URLs in tracked files.
