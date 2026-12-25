# Feline Follower (Autonomous Pet-Tracking Robot)
<strong>WORK IN PROGRESS</strong>
<p>An autonomous mobile robot that utilizes real-time visual tracking and SLAM-based navigation to follow the fast, erratic motions of a Felis catus in a real, unmapped and obstacle-ridden environment. Specifically, this robot will be tracking my own cat, Calypso, around my room and the hallways of the floor where I live.</p>
<p align="center"><img width="300" height="400" alt="calypso" src="https://github.com/user-attachments/assets/761e2816-2d1a-450f-8220-0bf891518a11" /></p>


## Details
<details><summary><ins><strong>Architecture</strong></ins></summary>
  
```
Desktop (ROS2/SLAM) <--Wi-Fi/ROS2--> Raspberry Pi 3B+ <--UART--> Arduino Uno R3 --PWM--> DRI0039 --> 4x Encoder DC Motors
                                        ▲         ▲                     ▲                                      │
                                        │ CSI     │ I2C                 └────────── encoder feedback ──────────┘
                                Camera (OV5647)  IMU (MPU-6500)
```

</details>

<details>
<summary><strong><ins>Roadmap</ins></strong></summary>


<details><summary>Hardware: Data Exchange</summary>


#### Arduino <--> Motor Driver <--> Wheels

- [x] Verify TB6612 (motor driver) wiring on breadboard
- [x] Connect motor driver to Arduino Uno R3 using protoshield  
  *(need copper wire, soldering iron stand, solder sucker, cleaning sponge)*
- [x] Attach Uno to chassis, and connect DC motors to Uno through protoshield
- [x] Attach battery pack to chassis, and connect it to DC motors (as their power source) through motor driver
- [x] Verify that Uno is able to control all 4 wheels while attached to chassis
- [x] Read wheel speeds from all 4 motor encoders
- [x] Implement and tune closed-loop (feedforward + PI) wheel speed control
- [ ] Fix wheel alignment so the robot drives straight instead of turning right

---

#### Raspberry Pi <--> Arduino

- [x] Test UART communication only from Raspberry Pi 3B+ to Arduino Uno R3
- [x] Using a breadboard, test UART communication from the Uno to Pi with a level shifter from 5V to 3.3V
- [ ] Solder level shifter to protoshield and set bi-directional UART communication through protoshield
- [x] Verify communication between Pi and Uno
- [x] Send wheel encoder ticks from Uno to Pi
- [x] Create script for Uno to receive commands through Serial and write to motors
- [x] Create UART bridge node on Pi that sends wheel velocities (m/s) instead of PWM
- [x] Create script for Uno to receive wheel velocities over UART and hold them with closed-loop control
- [x] Verify that Pi is able to control all 4 wheels using Uno as intermediary

---

#### IMU <--> Raspberry Pi

- [x] Wire IMU to the Pi and publish its readings to ROS2

---

#### Desktop <--> Raspberry Pi

- [x] Figure out ROS2 communication between desktop and Raspberry Pi 3B+ over Wi-Fi  
  *(possibly need a router)*
- [x] Create bridge node on Pi for translating ROS2 Twist messages to workable PWM values that can be sent to Arduino
- [x] Verify that Pi is able to subscribe to topics, receive Twist messages, and use it to control the wheels

---

#### Desktop <--> Raspberry Pi <--> Arduino <--> Motor Driver <--> Wheels

