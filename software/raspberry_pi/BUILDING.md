# Building the ROS packages on the Pi

The Pi 3B+ has only 1 GB of RAM. Compiling `ros_camera` (C++) can use all of it, which freezes the Pi or kills the compiler. To avoid that, turn on swap and build one package at a time. The other packages are Python and build in seconds without any of this.

Run everything from `software/raspberry_pi/ros_ws`.

## Python packages only (the usual case)

```bash
source /opt/ros/jazzy/setup.bash
colcon build --packages-skip ros_camera
source install/setup.bash
```

## ros_camera

Needed when its files change, or when the workspace moves or its `build/` folder is deleted.

**1. Free up memory.** Stop any running ROS nodes, then check for swap:

```bash
swapon --show
free -h
```

If `swapon --show` lists `/swapfile`, go to step 2. If it prints nothing, turn swap on:

```bash
sudo swapon /swapfile
```

If that says the file doesn't exist, create it first (uses 2 GB of the SD card; check with `df -h /`):

```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

To turn swap on at every boot, so this step is never needed again:

```bash
grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

**2. Build inside tmux,** so a dropped SSH connection doesn't stop it. Reconnect with `tmux attach -t build`.

```bash
tmux new -s build
source /opt/ros/jazzy/setup.bash
MAKEFLAGS=-j2 colcon build --packages-select ros_camera --parallel-workers 1 --cmake-args -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
```

- `--parallel-workers 1` builds one package at a time.
- `MAKEFLAGS=-j2` compiles at most two files at once. If the Pi freezes or the compiler is `Killed`, use `-j1`.

To build the whole workspace instead, remove `--packages-select ros_camera` and keep the rest.

**3. Check that it uses the libcamera built from source:**

```bash
source install/setup.bash
ldd install/ros_camera/lib/libcamera_component.so | grep libcamera.so
```

The path should start with `/usr/local/lib`. If it starts with `/opt/ros/jazzy`, the ROS copy of libcamera is back, and the camera will crash when it starts streaming. Remove it and build again:

```bash
sudo apt remove ros-jazzy-libcamera
```

`rosdep install` can bring that copy back, so always run it with `--skip-keys=libcamera`.

## Freeing SD card space

Workspaces from before the folder moves leave old build output behind. See what's there and how big it is, from the repo root:

```bash
df -h /
du -sh software/ros_ws ros2_ws ~/camera_ws 2>/dev/null
```

Look inside each folder before deleting it. If it only contains `build`, `install` and `log`, it's safe to remove. `~/camera_ws` was the first camera test workspace and is no longer used. Also remove any line in `~/.bashrc` that sources one of these folders.