- [ ] Verify full communication architecture with [Hand Controller](https://github.com/hcr-vvatel/hand_controller)

---

#### Camera <--> Raspberry Pi <--> Desktop

- [x] Publish CSI camera images to ROS2 topics on the Pi
- [x] Figure out how to send video feed from onboard camera to desktop
- [ ] Calibrate the camera

---

#### Camera <--> Chassis

- [x] Model an adjustable camera mount in CAD
- [ ] 3D print the mount and check that it fits the camera and chassis
- [ ] Attach the camera to the robot and set its tilt angle


</details>


<details><summary>Software: Perception + Navigation</summary>


#### Odometry

- [x] Publish wheel odometry from encoder ticks
- [x] Combine wheel and IMU odometry
- [ ] Check odometry against a measured distance

---

#### Perception Stack

- [ ] Research SLAM and find ROS2 implementations

---

#### Navigation Stack

- [ ] Figure out ROS2 Nav2 package

</details>
</details>

<details>
<summary><strong><ins>Timeline</ins></strong></summary>

<details><summary><strong>12/25/26</strong> - Set up two-way UART and combined wheel encoders with an IMU for odometry</summary>

<ul>
<li>Added a mini breadboard to the car to hold a level shifter and an MPU-6500 IMU.</li>
<li>Tested the Uno-Pi link both ways through the level shifter with a <a href="software/arduino/tests/uart_link_test/uart_link_test.ino">Uno sketch</a> and a <a href="software/raspberry_pi/tests/uart_link_test.py">Pi script</a>.</li>
<li>Updated the <a href="software/arduino/motor_controller/uart_motor_controller/uart_motor_controller.ino">motor controller</a> to send encoder ticks from all four wheels to the Pi.</li>
<li>Updated the <a href="software/raspberry_pi/ros_ws/src/ros_serial_bridge">serial bridge</a> to publish wheel odometry on /wheel/odom.</li>
<li>Wrote <a href="software/raspberry_pi/ros_ws/src/ros_imu">ros_imu</a> to publish the IMU's readings on /imu/data_raw.</li>
<li>Combined the two with an extended Kalman filter (robot_localization), which publishes /odometry/filtered and the odom to base_link transform.</li>
<li>Added the IMU and the filter to feline_follower.launch.py.</li>
</ul>

<img width="480" height="360" alt="Model with odometry" src="resources/images/model_with_odometry.jpg" />
<p><b>Figure 12.25-1.</b> The car with the mini breadboard next to the Raspberry Pi, holding the level shifter (left) and the IMU (right).</p>

<img width="480" height="360" alt="Level shifter close-up" src="resources/images/level_shifter_close_up.jpg" />
<p><b>Figure 12.25-2.</b> The level shifter, with the Uno's 5V side (HV) and the Pi's 3.3V side (LV).</p>

<p><b>Notably:</b> The odometry distances haven't been checked against a measured distance yet.</p>

</details>

---

<details><summary><strong>12/23/26</strong> - Modeled the camera mount and the chassis in Onshape to see how they fit together before printing</summary>

<p>Back in the 8/24 update, I had no way to attach the camera and was deciding between buying a part and making my own. I went with making my own, so this was also my first CAD project. To see how the mount would sit on the robot before printing anything, I modeled the chassis too and put both in one assembly.</p>

<p>For the camera mount, I started from a reference design that I worked out with Claude, using hole spacings I measured on the robot and the camera board, and then modeled both parts from scratch. The mount has two printed parts. The base bolts to two existing holes in the robot's top plate, 77 mm apart, and has two upright ears. The camera plate holds the OV5647 on four posts and swings between those ears on a pair of M2 screws. A second pair of screws slides along a curved slot in the ears, and tightening them locks the camera anywhere from 5° up to 15° down.</p>

<img width="480" alt="Camera mount assembly" src="hardware/camera_mount/assembly.png" />
<p><b>Figure 12.23-1.</b> The camera mount assembled in Onshape, with the camera plate hinged between the base's two ears.</p>

<p>The main sizes are saved as variables, so if a measurement turns out to be wrong, I can change one number and the features that use it update with it. In the assembly, a revolute mate with limits lets me swing the plate through its tilt range.</p>

<p>The chassis plates I measured and modeled entirely on my own. Each plate is 137.5 × 225 × 4 mm, and six M2 hex standoffs, about 41 mm long, hold them apart: one at each corner and one at the middle of each long side. M2 × 10 mm socket head screws fix the standoffs to both plates, and I used McMaster-Carr's CAD models for both.</p>

<p>The bottom plate holds the Arduino Uno R3, with the DRI0039 motor driver shield on top, and the four encoder motors, which bolt through the small holes around the plate's two large holes. The top plate holds the Raspberry Pi, the 12V battery pack, the buck converter and the camera mount. The large holes in both plates let wires pass between the layers: from the Arduino to the Pi and the buck converter, and from the motors to the battery pack.</p>

<img width="480" alt="Camera mount on the chassis" src="resources/images/camera_mount_on_chassis.png" />
<p><b>Figure 12.23-2.</b> The camera mount bolted to the front of the top plate, in one Onshape assembly with the chassis.</p>

<p>The CAD files are in <a href="hardware/camera_mount">hardware/camera_mount</a> and <a href="hardware/chassis">hardware/chassis</a>.</p>

<p><b>Notably:</b> The mount hasn't been printed yet, so the fit is untested. Next, I'll print both parts, check them against the camera and the top plate, and attach the camera to the robot.</p>

</details>

---

<details><summary><strong>12/22/26</strong> - Got the CSI camera publishing to ROS2 after building libcamera from source</summary>

<p>With room on the top layer, the next step was getting the OV5647 camera's images onto ROS2 topics. The Pi runs Ubuntu 24.04, which dropped the legacy camera stack, so the camera has to go through libcamera. I used <a href="https://github.com/christianrauch/camera_ros">camera_ros</a>, an existing libcamera-based ROS2 driver, instead of writing my own node.</p>

<p>Installing it was its own project, because the Pi's Wi-Fi is on the robot's router, which has no internet. At first I downloaded about 300 .deb packages on my desktop and copied them over. The Pi's package lists were out of date, so some exact versions were no longer on the servers, and I had to pull older copies from Launchpad and the ROS snapshot archive. In the end I registered the Pi on my building's network, so now it gets internet whenever I plug in an Ethernet cable, while staying on the robot network over Wi-Fi.</p>

<p><b>Issue:</b> The driver found the camera, then crashed as soon as it started streaming. The cause was the Raspberry Pi tuning module (the "IPA") in the ROS-packaged libcamera: its signature was invalid, so libcamera ran it in a separate, isolated process, and that path crashed. To fix it, I built libcamera v0.7.1 from source on the Pi, with only the Pi 3 pipeline and 2 GB of swap so the compiler wouldn't run out of memory. Then I built camera_ros against it. A self-built libcamera signs its own modules, so the tuning module runs in-process and the crash went away.</p>

<p>To keep everything in the repo, I copied camera_ros 0.6.0 (MIT license) in as <a href="software/raspberry_pi/ros_ws/src/ros_camera">ros_camera</a>. I changed its launch file to drop the image viewer, which needs a screen the Pi doesn't have, and to take width, height, fps and jpeg_quality arguments. I also added a <a href="software/raspberry_pi/ros_ws/src/ros_launch">ros_launch</a> package whose feline_follower.launch.py brings up the UART bridge and the camera together:</p>

```
ros2 launch ros_launch feline_follower.launch.py
ros2 launch ros_launch feline_follower.launch.py fps:=30 width:=320 height:=240
```

<p>At 640x480 the Pi publishes compressed JPEG frames at about 33 fps, using roughly one of its four cores. The launch file defaults to 15 fps to leave room for everything else. The desktop subscribes to /camera/image_raw/compressed, since raw frames (about 1.2 MB each at 640x480) are too big for the Pi 3B+'s Wi-Fi.</p>

<img width="480" height="360" alt="CSI camera frame" src="resources/images/csi_camera_frame.png" />
<p><b>Figure 12.22-1.</b> A frame from the OV5647, published by ros_camera on the Pi and viewed in rqt_image_view on the desktop over Wi-Fi.</p>

<p><b>Notably:</b> The camera isn't calibrated yet (the driver warns that it has no calibration file), so that's next.</p>

</details>

---

<details><summary><strong>12/21/26</strong> - Cleaned up the serial bridge and powered the Pi and Arduino from the motor battery</summary>

<p>After the last update, my UART and USB bridge nodes were almost identical, with the only real difference being which serial port they opened. I replaced both with a single, general SerialBridgeNode. It still turns Twist messages into left and right wheel velocities, sends them in the same 11-byte packet, and stops the motors when it shuts down. Which connection it uses is now chosen by two launch files: uart_bridge.launch.py opens /dev/ttyAMA0 and usb_bridge.launch.py opens /dev/ttyUSB0. The node itself has no default port, so it can't accidentally open the wrong device.</p>

```
ros2 launch ros_serial_bridge uart_bridge.launch.py
ros2 launch ros_serial_bridge usb_bridge.launch.py
```

<p>Both launch files also take a port:= argument in case the device shows up under a different name. Nothing changes on the Arduino side: the Uno's USB port and pins 0/1 share the same UART, so the same uart_motor_controller sketch works with either launch file (as long as the Pi's TX wire is unplugged from pin 0 when using USB).</p>

<p>On the hardware side, I got rid of the power bank. A 5V 3A buck converter now steps the 12V battery pack down to 5V and powers both the Raspberry Pi (through its GPIO 5V pins) and the Arduino (through its 5V pin), so the whole robot runs off one battery. Without the power bank stacked under the Pi, the top layer has a lot more room, which finally clears space for the camera I mentioned needing to mount back in the 8/24 update.</p>

<img width="480" height="360" alt="Streamlined model" src="resources/images/streamlined_model.jpg" />
<p><b>Figure 12.21-1.</b> The streamlined build, with the Raspberry Pi sitting directly on the top layer next to the buck converter (right) instead of on top of a power bank.</p>

<p><b>Notably:</b> The Pi and Arduino now draw from the same battery pack as the motors, so it will probably drain a lot faster than before. If the run time gets too short, I'll look into bigger battery packs.</p>

</details>

---

<details><summary><strong>12/19/26</strong> - Moved the Pi-Arduino link to UART and closed the loop on wheel speed</summary>

<p>Two big changes in this update. First, the Raspberry Pi now talks to the Arduino over UART instead of USB. I kept the original bridge as usb_bridge and wrote a new uart_bridge node. Instead of converting Twist messages into PWM on the Pi, it only does the differential drive math and sends the left and right wheel velocities (m/s) over the Pi's GPIO UART (/dev/ttyAMA0, 57600 baud). Each command is an 11-byte packet: a two-byte header (0xAA 0x55), the two velocities as 32-bit floats, and a checksum so the Arduino can throw away corrupted packets.</p>

<p>Second, the Arduino now decides what PWM to write. With the car now running on a DRI0039 quad motor driver and encoder motors, the new <a href="software/arduino/motor_controller/uart_motor_controller/uart_motor_controller.ino">uart_motor_controller</a> reads the speed of all four wheels every 20 ms and adjusts each motor's PWM until its wheel reaches the target speed. This is the closed loop I said I wanted back in the 9/10 update.</p>

<p>To tune it, I wrote a <a href="software/arduino/tests/feedback_controller_test/feedback_controller_test.ino">test sketch</a> that graphs all four wheel speeds, the target speeds, and each side's PWM in the Arduino Serial Plotter. I can type new target speeds and gains straight into the plotter, and put a square wave on the target (for example, jumping between 0.2 and 0.4 m/s every second) to check the step response.</p>

<p><b>Issue:</b> The first readings were off in two ways. The right side wheels read negative while driving forward, which came down to flipped direction and encoder signs. After fixing that, every wheel still read well below its target (0.18 m/s when asking for 0.3). I timed the car over 1 meter again and got 5.5 s, which matched the 0.18 m/s the encoders reported, so the encoders were right and the controller was falling short. There were two causes: the controller was proportional-only, which always settles a bit short of the target, and the speed-to-PWM model from the 9/10 update was measured on the old motors. The new motors turned out to run at about half the speed for the same PWM.</p>

<p>To fix it, I re-ran the speed test open loop (feedback turned off) to rebuild the speed-to-PWM table for the new motors:</p>

| Speed (m/s) | 0.10 | 0.15 | 0.20 | 0.25 | 0.30 | 0.40 | 0.45 |
|---|---|---|---|---|---|---|---|
| PWM (0-255) | 64 | 91 | 121 | 146 | 170 | 231 | 255 |

<p>The new motors top out around 0.45 m/s. The controller now uses this table to get close to the target right away, then a proportional and an integral term to correct whatever is left. Using the square-wave step response, I tuned the gains to KP = 300 and KI = 200. If a command asks for more than 0.45 m/s, both sides are scaled down together so the robot still follows the same turn, just slower.</p>

<img width="680" height="316" alt="Square wave step response" src="resources/images/square_wave_step_response.png" />
<p><b>Figure 12.19-1.</b> Step response of all four wheels (FL, RL, FR, RR) as the target speed (L_des/R_des) alternates between 0.2 and 0.4 m/s at 0.5 Hz, with KP = 300 and KI = 200. Each point is 80 ms apart.</p>

<p>With these gains, all four wheels reach each new target within about 0.25 s, overshoot by only 0.01 to 0.02 m/s, and then hold the target steadily.</p>

<p><b>Notably:</b> I verified that the Pi can drive the Arduino over UART, but the link only goes one way for now. The Uno's TX pin outputs 5V, which would damage the Pi's 3.3V RX pin, so the controller disables it until I add a level shifter. Using /dev/ttyAMA0 on the Pi 3B+ also requires disabling Bluetooth in the Pi's boot config, since that UART is wired to Bluetooth by default.</p>

</details>

---

<details><summary><strong>9/10/26</strong> - Conducted Testing to Calibrate Linear Speed to PWM Conversion</summary>
<p>Even though I could send Twist commands to my prototype vehicle, I still hadn't figured out how to make the car move as quickly or as slowly as I wanted. What PWM should I write to the motors such that they move the car at a specific linear speed. My first approach to solve this is to test the vehicle moving with different PWM percentages and seeing how long it takes it to travel 1 meter (for ease of conversion). For each PWM %, I collected 5 different run times so that I could average out any outliers in my data collection. Then, I used NumPy to fit a linear regression model predicting the underlying conversion equation and then plotted everything using MatPlotLib.</p>
  
<img width="320" height="240" alt="Linear_Speed_Test_Figure_1" src="https://github.com/user-attachments/assets/e6247479-2b0f-497f-8def-88a0d265871f" />
<p><b>Figure 9.10-1.</b> Each dot represents a different PWM % trialed, and the average of the 5 run times it took to travel 1 meter</p>
<img width="320" height="240" alt="Linear_Speed_Test_Figure_2" src="https://github.com/user-attachments/assets/099c7bc7-104e-410b-9c01-6280a2a51db4" />
<p><b>Figure 9.10-2.</b> Taking the inverse of the time reveals the underlying average speed of the vehicle at different PWM %'s</p>

<p>Using NumPy, I now had a model that could take in PWM %'s and predict the speed (m/s) that the vehicle would move at. Taking the inverse of this model now allows the vehicle to receive a specific speed (m/s) instruction (such as from a ROS2 Twist command) and have it output the PWM % it predicts the motors must receive to achieve that speed.</p>

<p><b>Notably:</b> I realize that this method will break if the underlying conversion equation changes for any reason such as differences in terrain or even battery output. In the future, I will look into closing the loop and using a sensor to determine the vehicle's actual speed and modify the PWM output in real time to reach a desired speed, but for now I'll simply try to replicate the testing conditions in which the data was collected as much as possible!</p>

</details>

---

<details><summary><strong>8/24/26</strong> - Completed first prototype of the Feline Follower</summary>
<p>Once I got all the motor wiring done, the final steps were just to put everything together, making sure to optimize the limited space that I had and the weight distribution of all the components.</p>

https://github.com/user-attachments/assets/06f4dbe5-0b82-4fd2-81a3-6a03bb42054f
<p><b>Figure 8.24-1.</b> Demo of FelineFollowerv1.0 spinning after receiving a ROS2 Twist command with only angular velocity</p>

<p>The full structure of this prototype includes a chassis with two layers. On the bottom layer is an Arduino Uno R3 velcroed to the frame controlling 4 Battery Operated DC Motors with a TB6612FNG Motor Driver. On the top layer, a rechargeable 12v battery pack which is used to power the motors and a power bank are velcroed to the frame. An encased Raspberry Pi 3B+ is velcroed to the top of the power bank which powers it. The Raspberry Pi is connected to a local router and listens to any Twist messages sent to the standard "/cmd_vel" topic, then translates those commands into PWM values sent through USB/Serial to the Arduino (this USB link also powers the Arduino), which then writes it to the motors.</p>

<p><b>Notably:</b> I didn't plan how to attach the camera to this build so I am planning to either buy a part that I can velcro onto the build and screw the camera into, or designing a custom part in CAD. I'm leaning towards designing a custom part since I don't have and want to gain experience with CAD, 3D Modeling and Printing, but this is supposed to be a computer vision project and I have already side-tracked quite a bit.


</details>

---

<details><summary><strong>8/19/26</strong> - Connected the motor's wires to the protoshield </summary>

<p>Now that I had the motor driver attached to the arduino, I could finally work on the wiring for the motors. Luckily, the protoshield that I used had multiple strips of connected holes allowing me to connect the motors and the motor driver easily.</p>
<img width="600" height="500" alt="Motor Wiring" src="https://github.com/user-attachments/assets/353246b9-4126-417d-a2ca-75aedde62a0b" />
<p><b>Figure 8.19-1.</b> Motor <-> Motor Driver Wiring Diagram </p>

<p>Once I had finished wiring up the motors, I decided to test out the connections one more time before putting it all together. The Arduino was velcroed to the bottom layer of the frame, and the Raspberry Pi is running a ROS2 node that for now simply communicates through USB/Serial static PWM commands that the Arduino should write to the motors.</p>

https://github.com/user-attachments/assets/2925ada0-4e94-47b5-95f9-884456f6ebad
<p><b>Figure 8.19-2.</b> Demo of motors running while the wires are semi-permanenetly (soldered) to the Arduino</p>

</details>

---

<details> <summary><strong>8/16/26</strong> - Successfully connected motor driver to Arduino through protoshield </summary><br>

<p>Gathered the proper equipment including a new soldering iron, stand, a soldering tip cleaner, and copper wire. </p>
<img width="300" height="300" alt="20260816_213656" src="https://github.com/user-attachments/assets/f85936cc-1841-45b1-aafb-b38fc9b71ccd" />
<p><b>Figure 8.16-1.</b> New protoshield held by recently acquired soldering stand</p>

<p>With all of this stuff, my second attempt at soldering the TB6612 onto the protoshield and then connecting it to the Arduino's pins was much cleaner. </p>
<img width="300" height="300" alt="20260818_015825" src="https://github.com/user-attachments/assets/4e8cd134-fb87-4833-abb4-a23ea18a70b5" />
<p><b>Figure 8.16-2.</b> TB6612 - Arduino wiring using solder to connect copper wire at two points</p>

<p>I connected the protoshield and Arduino together and confirmed the TB6612FNG was working!</p>
<img width="300" height="300" alt="20260816_223415" src="https://github.com/user-attachments/assets/f09eab62-9928-450d-bb55-1cd4fab487a8" />
<p><b>Figure 8.16-3.</b> Protoshield on top of Arduino Uno</p>

<p>Now comes the hard part, actually wiring the motors and power supply to the protoshield. My initial, brute force plan is to just connect pairs of holes on the protoshield together on the bottom with copper wire, then use each pair of holes, to connect pins on the Arduino, pins on the motor driver, and wires from the motors and battery pack together.</p>

</details>

---

<details> <summary><strong>8/2/26</strong> - Attempted to permanently set wiring between TB6612 and Arduino using a protoshield </summary><br>

<p>Bought some <a href="https://a.co/d/0bSkkdKM">protoshields</a> for the Arduino Uno R3, but they were physically incapable of seating on top of the Uno due to the heights of the ethernet port and power jack. To fix this, I used V-scoring to cut off an unnecessary part of the shield (<b>Figure 8.2-1</b>).</p>

<img width="300" height="300" alt="20260802_121438" src="https://github.com/user-attachments/assets/169c2e2a-2213-468d-b7d5-6f155d1b600b" />
<p><b>Figure 8.2-1.</b> Results of cutting protoshield; the red shield on top shows the original length.</p>

<p>After that, I soldered header pins onto the protoshield so that I could plug it into the female pins on the Arduino (<b>Figure 8.2-2</b>). The protoshield has a partner hole directly next to each solder joint, giving access to the underlying Arduino pin.</p>

<img width="300" height="300" alt="20260802_132939" src="https://github.com/user-attachments/assets/6d25d373-3a61-41bd-9053-e8e1016c2ef5" />
<p><b>Figure 8.2-2.</b> Protoshield attached by header pins to the Arduino; the holes near each solder joint allow access to the actual Arduino pins.</p>

<p><b>Notably:</b> For some of the pins, a bit of solder fell and clogged their partnered hole due to lack of experience. In the future, I should obtain a solder sucker to fix mistakes like this.</p>

<p>I then soldered the motor driver onto the protoshield and attempted to use lines of solder to replicate the wiring between the motor driver and the Arduino. On the surface, solder connects the partner holes to holes near the motor driver; underneath, solder connects the holes near the motor driver to the motor driver's pins (<b>Figure 8.2-3</b>).</p>

<img width="300" height="300" alt="20260802_210347" src="https://github.com/user-attachments/assets/58767552-1775-463c-8933-3c89f7fc059d" />
<p><b>Figure 8.2-3.</b> Motor driver soldered onto protoshield; the raised lines of solder are used as wire to bridge the motor driver and Arduino.</p>

<p><b>Notably:</b> Lacking equipment such as a sponge to clean the soldering iron and a stand to hold it while hot made this very difficult and time-consuming. Without being able to clean the iron of buildup, it was hard to make tiny, precise connections without accidentally creating a short circuit. In the future, I should obtain a soldering iron stand. Additionally, using solder as both the wire and the connector is difficult — in the future, I should obtain and use copper wire instead.</p>

<p>Ultimately, this attempt failed. I'll get the proper equipment and supplies before trying again.</p>

</details>

---

<details> <summary><strong>7/31/26</strong> - Verified TB6612 (Motor Driver) control logic on breadboard</summary><br>

<p>Bought a <a href="https://a.co/d/0d0911Pa">TB6612 Motor Driver</a> and soldered the header pins onto it. I tested the wiring between the Arduino, the motor driver, and one of the car's motors using a breadboard. Then, I wrote a <a href="software/arduino/tests/motor_driver_test/motor_driver_test.ino">script</a> to test the motor driver's control logic (<b>Figure 7.31-1</b>).</p>

https://github.com/user-attachments/assets/8c097552-bbd2-4168-9c4e-e303f9cf0ce9
<p><b>Figure 7.31-1.</b> Motor driver control logic test — STBY, AIN1/AIN2, and PWMA signals verified with a multimeter before connecting battery power.</p>

<p><b>Issue:</b> After wiring in battery power, STBY unexpectedly read 0V. STBY needs to constantly be set to HIGH, otherwise the motor driver operates in sleep mode. Isolated the fault via systematic voltage tracing using a multimeter and found a cold solder joint on the STBY header pin. Reheating the joint solved the issue.</p>

</details>

---

<details> <summary><strong>7/26/26</strong> - Redesigned robot control architecture from initial AV kit</summary><br>
<p>Purchased a cheap autonomous vehicle kit shown below, hoping I could minimally alter it for the needs of this project and focus mostly on writing the software.</p>

<img width="200" height="200" alt="Elegoo Smart Car" src="https://github.com/user-attachments/assets/0bfb81bb-cc9d-4f42-a743-23ac3eee5569" />
<p><b>Figure 7.1-1.</b> ELEGOO Smart Robot Car Kit V4.0, as originally assembled.</p>
<p>From the original architecture of the kit, my initial plan was to establish communication with a host computer running ROS2 to the onboard Arduino using an ESP32-S3 microcontroller (included with the kit) as the intermediary. I found that the I/O Expansion shield (placed on top of the Arduino) and the ESP32 were too customized/undocumented to extend for this project. I decided to scrap both parts, and instead use a different microcontroller as the intermediary.</p>
<p><b>Notably:</b> Because of this replacement, I lost access to the motor driver (TB6612FNG) attached to the I/O Expansion Shield, so I would need to wire in one on my own.</p>
<p>
  For the intermediary, I chose to use the Raspberry Pi Model 3 B+ (<b>Figure 7.26-1</b>). This Pi was chosen mainly due to budget constraints. Since the project will initially run most computations through my desktop, the Pi only needs enough power to broadcast images over Wi-Fi, run ROS2 to receive commands, and translate those commands into workable Serial that can be written to the motors. Though a stronger Pi could run the computations itself, it is too expensive at the moment. The final structure will look like:
</p>
<p>Host Computer &lt;---ROS2 Messages---&gt; RPi 3B+ &lt;----Serial----&gt; Arduino</p>

<img width="200" height="200" alt="Raspberry Pi 3B+" src="https://github.com/user-attachments/assets/7fdf3846-9356-4677-be20-b20eb48023ae" />
<p><b>Figure 7.26-1.</b> Raspberry Pi Model 3 B+, chosen as the desktop to Arduino intermediary.</p>

</details>

</details>
  
  

